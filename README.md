# YatraSetu Travel Desk – Tool Call Validator

## Project Objective

**YatraSetu Travel Desk – Tool Call Validator** is an MCA Agentic AI case-study project that demonstrates how an application safely sits between an LLM and backend tools by:

1. Parsing and validating LLM-generated JSON arguments against strict JSON Schemas.
2. Verifying that the selected tool matches the user's actual intent.
3. Preventing sensitive actions (wallet-charging bookings and irreversible cancellations) from executing without explicit user confirmation.

> **Simulation Notice:** This is a **simulated tool-call validation system**, not a live LLM integration, Indian Railways API client, or real payment/booking service.

## Problem Statement

When an LLM calls travel tools without strict application-side guardrails, several real-world failures occur (as seen in the eight case-study calls **T1–T8**):

- Malformed JSON syntax and incorrect argument types (such as an integer PNR dropping its leading zero).
- Invalid travel class names, wrong date formats, city names instead of station codes, and passenger counts exceeding limits.
- Wrong-tool selection (for example, invoking `cancel_ticket` when the user asked for PNR status).
- Sensitive actions executing immediately without user confirmation.

## Main Features

- **Strict JSON Schema Validation (Draft 2020-12):** Validates `get_pnr_status`, `search_trains`, `book_ticket`, and `cancel_ticket` arguments using `Draft202012Validator` and `FormatChecker()`.
- **Malformed & Placeholder Handling:** Detects malformed JSON syntax without silently altering original logged calls, and flags placeholder passenger data (`[7 names]`, `[2 names]`) safely.
- **Keyword-Based Intent Checker:** Ensures status inquiries are never mistaken for cancellation or booking requests.
- **Human-in-the-Loop Confirmation Policy:** Keeps valid, intent-matching `book_ticket` and `cancel_ticket` calls in `AWAITING_CONFIRMATION` until explicitly approved.
- **CLI Audit Runner & Unit Test Suite:** Evaluates all eight sample calls (`T1–T8`) and verifies 26 unit tests.

## Technology Stack

- **Python 3**
- **JSON** & **JSON Schema (Draft 2020-12)**
- **`jsonschema`** library
- **Python `unittest`** for testing
- **Mermaid** for sequence diagrams

## Complete Project Structure

```text
YatraSetu/
├── main.py
├── tools/
│   ├── __init__.py
│   ├── tool_definitions.py
│   └── schemas.py
├── validator/
│   ├── __init__.py
│   └── validation.py
├── agent/
│   ├── __init__.py
│   ├── intent_checker.py
│   └── confirmation.py
├── data/
│   └── tool_calls.json
├── docs/
│   ├── json_schema.md
│   ├── cost_analysis.md
│   └── confirmation_policy.md
├── reports/
│   └── audit_report.md
├── tests/
│   ├── test_validation.py
│   └── test_agent.py
├── .gitignore
├── requirements.txt
└── README.md
```

## Setup Instructions

1. Navigate to the project directory:
   ```bash
   cd YatraSetu
   ```

2. Create and activate a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install the required dependency:
   ```bash
   pip install -r requirements.txt
   ```

## Run Instructions

Run the CLI validator on all eight sample tool calls (`T1–T8`):

```bash
python3 main.py
```

## Test Instructions

Run the full `unittest` suite:

```bash
python3 -m unittest discover -s tests -v
```

## Tool-Calling Sequence Diagram

In an Agentic AI application, **the LLM never executes Python functions itself**. The LLM only selects a tool and requests a JSON tool call; the **Application** validates arguments, verifies user intent, enforces confirmation for sensitive actions, executes the simulated tool, and returns the result.

```mermaid
sequenceDiagram
    actor User
    participant App as Application (YatraSetu)
    participant LLM

    User->>App: Submit travel request
    App->>LLM: Forward request + tool definitions
    LLM-->>App: Return tool call (tool name + JSON arguments)
    App->>App: Parse JSON & validate against JSON Schema
    App->>App: Check user intent matches selected tool

    alt Invalid/incomplete arguments or intent mismatch
        App-->>User: Reject execution (do not run tool)
    else Valid, intent-matching read-only tool
        App->>App: Execute simulated tool (READY_TO_EXECUTE)
        App-->>LLM: Send tool result
        LLM-->>User: Return final response
    else Valid, intent-matching sensitive tool
        App->>User: Request explicit confirmation
        alt User approves
            User-->>App: Confirm execution
            App->>App: Execute simulated tool (READY_TO_EXECUTE)
            App-->>LLM: Send tool result
            LLM-->>User: Return final response
        else User rejects
            User-->>App: Reject execution
            App-->>User: Cancel action (prevent execution)
        end
    end
```

## Documentation

- [Audit Report & Risk Analysis](reports/audit_report.md)
- [JSON Schema Documentation](docs/json_schema.md)
- [Token Cost Analysis](docs/cost_analysis.md)
- [Confirmation Policy](docs/confirmation_policy.md)

## Limitations

- This is a **simulated tool-call validation system**, not a live LLM integration or real Indian Railways booking/payment service.
- Intent verification uses simple keyword rules rather than semantic NLP models, so phrasing outside the supported keywords may not be recognized.
- `T8` uses placeholder passenger data (`[2 names]`) preserved from the original case study, so full passenger-object schema validation cannot be completed for `T8`.
- The five-digit `train_no` pattern (`^[0-9]{5}$`) is a project assumption for schema completeness.
