# Token Cost Analysis

This analysis compares the daily LLM retry token cost before and after introducing strict JSON Schema validation and intent checking in YatraSetu.

## 1. Given Figures

- **Daily tool calls:** 2,000
- **Original failure rate:** 14%
- **Target failure rate:** 2%
- **Tokens per failed-call retry:** 1,800 input tokens and 120 output tokens
- **Input token cost:** ₹40 per million tokens
- **Output token cost:** ₹120 per million tokens

> **Assumption Note:** The **2% failure rate** is the target scenario supplied for this comparison. This simulation does not measure or demonstrate an actual reduction from 14% to 2%.

---

## 2. Step-by-Step Calculations

### Cost per retry

$$\text{Input cost} = \frac{1{,}800 \times 40}{1{,}000{,}000} = ₹0.072$$

$$\text{Output cost} = \frac{120 \times 120}{1{,}000{,}000} = ₹0.0144$$

$$\text{Cost per retry} = ₹0.072 + ₹0.0144 = ₹0.0864$$

### Failed calls per day

- **Failures before improvement:** $2{,}000 \times 14\% = 280$
- **Failures after improvement:** $2{,}000 \times 2\% = 40$

### Daily retry cost

- **Daily cost before:** $280 \times ₹0.0864 = ₹24.192$
- **Daily cost after:** $40 \times ₹0.0864 = ₹3.456$

### Daily savings

$$\text{Daily savings} = ₹24.192 - ₹3.456 = ₹20.736$$

---

## 3. Why Safety Matters More Than Token Savings

While reducing retry failures from 14% to 2% saves **₹20.736 per day** in LLM token costs, the **primary value of YatraSetu's validation and confirmation gates is preventing accidental bookings and cancellations**:

- An unvalidated or unconfirmed `book_ticket` call (such as **T8**) charges the user's wallet immediately.
- A wrong-tool `cancel_ticket` call (such as **T6**) irreversibly cancels a user's ticket and deducts cancellation charges.

Preventing even a single accidental financial transaction or irreversible cancellation far outweighs the relatively small daily token-cost savings.
