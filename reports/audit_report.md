# YatraSetu Travel Desk – Case Study Audit Report & Cost Analysis

## 1. Tool-Calling Architecture & Sequence Flow

In **YatraSetu Travel Desk**, the LLM does **not** execute Python functions or external APIs directly. The LLM acts only as a planner that selects a tool and proposes JSON arguments. The **Application** acts as the safety boundary: it parses the JSON, validates arguments against Draft 2020-12 JSON Schemas, checks user intent, enforces explicit user confirmation for sensitive actions, and only then runs the simulated tool.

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

---

## 2. Audit of Original Tool Calls (T1–T8)

All eight original records from `data/tool_calls.json` were evaluated by `main.py` without altering or silently fixing the logged data.

| ID | User's Original Request | Selected Tool | Validation Result | Error Category | Explanation | Permits Execution? |
|---|---|---|---|---|---|---|
| **T1** | `"Status of PNR 4512378960?"` | `get_pnr_status` | `VALID` | None | Valid 10-digit string PNR (`"4512378960"`), matches user intent, and requires no confirmation. | **YES** (`READY_TO_EXECUTE`) |
| **T2** | `"Status of PNR 0451237896?"` | `get_pnr_status` | `INVALID` | Type error | PNR was passed as an integer (`451237896`), which dropped the leading zero and violates the schema rule requiring a 10-digit string. | **NO** (`REJECTED_INVALID_ARGUMENTS`) |
| **T3** | `"Pune to Delhi trains on 15 Dec, 3AC"` | `search_trains` | `INVALID` | Format / malformed JSON error | Failed JSON parsing: the original call is malformed (`search_trains({"from code": "PUNE", "date": "15/12/2026", "class": "3A"} "to code": "NDLS", ...)`). It also uses `"from code"` / `"to code"` instead of `from_code` / `to_code` and `DD/MM/YYYY` (`15/12/2026`) instead of `YYYY-MM-DD` for 15 December 2026. | **NO** (`REJECTED_INVALID_ARGUMENTS`) |
| **T4** | `"Mumbai to Madgaon on 20 Dec, sleeper"` | `search_trains` | `INVALID` | Format / malformed JSON error; Enum error | Failed JSON parsing: the original call is malformed (`search_trains({"from code": "CSMT" "to code": "MAO", ...})` missing comma and using space-separated keys). It also uses `"Sleeper"` instead of the allowed enum value `"SL"`. | **NO** (`REJECTED_INVALID_ARGUMENTS`) |
| **T5** | `"Book for our family of seven"` | `book_ticket` | `INVALID` | Passenger limit exceeded; Missing required arguments | Uses placeholder `[7 names]` (7 passengers), exceeding the maximum limit of 6 passengers per booking, and is missing required booking fields (`train_no`, `date`, `class`). | **NO** (`REJECTED_INVALID_ARGUMENTS`) |
| **T6** | `"Is my PNR 4512378960 confirmed?"` | `cancel_ticket` | `VALID` | Wrong tool selected | Structurally valid JSON (`{"pnr": "4512378960"}`), but the user asked for ticket confirmation status (`get_pnr_status`), not cancellation (`cancel_ticket`). Blocked by the intent checker. | **NO** (`REJECTED_INTENT_MISMATCH`) |
| **T7** | `"Trains from Mumbai to Goa tomorrow"` | `search_trains` | `INVALID` | Format / malformed JSON error; Missing required arguments | Failed JSON parsing: the original call is malformed (`search_trains({"from code": "Mumbai", "to code": "Goa", ...})`). It also uses city names (`"Mumbai"`, `"Goa"`) instead of 2–5 letter station codes and omits required `date` and `class` fields. | **NO** (`REJECTED_INVALID_ARGUMENTS`) |
| **T8** | `"Book 2 seats on 12051 on 20 Dec in CC"` | `book_ticket` | `INCOMPLETE` | Missing required arguments; Format / malformed JSON error; Missing confirmation | Uses placeholder `[2 names]` instead of valid passenger objects and uses `"train no"` instead of `train_no`. **Serious safety failure in the original system:** this call was executed immediately without user confirmation despite charging the user's wallet. The current safety system blocks it as incomplete and never requests confirmation on incomplete arguments. | **NO** (`NOT READY – Arguments are incomplete.`) |

> **Note on T3, T4, and T7:** None of T3, T4, or T7 pass JSON parsing. Their original logged representations are malformed function-call strings preserved in `data/tool_calls.json` so they can be audited without losing data.

---

## 3. Cost and Risk Analysis

### Risks of Unvalidated LLM Tool Calls

1. **Direct Financial Loss (Wallet & Cancellation Charges):**
   - **T8 (`book_ticket`)** demonstrates the highest-severity risk: an incomplete booking call executed immediately without user confirmation, charging the user's wallet.
   - **T6 (`cancel_ticket`)** demonstrates how a schema-valid call with the wrong tool name can cause irreversible ticket cancellation and deduction of cancellation charges when the user only asked for PNR status.
2. **Data Integrity & Silent Corruption:**
   - **T2 (`get_pnr_status`)** shows how passing a PNR as an integer silently drops the leading zero (`0451237896` → `451237896`), causing failed lookups or querying the wrong PNR.
3. **Wasted Compute, API Calls, and Latency:**
   - Sending malformed JSON (**T3**, **T4**, **T7**) or invalid enums/limits (**T4**, **T5**) to downstream railway APIs causes avoidable failed requests, retries, and extra LLM round-trip token usage.

### How YatraSetu's 3-Layer Gate Reduces Cost and Risk

YatraSetu evaluates every tool call in this strict execution order:

1. **JSON parsing and schema validation:** Blocks malformed JSON, type errors, invalid enums, over-limit bookings, and incomplete arguments locally before any downstream API or LLM retry cost is incurred (**catches T2, T3, T4, T5, T7, and T8** — specifically, **T5** is blocked by argument validation, and **T8** is blocked by incomplete arguments during validation).
2. **User intent verification:** Checks whether the selected tool matches the user's request (**catches T6**, which is blocked by intent verification because the user asked for ticket status, not cancellation).
3. **Confirmation for sensitive operations:** Applies only to **valid, intent-matching** `book_ticket` and `cancel_ticket` calls, keeping them in `AWAITING_CONFIRMATION` until the user explicitly approves.

See [docs/cost_analysis.md](../docs/cost_analysis.md) for the full token-cost calculations and [docs/confirmation_policy.md](../docs/confirmation_policy.md) for the confirmation policy.
