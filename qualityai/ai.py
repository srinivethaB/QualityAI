
import json
import re

from openai import OpenAI
from config import GROQ_API_KEY, GROQ_MODEL


# --------------------------------------------------
# GROQ AI CONNECTION
# --------------------------------------------------


def ask(prompt):

    if not GROQ_API_KEY:
        raise RuntimeError("Add your GROQ_API_KEY to the .env file.")

    client = OpenAI(
        api_key=GROQ_API_KEY,
        base_url="https://api.groq.com/openai/v1"
    )

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an experienced QA engineer. "
                        "Return complete valid JSON only. "
                        "Do not use Markdown or explanations."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.2,
            max_completion_tokens=4096,
            reasoning_effort="low"
        )

        if not response.choices:
            raise RuntimeError(
                f"Groq returned no choices. Response: {response}"
            )

        choice = response.choices[0]
        content = choice.message.content

        if not content:
            raise RuntimeError(
                "Groq returned empty content. "
                f"Finish reason: {choice.finish_reason}. "
                f"Model: {response.model}. "
                f"Usage: {response.usage}"
            )

        content = content.strip()

        if content.startswith("```"):
            content = re.sub(
                r"^```(?:json)?\s*",
                "",
                content,
                flags=re.IGNORECASE
            )
            content = re.sub(r"\s*```$", "", content)

        try:
            return json.loads(content)

        except json.JSONDecodeError as e:
            raise RuntimeError(
                f"Invalid JSON at line {e.lineno}, "
                f"column {e.colno}. "
                f"Finish reason: {choice.finish_reason}. "
                f"Response length: {len(content)} characters."
            )

    except RuntimeError:
        raise

    except Exception as e:
        raise RuntimeError(
            f"Groq API request failed: {type(e).__name__}: {e}"
        )


# --------------------------------------------------
# GENERATE MANUAL TEST CASES
# --------------------------------------------------


def make_cases(requirements):

    supplied_ids = re.findall(
        r"\bREQ-\d+\b",
        requirements,
        flags=re.IGNORECASE
    )

    expected_ids = list(dict.fromkeys(
        requirement.upper() for requirement in supplied_ids
    ))

    if not expected_ids:
        raise ValueError(
            "No requirement IDs found. Use IDs like REQ-001."
        )

    prompt = (
            "You are a QA engineer. Generate exactly 15 manual test cases.\n"
            "Return one valid JSON object only.\n\n"

            "RULES:\n"
            "- Cover all supplied requirements.\n"
            "- Include positive, negative, boundary and regression cases where relevant.\n"
            "- Avoid duplicates and invented features.\n"
            "- Use only supplied requirement IDs.\n\n"

            "MAPPING:\n"
            "- Every case must have requirement_ids as an array.\n"
            "- Map a case to every requirement it directly tests.\n"
            "- A test with both email and password empty can map to "
            "REQ-004, REQ-005 and REQ-006.\n\n"

            "FIELDS:\n"
            "id, requirement_ids, title, type, priority, preconditions, "
            "steps, test_data, expected_result.\n"
            "Types: Positive, Negative, Boundary, Regression.\n"
            "Priorities: High, Medium, Low.\n"
            "preconditions and steps must be arrays of strings.\n\n"

            "JSON FORMAT:\n"
            '{"test_cases":[{"id":"TC-001",'
            '"requirement_ids":["REQ-001"],'
            '"title":"Valid login",'
            '"type":"Positive",'
            '"priority":"High",'
            '"preconditions":["Registered user exists"],'
            '"steps":["Open login page","Enter credentials","Click Login"],'
            '"test_data":"Valid credentials",'
            '"expected_result":"User logs in successfully"}]}\n\n'

            "REQUIREMENT IDs:\n"
            + json.dumps(expected_ids)
            + "\nREQUIREMENTS:\n"
            + requirements[:4000]
    )


    data = ask(prompt)

    if not isinstance(data, dict):
        raise ValueError("Invalid JSON response.")

    test_cases = data.get("test_cases")

    if not isinstance(test_cases, list) or not test_cases:
        raise ValueError("Missing or empty test_cases array.")

    if len(test_cases) < 12 or len(test_cases) > 18:
        raise ValueError(
            f"Expected 12 to 18 test cases, received {len(test_cases)}."
        )

    required_fields = [
        "requirement_ids",
        "title",
        "type",
        "priority",
        "preconditions",
        "steps",
        "test_data",
        "expected_result"
    ]

    valid_types = [
        "Positive", "Negative", "Boundary", "Regression"
    ]

    valid_priorities = [
        "High", "Medium", "Low"
    ]

    covered_ids = set()
    seen_titles = set()

    for index, case in enumerate(test_cases, start=1):

        if not isinstance(case, dict):
            raise ValueError(
                f"Invalid test case at position {index}."
            )

        for field in required_fields:
            if field not in case or case[field] is None:
                raise ValueError(
                    f"TC-{index:03d} is missing field: {field}"
                )

        requirement_ids = case["requirement_ids"]

        if (
            not isinstance(requirement_ids, list)
            or not requirement_ids
            or not all(isinstance(x, str) for x in requirement_ids)
        ):
            raise ValueError(
                f"TC-{index:03d}: requirement_ids must be a non-empty list."
            )

        requirement_ids = list(dict.fromkeys(
            x.strip().upper() for x in requirement_ids
        ))

        unknown_ids = set(requirement_ids) - set(expected_ids)

        if unknown_ids:
            raise ValueError(
                f"TC-{index:03d} contains unknown requirement IDs: "
                + ", ".join(sorted(unknown_ids))
            )

        title = str(case["title"]).strip()

        if not title:
            raise ValueError(
                f"TC-{index:03d} has an empty title."
            )

        if title.lower() in seen_titles:
            raise ValueError(
                f"Duplicate test case title: {title}"
            )

        seen_titles.add(title)

        if case["type"] not in valid_types:
            raise ValueError(
                f"TC-{index:03d} has an invalid test type."
            )

        if case["priority"] not in valid_priorities:
            raise ValueError(
                f"TC-{index:03d} has an invalid priority."
            )

        if (
            not isinstance(case["preconditions"], list)
            or not all(isinstance(x, str) for x in case["preconditions"])
        ):
            raise ValueError(
                f"TC-{index:03d}: preconditions must be a list of strings."
            )

        if (
            not isinstance(case["steps"], list)
            or not case["steps"]
            or not all(
                isinstance(x, str) and x.strip()
                for x in case["steps"]
            )
        ):
            raise ValueError(
                f"TC-{index:03d} must contain non-empty steps."
            )

        if not isinstance(case["test_data"], str):
            raise ValueError(
                f"TC-{index:03d}: test_data must be a string."
            )

        if (
            not isinstance(case["expected_result"], str)
            or not case["expected_result"].strip()
        ):
            raise ValueError(
                f"TC-{index:03d} has an invalid expected result."
            )

        case["id"] = f"TC-{index:03d}"
        case["requirement_ids"] = requirement_ids
        case["title"] = title

        covered_ids.update(requirement_ids)

    missing_ids = set(expected_ids) - covered_ids

    if missing_ids:
        raise ValueError(
            "Missing requirement coverage: "
            + ", ".join(sorted(missing_ids))
        )

    return data


# --------------------------------------------------
# GENERATE UI TEST CASES
# --------------------------------------------------

def make_ui_cases(requirements, inventory):

    prompt = (
        "Using only the supplied DOM inventory, "
        "create UI test definitions.\n"
        "Return JSON "
        '{"ui_tests":[{"id":"UI-001","name":"...",'
        '"actions":['
        '{"action":"goto","value":"/"},'
        '{"action":"fill",'
        '"locator":{"by":"placeholder","value":"Email"},'
        '"value":"qa@example.com"},'
        '{"action":"click",'
        '"locator":{"by":"role","role":"button",'
        '"value":"Login"}},'
        '{"action":"assert_text","value":"Welcome"}]}]}\n\n'

        "Allowed actions: goto, fill, click, assert_text, "
        "assert_url_contains.\n"
        "Locator by: role, label, placeholder, text, css.\n"
        "Do not invent elements. Use only supplied inventory.\n\n"

        "Requirements: "
        + requirements[:9000]
        + "\nDOM: "
        + json.dumps(inventory)[:12000]
    )

    data = ask(prompt)

    if not isinstance(data.get("ui_tests"), list):
        raise ValueError("Missing ui_tests array.")

    return data


# --------------------------------------------------
# GENERATE API TEST CASES
# --------------------------------------------------

def make_api_cases(requirements):

    prompt = (
        "Create API tests only when endpoint details are explicit.\n"
        "Return JSON "
        '{"api_tests":[{"id":"API-001","name":"...",'
        '"method":"GET","path":"/health",'
        '"expected_status":200,"headers":{},'
        '"json_body":null}],"notes":"..."}\n\n'

        "Only relative paths and methods GET, POST, PUT, PATCH, DELETE.\n"
        "Do not invent endpoints.\n\n"

        "Requirements: "
        + requirements[:9000]
    )

    data = ask(prompt)

    if not isinstance(data.get("api_tests"), list):
        raise ValueError("Missing api_tests array.")

    return data


# --------------------------------------------------
# GENERATE SQL VALIDATION QUERIES
# --------------------------------------------------

def make_sql(requirements):

    data = ask(
        "Suggest SELECT-only SQL validation queries.\n"
        'Return JSON {"queries":[{"purpose":"...",'
        '"sql":"SELECT ..."}]}.\n'
        "If schema is absent, clearly mark assumptions.\n"
        "Never suggest write or DDL statements.\n\n"
        "Requirements: "
        + requirements[:8000]
    )

    if not isinstance(data, dict):
        raise ValueError("Invalid SQL response.")

    for q in data.get("queries", []):

        sql = q.get("sql", "").strip().lower()

        if not sql.startswith("select") or any(
            keyword in sql
            for keyword in [
                ";drop",
                ";delete",
                ";update",
                ";alter",
                ";truncate"
            ]
        ):
            raise ValueError(
                "Unsafe SQL suggestion rejected."
            )

    return data
