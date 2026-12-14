# Human-in-the-Loop Confirmation Policy

YatraSetu enforces an explicit confirmation policy in [`agent/confirmation.py`](../agent/confirmation.py) based on the tool definitions in [`tools/tool_definitions.py`](../tools/tool_definitions.py).

## 1. Confirmation Policy Table

| Tool | Confirmation required |
|---|---|
| `get_pnr_status` | No |
| `search_trains` | No |
| `book_ticket` | Yes |
| `cancel_ticket` | Yes |

---

## 2. Rationale

- **Read-only operations (`get_pnr_status`, `search_trains`):** These tools only retrieve information and have no side effects. Once their arguments are valid and match the user's intent, they can proceed without interrupting the user.
- **Sensitive operations (`book_ticket`, `cancel_ticket`):**
  - `book_ticket` **charges the user's wallet**.
  - `cancel_ticket` **issues a refund after deducting the cancellation charge**, and **cancellation is irreversible**.
  - Neither action may execute without explicit user approval (`user_confirmed=True`). A missing confirmation is never treated as approval.

---

## 3. T8 Confirmation Message & Safety Analysis

When a `book_ticket` call has complete, valid arguments and matching user intent (for example, 2 passengers on train `12051` for `2026-12-20` in `CC`), YatraSetu generates the following confirmation prompt before execution:

> "You are about to book 2 seats on train 12051 for 20 December 2026 in AC Chair Car (CC). This booking will charge your wallet. Do you confirm that you want to proceed?"

### Why T8 Was Unsafe in the Original System

In the original case-study log, **T8** was executed immediately without user confirmation. This was unsafe for two reasons:

1. **No user confirmation:** A wallet-charging booking ran automatically without explicit user approval.
2. **Incomplete arguments:** The call used placeholder passenger data (`[2 names]`) and the invalid key `"train no"` instead of `"train_no"`.

In the current YatraSetu pipeline, **T8** is stopped at the **validation** step (`INCOMPLETE` / `NOT READY – Arguments are incomplete.`), and confirmation is never requested for structurally incomplete calls.
