# JSON Schema Documentation (`search_trains` and `book_ticket`)

YatraSetu uses **JSON Schema Draft 2020-12** in [`tools/schemas.py`](../tools/schemas.py) to validate tool-call arguments before any tool can be considered for execution.

> **Project Assumption Notes:**
> - The five-digit train-number pattern (`^[0-9]{5}$`) used in `book_ticket` is a project assumption, not an explicit requirement from the original case study.
> - The station-code pattern (`^[A-Z]{2,5}$`) used in `search_trains` is a project-level validation rule; the original case study does not explicitly prescribe this exact character length.

---

## 1. JSON Schema Properties Explained

| Property | Beginner-Friendly Explanation |
|---|---|
| `type` | Checks the kind of data allowed (for example, `"object"`, `"string"`, or `"array"`). Prevents numbers like `451237896` from being accepted where a string is expected. |
| `required` | Lists the field names that **must** be present in the JSON object. If any required field is missing, validation fails. |
| `additionalProperties` | Set to `false` so unexpected or misspelled keys (such as `"from code"` or `"train no"` with spaces) are rejected immediately. |
| `pattern` | A regular expression that a string must match—for example, `^[A-Z]{2,5}$` for station codes or `^[0-9]{10}$` for 10-digit PNRs. |
| `enum` | Restricts a field to a fixed list of allowed values. For travel class, only `["SL", "3A", "2A", "1A", "CC"]` are accepted. |
| `minItems` | Sets the minimum number of elements allowed in an array (at least `1` passenger in `book_ticket`). |
| `maxItems` | Sets the maximum number of elements allowed in an array (at most `6` passengers in `book_ticket`). |
| `format` | Checks standard string formats such as `"date"` (`YYYY-MM-DD`). With `FormatChecker()`, invalid calendar dates are rejected. |

---

## 2. `search_trains` Schema

Actual definition from `tools/schemas.py`:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "search_trains",
  "type": "object",
  "properties": {
    "from_code": {
      "type": "string",
      "pattern": "^[A-Z]{2,5}$"
    },
    "to_code": {
      "type": "string",
      "pattern": "^[A-Z]{2,5}$"
    },
    "date": {
      "type": "string",
      "format": "date",
      "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"
    },
    "class": {
      "type": "string",
      "enum": ["SL", "3A", "2A", "1A", "CC"]
    }
  },
  "required": ["from_code", "to_code", "date", "class"],
  "additionalProperties": false
}
```

### Valid Example (`search_trains`)

```json
{
  "from_code": "PUNE",
  "to_code": "NDLS",
  "date": "2026-12-15",
  "class": "3A"
}
```

### Invalid Example (`search_trains`)

```json
{
  "from_code": "Mumbai",
  "to_code": "Goa",
  "date": "15/12/2026",
  "class": "Sleeper"
}
```

Why it fails: `"Mumbai"` and `"Goa"` fail `^[A-Z]{2,5}$`, `"15/12/2026"` fails `YYYY-MM-DD`, and `"Sleeper"` is not in `["SL", "3A", "2A", "1A", "CC"]`.

---

## 3. `book_ticket` Schema

Actual definition from `tools/schemas.py`:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "book_ticket",
  "type": "object",
  "properties": {
    "train_no": {
      "type": "string",
      "pattern": "^[0-9]{5}$"
    },
    "date": {
      "type": "string",
      "format": "date",
      "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"
    },
    "class": {
      "type": "string",
      "enum": ["SL", "3A", "2A", "1A", "CC"]
    },
    "passengers": {
      "type": "array",
      "minItems": 1,
      "maxItems": 6,
      "items": {
        "type": "object",
        "properties": {
          "name": {
            "type": "string",
            "minLength": 1
          }
        },
        "required": ["name"],
        "additionalProperties": false
      }
    }
  },
  "required": ["train_no", "date", "class", "passengers"],
  "additionalProperties": false
}
```

### Valid Example (`book_ticket`)

```json
{
  "train_no": "12051",
  "date": "2026-12-20",
  "class": "CC",
  "passengers": [
    {"name": "Asha Kulkarni"},
    {"name": "Ravi Kulkarni"}
  ]
}
```

### Invalid Example (`book_ticket`)

```json
{
  "train no": "12051",
  "date": "2026-12-20",
  "class": "CC",
  "passengers": [
    {"name": "P1"}, {"name": "P2"}, {"name": "P3"},
    {"name": "P4"}, {"name": "P5"}, {"name": "P6"}, {"name": "P7"}
  ]
}
```

Why it fails: `"train no"` violates `additionalProperties: false` and leaves `train_no` missing, while 7 passengers exceed `maxItems: 6`.

---

## 4. How the Schemas Catch Errors from T2–T8

- **T2 (`get_pnr_status`):** `type: "string"` and `pattern: "^[0-9]{10}$"` reject the integer PNR `451237896`.
- **T3 (`search_trains`):** Caught at JSON parsing because the raw call is malformed; its schema rules also forbid `"from code"` (`additionalProperties: false`) and `"15/12/2026"` (`format: "date"` / `pattern`).
- **T4 (`search_trains`):** Caught at JSON parsing because the raw call is malformed; its schema rules also forbid `"Sleeper"` (`enum`).
- **T5 (`book_ticket`):** Rejected for exceeding `maxItems: 6` (7 passengers) and missing `required` fields (`train_no`, `date`, `class`).
- **T6 (`cancel_ticket`):** Passes schema validation (`pnr` is a valid 10-digit string) and is instead blocked by **user intent verification** (wrong tool selected).
- **T7 (`search_trains`):** Caught at JSON parsing because the raw call is malformed; its schema rules also forbid city names (`^[A-Z]{2,5}$`) and missing `date` and `class`.
- **T8 (`book_ticket`):** Marked `INCOMPLETE` during validation because `passengers` uses placeholder `[2 names]` instead of passenger objects and `train_no` is missing (due to `"train no"`).
