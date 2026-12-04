# AI CRM Workflow Assistant

An AI-powered CRM workflow automation application built using Python, Streamlit, Pandas and Groq API. The system helps sales teams manage leads, identify duplicates, monitor follow-ups, understand customer requirements and generate intelligent next-action recommendations.

## 1. Project Overview

Managing customer leads manually can result in missed follow-ups, duplicate records and delayed responses.

The AI CRM Workflow Assistant simplifies this process by combining rule-based CRM automation with Generative AI.

The application analyzes CRM lead information, identifies important sales activities and provides AI-powered insights to support better decision-making.

### Key Objectives

- Automate lead priority classification.
- Identify potential duplicate customer records.
- Detect overdue follow-ups.
- Suggest follow-up dates when dates are missing.
- Summarize customer requirements using AI.
- Identify customer buying intent.
- Recommend the next sales action.
- Maintain activity and approval history.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development and business logic |
| Streamlit | Interactive web application and dashboard |
| Pandas | CRM data loading and processing |
| Groq API | Generative AI integration |
| LLM | Customer-note analysis and recommendations |
| CSV | Lead data storage |
| JSON | Activity log and approval history |
| python-dotenv | Secure environment variable management |
| Pytest | Automated testing |

## 3. System Architecture

The application follows a modular architecture that separates the user interface, CRM business logic, data processing and AI analysis.

### Architecture Pipeline

```text
              USER
                |
                v
       STREAMLIT DASHBOARD
                |
                v
          CRM APPLICATION
                |
                v
         LOAD CRM DATA
          (leads.csv)
                |
                v
       DATA PROCESSING
                |
        +-------+--------+
        |                |
        v                v
   RULE ENGINE       AI ENGINE
        |                |
        v                v
   Lead Priority     Groq API
   Duplicate Check       |
   Follow-up Check       v
   Missing Dates     AI Analysis
        |            - Note Summary
        |            - Buying Intent
        |            - Next Action
        |                |
        +-------+--------+
                |
                v
        COMBINED RESULTS
                |
                v
         CRM DASHBOARD
                |
        +-------+--------+
        |                |
        v                v
    ACTIVITY LOG    APPROVAL HISTORY
        |
        v
     USER REVIEW
```

## 4. Application Workflow

### Step 1: CRM Data Loading

The application reads lead information from the CSV file using Pandas.

The data includes:

- Lead ID
- Customer name
- Company
- Lead status
- Customer requirement or notes
- Email address
- Phone number
- Last contact date
- Next follow-up date

### Step 2: Data Processing

The CRM system processes the lead records and prepares the data for analysis.

This includes handling missing dates, validating available information and preparing customer details for duplicate detection.

### Step 3: Rule-Based Lead Priority

The rule engine evaluates lead information and classifies leads into three priority levels:

- **High:** Strong buying signals, urgent requirements or immediate demo requests.
- **Medium:** Active interest, pricing enquiries or requirements that need further discussion.
- **Low:** General enquiries or future interest without immediate urgency.

The system also provides reasons for the assigned priority.

### Step 4: Duplicate Detection

The application checks customer records using email addresses and phone numbers.

When matching records are identified:

- The system flags potential duplicates.
- It displays the matching records.
- It does not automatically merge or delete customer records.

This helps prevent accidental loss of CRM information.

### Step 5: Follow-up Monitoring

The system checks the next follow-up date against the current date.

It identifies:

- Overdue follow-ups.
- Upcoming follow-ups.
- Missing follow-up dates.

For leads without a follow-up date, the system can suggest a date for user review.

Existing follow-up dates should not be overwritten without approval.

### Step 6: AI-Powered Customer Analysis

The application integrates the Groq API to analyze customer notes using a language model.

AI analysis includes:

1. Customer requirement summarization.
2. Buying-intent identification.
3. Suggested next sales action.

Example:

**Customer note:**

"Wants a demo by Monday. The decision-maker will join."

**AI analysis:**

- Summary: Customer is interested in a product demonstration.
- Buying intent: High.
- Suggested action: Schedule a product demo and confirm the decision-maker's availability.

AI recommendations support the CRM workflow but do not replace the deterministic rule checks.

### Step 7: Results and Activity Tracking

The application presents the processed CRM information through the Streamlit dashboard.

The system maintains activity information and approval history using JSON files.

Users can review the identified issues and suggested actions before making changes.

## 5. Rule Engine vs AI Engine

The application combines two different approaches.

| Rule-Based Engine | AI Engine |
|---|---|
| Lead priority classification | Customer-note summarization |
| Duplicate detection | Buying-intent analysis |
| Overdue follow-up detection | Next-action recommendations |
| Missing follow-up detection | Understanding customer context |
| Predictable business rules | Natural-language understanding |

**Why use both?**

Rule-based automation is suitable for predictable CRM operations. Generative AI is useful for understanding unstructured customer notes and generating recommendations.

Combining both approaches makes the application more practical and reliable.

## 6. Error Handling

The application should handle AI API failures separately from CRM business logic.

For example:

- Invalid API key.
- API connection failure.
- Request timeout.
- Unexpected AI response.

If AI analysis fails, rule-based CRM checks should still execute and display their results.

This ensures that the core CRM workflow does not depend entirely on external AI services.

## 7. Project Structure

```text
CRM-Assistant/
│
├── app.py
│   └── Streamlit application and dashboard
│
├── crm.py
│   └── CRM business logic and automation
│
├── data/
│   └── leads.csv
│       └── Sample CRM lead records
│
├── tests/
│   └── test_crm.py
│       └── CRM functionality tests
│
├── activity_log.json
│   └── Activity tracking
│
├── approval_history.json
│   └── Approval records
│
├── requirements.txt
│   └── Project dependencies
│
├── .env.example
│   └── Environment variable template
│
├── .gitignore
│   └── Files excluded from Git
│
└── README.md
    └── Project documentation
```

## 8. Installation and Setup

### Prerequisites

- Python 3.10 or newer.
- Git.
- GitHub account.
- Groq API key.

### Step 1: Clone the repository

```bash
git clone https://github.com/harish004k/CRM-Assistant.git
```

```bash
cd CRM-Assistant
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\activate
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure the API key

Create a `.env` file in the project root:

```text
GROQ_API_KEY=your_groq_api_key
```

Never upload your actual `.env` file or API key to GitHub.

### Step 5: Run the application

```bash
streamlit run app.py
```

The application will open in your browser.

## 9. Testing

The project includes automated tests for important CRM scenarios.

Test cases include:

- Duplicate email and phone detection.
- Overdue follow-up detection.
- Missing follow-up date detection.
- Future follow-up and low-urgency leads.
- AI API failure handling.

Run the tests using:

```bash
pip install pytest
```

```bash
pytest -v
```

## 10. Sample Use Case

Consider a customer who requests a product demonstration and mentions that the decision-maker will attend.

The CRM application can:

1. Load the customer's information.
2. Evaluate the lead using business rules.
3. Assign an appropriate priority.
4. Check for duplicate records.
5. Check the follow-up date.
6. Send customer notes for AI analysis.
7. Generate a summary and recommended next action.
8. Display the results for the sales team.

This reduces manual CRM work and helps sales teams respond to customer enquiries more effectively.

## 11. Future Enhancements

- Database integration using PostgreSQL or MySQL.
- CRM authentication and role-based access.
- Advanced lead scoring using machine learning.
- Email and WhatsApp follow-up automation.
- Sales analytics and performance reports.
- CRM integrations with external platforms.
- AI-powered lead conversion prediction.

## 12. Learning Outcomes

Through this project, I worked on:

- Python application development.
- Modular programming and business logic.
- Data processing with Pandas.
- REST API integration.
- Generative AI integration using Groq.
- Prompt engineering and structured AI responses.
- Streamlit dashboard development.
- Exception handling and automated testing.
- Git and GitHub version control.

## Author

**Harish Kumar K.**

GitHub: https://github.com/harish004k

**Project:** AI CRM Workflow Assistant

**Technologies:** Python | SQL (if integrated) | Streamlit | Pandas | Generative AI | Groq API

---

*This project was developed as a practical demonstration of combining traditional CRM automation with Generative AI.*
