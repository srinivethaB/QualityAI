
import json
import mysql.connector
from config import MYSQL_CONFIG


def normalize_requirement_ids(case):
    """Support both new plural IDs and the legacy singular ID."""

    value = case.get("requirement_ids")

    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            value = [item.strip() for item in value.split(",")]

    if isinstance(value, list):
        ids = value
    elif value:
        ids = [value]
    else:
        legacy_id = case.get("requirement_id")
        ids = [legacy_id] if legacy_id else []

    return list(dict.fromkeys(
        str(item).strip()
        for item in ids
        if item and str(item).strip()
    ))


def ensure_backup_schema(cur):
    """Ensure the backup table can store the new requirement_ids column."""

    cur.execute("""
        CREATE TABLE IF NOT EXISTS test_cases_backup
        LIKE test_cases
    """)

    cur.execute("""
        SELECT COLUMN_NAME
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
          AND TABLE_NAME = 'test_cases_backup'
    """)

    columns = {row[0] for row in cur.fetchall()}

    if "requirement_ids" not in columns:
        cur.execute("""
            ALTER TABLE test_cases_backup
            ADD COLUMN requirement_ids JSON NULL
        """)


def backup_existing_records(cur):
    """Back up existing records without duplicating their IDs."""

    ensure_backup_schema(cur)

    cur.execute("""
        INSERT INTO test_cases_backup (
            id, case_id, requirement_id, title, test_type,
            priority, preconditions, steps, test_data,
            expected_result, created_at, requirement_ids
        )
        SELECT
            t.id, t.case_id, t.requirement_id, t.title, t.test_type,
            t.priority, t.preconditions, t.steps, t.test_data,
            t.expected_result, t.created_at, t.requirement_ids
        FROM test_cases t
        WHERE NOT EXISTS (
            SELECT 1
            FROM test_cases_backup b
            WHERE b.id = t.id
        )
    """)


def save_test_cases(test_cases):
    conn = mysql.connector.connect(**MYSQL_CONFIG)

    try:
        cur = conn.cursor()

        # Back up existing records before saving changes.
        backup_existing_records(cur)

        inserted = 0
        updated = 0

        for case in test_cases:

            case_id = case.get("id", "").strip()
            title = case.get("title", "").strip()
            test_type = case.get("type", "").strip()

            if not case_id or not title:
                continue

            requirement_ids = normalize_requirement_ids(case)

            # Keep the first ID in the legacy column for compatibility.
            requirement_id = (
                requirement_ids[0] if requirement_ids else ""
            )

            requirement_ids_json = json.dumps(requirement_ids)

            preconditions = json.dumps(
                case.get("preconditions", [])
            )

            steps = json.dumps(case.get("steps", []))

            test_data = case.get("test_data", "")
            expected_result = case.get("expected_result", "")
            priority = case.get("priority", "")

            # Match by case ID, title and type.
            # Keep older records; update only the newest match.
            cur.execute("""
                SELECT id
                FROM test_cases
                WHERE case_id = %s
                  AND LOWER(TRIM(title)) = LOWER(TRIM(%s))
                  AND LOWER(TRIM(test_type)) = LOWER(TRIM(%s))
                ORDER BY id DESC
                LIMIT 1
            """, (case_id, title, test_type))

            existing = cur.fetchone()

            if existing:
                existing_id = existing[0]

                cur.execute("""
                    UPDATE test_cases
                    SET requirement_id = %s,
                        requirement_ids = %s,
                        title = %s,
                        test_type = %s,
                        priority = %s,
                        preconditions = %s,
                        steps = %s,
                        test_data = %s,
                        expected_result = %s
                    WHERE id = %s
                """, (
                    requirement_id,
                    requirement_ids_json,
                    title,
                    test_type,
                    priority,
                    preconditions,
                    steps,
                    test_data,
                    expected_result,
                    existing_id
                ))

                updated += 1

            else:
                cur.execute("""
                    INSERT INTO test_cases (
                        case_id, requirement_id, requirement_ids,
                        title, test_type, priority, preconditions,
                        steps, test_data, expected_result
                    )
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, (
                    case_id,
                    requirement_id,
                    requirement_ids_json,
                    title,
                    test_type,
                    priority,
                    preconditions,
                    steps,
                    test_data,
                    expected_result
                ))

                inserted += 1

        conn.commit()

        return {
            "inserted": inserted,
            "updated": updated
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def get_saved_test_cases():
    conn = mysql.connector.connect(**MYSQL_CONFIG)

    try:
        cur = conn.cursor(dictionary=True)

        cur.execute("""
            SELECT
                id,
                case_id,
                requirement_id,
                requirement_ids,
                title,
                test_type,
                priority,
                preconditions,
                steps,
                test_data,
                expected_result,
                created_at
            FROM test_cases
            ORDER BY id DESC
            LIMIT 100
        """)

        records = cur.fetchall()

        for case in records:

            value = case.get("requirement_ids")

            if isinstance(value, str):
                try:
                    value = json.loads(value)
                except json.JSONDecodeError:
                    value = []

            if not isinstance(value, list):
                value = []

            # Backward compatibility with older records.
            if not value and case.get("requirement_id"):
                value = [case["requirement_id"]]

            case["requirement_ids"] = value

            if not case.get("requirement_id") and value:
                case["requirement_id"] = value[0]

        return records

    finally:
        conn.close()
