# QualityAI – AI-Powered Software Testing Assistant

QualityAI is a Python-based QA assistant that helps simplify software testing activities using AI. It generates test cases from software requirements, creates a Requirement Traceability Matrix (RTM), stores test cases in MySQL, and supports automated UI and API testing.

The project combines AI-assisted test design with practical QA automation workflows.

## Features

### 1. AI-Based Test Case Generation
- Generate test cases from manually entered requirements.
- Upload PDF, DOCX, and TXT requirement documents.
- Generate positive and negative test scenarios.
- Include test steps, preconditions, test data, expected results, and priorities.
- Assign requirement IDs to test cases.

### 2. Test Case Management
- Save generated test cases in MySQL.
- Retrieve previously saved test cases.
- Maintain test case details and requirement mappings.

### 3. Requirement Traceability Matrix (RTM)
- Map requirements to their associated test cases.
- Identify covered and uncovered requirements.
- Display test coverage percentage.
- Download the generated RTM as JSON.

### 4. UI Testing with Playwright
- Inspect web application DOM elements.
- Generate UI automation test scripts.
- Execute generated Playwright tests.
- View execution results and HTML reports.

### 5. API Testing
- Generate API test scripts from endpoint requirements.
- Support HTTP request validation.
- Execute generated API tests.
- View execution results and HTML reports.

### 6. SQL Assistance
- Generate SQL query suggestions using AI.
- Display generated queries for review.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| AI Integration | Groq API |
| UI Automation | Playwright |
| Test Framework | Pytest |
| Database | MySQL |
| Document Processing | PyPDF, python-docx |
| Environment Management | python-dotenv |

## Project Structure

```text
QualityAI/
│
├── app.py
├── requirements.txt
├── .env
├── .gitignore
│
├── qualityai/
│   ├── ai.py
│   ├── documents.py
│   ├── mysql_store.py
│   ├── inspect.py
│   └── builders.py
│
├── generated/
│   ├── test_cases.json
│   └── dom_inventory.json
│
├── generated_tests/
│   ├── test_ai_generated_ui.py
│   └── test_ai_generated_api.py
│
└── reports/
    ├── ui_report.html
    └── api_report.html
```

*Generated files and reports may appear after running the application.*

## Installation and Setup

### Prerequisites
- Python 3.12 or later
- MySQL Server
- MySQL Workbench (optional)
- Groq API key

### 1. Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd QualityAI
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root and add your Groq API key using the variable name expected by the application.

Do not upload your API key or `.env` file to GitHub.

### 5. Configure MySQL

- Start your MySQL server.
- Create the database named `qualityai`.
- Configure the database connection details in the application.
- Ensure the required tables are available.

### 6. Run the Application

```bash
streamlit run app.py
```

Open the local URL displayed in the terminal, usually:

```text
http://localhost:8501
```

## How to Use QualityAI

1. Enter software requirements or upload a PDF, DOCX, or TXT document.
2. Generate test cases using AI.
3. Review the generated test cases and their requirement mappings.
4. Save test cases to the MySQL database.
5. Generate the Requirement Traceability Matrix.
6. Provide a web application URL to inspect the DOM and generate UI automation tests.
7. Provide API endpoint requirements to generate API automation tests.
8. Execute the generated tests and review the results and HTML reports.
9. Generate SQL query suggestions when required.

## Sample Testing

The application was tested with:

- **UI Testing:** SauceDemo
- **API Testing:** JSONPlaceholder

Sample execution results during development:

| Test Type | Tests Executed | Result |
|---|---:|---|
| UI Automation | 3 | 3 Passed |
| API Automation | 3 | 3 Passed |

These are development test results, not guaranteed results for every target application.

## Project Objective

The objective of QualityAI is to explore how AI can assist software testers in requirement analysis, test case design, traceability, and automation script generation.

It demonstrates the integration of AI with manual testing concepts, database management, and UI/API automation.

## Future Enhancements

- Improve test case coverage and generation quality.
- Add more API validation scenarios.
- Expand automated test execution capabilities.
- Improve reporting and test result analysis.

## Author

Developed as a personal QA portfolio project to demonstrate practical software testing, Python development, AI integration, and test automation skills.
