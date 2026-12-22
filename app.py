
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from qualityai.documents import extract_text
from qualityai.ai import make_cases, make_ui_cases, make_api_cases, make_sql
from qualityai.inspect import inspect
from qualityai.builders import build_ui, build_api


# --------------------------------------------------
# Project directories
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent
GEN = ROOT / "generated"
TESTS = ROOT / "generated_tests"
REPORTS = ROOT / "reports"

for folder in (GEN, TESTS, REPORTS):
    folder.mkdir(exist_ok=True)


# --------------------------------------------------
# Helper function: Extract requirement IDs
# --------------------------------------------------

def extract_requirement_ids(requirements):
    ids = re.findall(
        r"\bREQ-\d+\b",
        requirements,
        flags=re.IGNORECASE
    )

    return list(dict.fromkeys(
        requirement.upper() for requirement in ids
    ))


# --------------------------------------------------
# Streamlit configuration
# --------------------------------------------------

st.set_page_config(
    page_title="QualityAI",
    page_icon="🧪",
    layout="wide"
)

st.title("🧪 QualityAI")

st.caption(
    "AI-assisted requirements analysis, test generation "
    "and controlled execution"
)

st.warning(
    "Only test websites/APIs you own or are explicitly "
    "authorized to test. Review generated tests before execution."
)


# --------------------------------------------------
# Requirements input
# --------------------------------------------------

up = st.file_uploader(
    "Upload requirements (PDF, DOCX, TXT)",
    type=["pdf", "docx", "txt"]
)

req = st.text_area(
    "Or paste requirements",
    height=140
)

if up:
    try:
        req = (
            req + "\n" + extract_text(up.name, up.getvalue())
        ).strip()

        st.success("Document text extracted.")

    except Exception as e:
        st.error(str(e))


# --------------------------------------------------
# Application URLs
# --------------------------------------------------

url = st.text_input(
    "Authorized UI application URL",
    placeholder="http://localhost:8000"
)

api = st.text_input(
    "Authorized API base URL (optional)",
    placeholder="http://localhost:8000/api"
)


# --------------------------------------------------
# Manual test case generation
# --------------------------------------------------

c1, c2 = st.columns(2)

with c1:

    if st.button(
        "Generate manual test cases",
        disabled=not req
    ):

        try:
            d = make_cases(req)

            st.session_state["manual"] = d

            (GEN / "test_cases.json").write_text(
                json.dumps(d, indent=2),
                encoding="utf-8"
            )

            st.success("Manual test cases generated.")

        except Exception as e:
            st.error(str(e))


# --------------------------------------------------
# Website DOM inspection
# --------------------------------------------------

with c2:

    if st.button(
        "Inspect website DOM",
        disabled=not url
    ):

        try:
            d = inspect(url)

            st.session_state["dom"] = d

            (GEN / "dom_inventory.json").write_text(
                json.dumps(d, indent=2),
                encoding="utf-8"
            )

            st.success(
                f"Inspected {len(d['elements'])} elements "
                f"on {d['title']}"
            )

        except Exception as e:
            st.error(str(e))


# --------------------------------------------------
# Display and save manual test cases
# --------------------------------------------------

if "manual" in st.session_state:

    st.subheader("Generated test cases")

    st.dataframe(
        st.session_state["manual"]["test_cases"],
        width="stretch"
    )

    st.download_button(
        "Download test cases JSON",
        json.dumps(
            st.session_state["manual"],
            indent=2
        ),
        "test_cases.json",
        mime="application/json",
        key="download_test_cases"
    )

    if st.button(
        "Save generated cases to MySQL (optional)",
        key="save_manual_cases"
    ):

        try:
            from qualityai.mysql_store import save_test_cases

            save_test_cases(
                st.session_state["manual"]["test_cases"]
            )

            st.success("Saved test cases to MySQL.")

        except Exception as e:
            st.error(
                "MySQL save failed. Check .env and database setup: "
                + str(e)
            )


# --------------------------------------------------
# View previously saved test cases
# --------------------------------------------------

st.divider()

st.subheader("📚 Saved Test Cases")

if st.button(
    "View Saved Test Cases",
    key="view_saved_cases"
):

    try:
        from qualityai.mysql_store import get_saved_test_cases

        saved_cases = get_saved_test_cases()

        if saved_cases:

            st.success(
                f"Retrieved {len(saved_cases)} saved test cases."
            )

            st.dataframe(
                saved_cases,
                width="stretch",
                hide_index=True
            )

        else:
            st.info("No test cases found in the database.")

    except Exception as e:
        st.error(
            "Unable to retrieve saved test cases: " + str(e)
        )


# --------------------------------------------------
# Requirement Traceability Matrix (RTM)
# --------------------------------------------------

st.divider()

st.header("📊 Requirement Traceability Matrix")

st.caption(
    "Maps requirements to generated or saved test cases "
    "and identifies requirements without test coverage."
)

if st.button(
    "Generate Requirement Traceability Matrix",
    disabled=not req,
    key="generate_rtm"
):

    try:
        requirement_ids = extract_requirement_ids(req)

        if not requirement_ids:

            st.warning(
                "No requirement IDs found. "
                "Please provide IDs such as REQ-001."
            )

            st.session_state.pop("rtm", None)

        else:

            # Prefer latest generated test cases.
            # Use MySQL only when generated cases are unavailable.

            if (
                "manual" in st.session_state
                and st.session_state["manual"].get("test_cases")
            ):

                source_cases = (
                    st.session_state["manual"]["test_cases"]
                )

                source_name = "Latest generated test cases"

            else:

                from qualityai.mysql_store import get_saved_test_cases

                source_cases = get_saved_test_cases()
                source_name = "Saved MySQL test cases"

            known_ids = set(requirement_ids)

            # Normalize requirement IDs from old and new formats.

            def get_case_requirement_ids(case):

                ids = case.get("requirement_ids")

                if isinstance(ids, str):

                    try:
                        ids = json.loads(ids)
                    except json.JSONDecodeError:
                        ids = ids.split(",")

                # Backward compatibility with old records.

                if not ids:
                    old_id = case.get("requirement_id")
                    ids = [old_id] if old_id else []

                if isinstance(ids, str):
                    ids = [ids]

                if not isinstance(ids, list):
                    ids = []

                return list(dict.fromkeys(
                    str(item).strip().upper()
                    for item in ids
                    if item and str(item).strip()
                ))

            normalized_cases = []

            for case in source_cases:

                normalized_cases.append({
                    "case": case,
                    "requirement_ids": get_case_requirement_ids(case)
                })

            # Build requirement-wise RTM.

            rtm_rows = []

            for requirement_id in requirement_ids:

                mapped_cases = [
                    item["case"]
                    for item in normalized_cases
                    if requirement_id in item["requirement_ids"]
                ]

                test_case_ids = [
                    str(
                        case.get("case_id")
                        or (
                            case.get("id")
                            if str(case.get("id", "")).startswith("TC-")
                            else ""
                        )
                        or ""
                    )
                    for case in mapped_cases
                ]

                test_case_titles = [
                    str(case.get("title") or "")
                    for case in mapped_cases
                ]

                rtm_rows.append({
                    "Requirement ID": requirement_id,
                    "Test Case Count": len(mapped_cases),
                    "Test Case IDs": ", ".join(test_case_ids),
                    "Test Case Titles": " | ".join(test_case_titles),
                    "Coverage Status": (
                        "Covered" if mapped_cases
                        else "Not Covered"
                    )
                })

            covered = sum(
                1 for row in rtm_rows
                if row["Coverage Status"] == "Covered"
            )

            total = len(rtm_rows)

            coverage = (
                (covered / total) * 100
                if total else 0
            )

            # Find cases with missing or unknown requirement IDs.

            unmapped_cases = []

            for item in normalized_cases:

                ids = item["requirement_ids"]

                if not ids or not set(ids).issubset(known_ids):

                    case = item["case"]

                    unmapped_cases.append({
                        "Test Case ID": (
                            case.get("case_id")
                            or (
                                case.get("id")
                                if str(case.get("id", "")).startswith("TC-")
                                else ""
                            )
                            or ""
                        ),
                        "Requirement IDs": ", ".join(ids),
                        "Title": case.get("title", "")
                    })

            st.session_state["rtm"] = {
                "rows": rtm_rows,
                "covered": covered,
                "total": total,
                "coverage": coverage,
                "unmapped": unmapped_cases,
                "source": source_name
            }

            st.success(
                "Requirement Traceability Matrix generated."
            )

    except Exception as e:

        st.error(
            "Unable to generate RTM: " + str(e)
        )


# --------------------------------------------------
# Display RTM - Single section only
# --------------------------------------------------

if "rtm" in st.session_state:

    rtm = st.session_state["rtm"]

    st.caption("Data source: " + rtm["source"])

    st.subheader("Coverage Summary")

    m1, m2, m3 = st.columns(3)

    m1.metric(
        "Total Requirements",
        rtm["total"]
    )

    m2.metric(
        "Covered Requirements",
        rtm["covered"]
    )

    m3.metric(
        "Requirement Coverage",
        f"{rtm['coverage']:.1f}%"
    )

    st.progress(rtm["coverage"] / 100)

    st.subheader("Requirement-wise Coverage")

    st.dataframe(
        rtm["rows"],
        width="stretch",
        hide_index=True
    )

    uncovered = [
        row for row in rtm["rows"]
        if row["Coverage Status"] == "Not Covered"
    ]

    if uncovered:

        st.warning(
            f"{len(uncovered)} requirement(s) have no mapped test cases."
        )

        st.write("Requirements needing test cases:")

        for row in uncovered:
            st.write("- " + row["Requirement ID"])

    else:

        st.success(
            "All requirements have at least one mapped test case."
        )

    if rtm["unmapped"]:

        st.warning(
            f"{len(rtm['unmapped'])} test case(s) have "
            "missing or unmatched requirement IDs."
        )

        st.dataframe(
            rtm["unmapped"],
            width="stretch",
            hide_index=True
        )

    else:

        st.success(
            "All test cases have valid requirement mappings."
        )

    st.download_button(
        "Download RTM as JSON",
        json.dumps(rtm, indent=2, default=str),
        "requirement_traceability_matrix.json",
        mime="application/json",
        key="download_rtm"
    )


# --------------------------------------------------
# Display DOM inventory
# --------------------------------------------------

if "dom" in st.session_state:

    with st.expander("DOM inventory"):
        st.json(st.session_state["dom"])


# --------------------------------------------------
# UI test generation
# --------------------------------------------------

if st.button(
    "Generate Playwright suite",
    disabled=not req or "dom" not in st.session_state,
    key="generate_ui_suite"
):

    try:
        d = make_ui_cases(
            req,
            st.session_state["dom"]
        )

        build_ui(d, TESTS)

        st.session_state["ui"] = d

        st.success(
            "Constrained pytest/Playwright suite generated."
        )

    except Exception as e:
        st.error(str(e))


# --------------------------------------------------
# UI test execution
# --------------------------------------------------

if "ui" in st.session_state:

    st.json(st.session_state["ui"])

    if st.button(
        "Execute generated UI tests",
        key="execute_ui_tests"
    ):

        env = os.environ.copy()
        env["QUALITYAI_BASE_URL"] = url

        try:

            r = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    str(TESTS / "test_ai_generated_ui.py"),
                    "-v",
                    "--html=" + str(REPORTS / "ui_report.html"),
                    "--self-contained-html"
                ],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                timeout=180
            )

            st.code(
                r.stdout[-10000:] + "\n" + r.stderr[-3000:]
            )

            st.write(
                "pytest exit code:",
                r.returncode
            )

            if (REPORTS / "ui_report.html").exists():

                st.success(
                    "HTML report saved in reports/ui_report.html"
                )

        except Exception as e:
            st.error(str(e))

    st.download_button(
        "Download generated UI test definitions",
        json.dumps(
            st.session_state["ui"],
            indent=2
        ),
        "ui_tests.json",
        mime="application/json",
        key="download_ui_tests"
    )


# --------------------------------------------------
# API test generation
# --------------------------------------------------

st.divider()

st.subheader("API test generation")

if st.button(
    "Generate API test suite",
    disabled=not req,
    key="generate_api_suite"
):

    try:
        d = make_api_cases(req)

        build_api(d, TESTS)

        st.session_state["api_tests"] = d

        st.json(d)

    except Exception as e:
        st.error(str(e))


# --------------------------------------------------
# API test execution
# --------------------------------------------------

if "api_tests" in st.session_state:

    if st.button(
        "Execute API tests",
        disabled=not api,
        key="execute_api_tests"
    ):

        env = os.environ.copy()
        env["QUALITYAI_API_BASE_URL"] = api

        try:

            r = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    str(TESTS / "test_ai_generated_api.py"),
                    "-v",
                    "--html=" + str(REPORTS / "api_report.html"),
                    "--self-contained-html"
                ],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                timeout=180
            )

            st.code(
                r.stdout[-10000:] + "\n" + r.stderr[-3000:]
            )

            st.write(
                "pytest exit code:",
                r.returncode
            )

            if (REPORTS / "api_report.html").exists():

                st.success(
                    "HTML report saved in reports/api_report.html"
                )

        except Exception as e:
            st.error(str(e))


# --------------------------------------------------
# SQL validation assistance
# --------------------------------------------------

st.divider()

st.subheader(
    "SQL validation assistance (read-only suggestions)"
)

if st.button(
    "Suggest SELECT queries",
    disabled=not req,
    key="suggest_sql"
):

    try:
        st.session_state["sql"] = make_sql(req)

    except Exception as e:
        st.error(str(e))


if "sql" in st.session_state:

    st.json(st.session_state["sql"])

    st.caption(
        "SQL is not executed by this app. "
        "Review queries and schema assumptions yourself."
    )
