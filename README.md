# AI Gateway Onboarding Agent

A production-inspired conversational AI agent that guides users through payment gateway setup via structured dialogue — no human support required.

Built as a reference implementation of the pattern I deployed at a high-traffic FinTech platform processing $130M+ in annual transactions under PCI-DSS and SOC 2 compliance.

---

## What It Does

The agent replaces a multi-day manual onboarding process with a six-step conversational flow:

1. **Collects credentials** — Merchant ID, API key, and webhook URL via natural language prompts
2. **Validates inputs in real time** — Field-level validation with clear, specific error messages before any API call is made
3. **Invokes the payment processor API directly** — Creates and validates the gateway connection without human intervention
4. **Diagnoses failures** — If the API returns an error, the agent identifies the specific field, explains the issue, and rolls back to re-collect only that value

```
Agent: Welcome! Let's start with your Merchant ID. You can find this
       in your dashboard under Account Settings → Merchant Information.
       What's your Merchant ID?

You:   MERCH_87654321

Agent: Got it. Now I need your API key — found under Developers → API Keys.
       Make sure to copy the live key (starts with 'sk_live_').

You:   sk_live_abcdef1234567890abcdef1234567890

Agent: Almost there. Last item — your webhook URL (must use HTTPS).

You:   https://mycompany.com/webhooks/payments

Agent: ✅ Your gateway is now active! Connection ID: conn_MERCH_8_live.
       Webhook registered: True. You're ready to process payments.
```

---

## Architecture

```
User Input
    │
    ▼
Input Validation Layer
(field-specific validators with structured error messages)
    │
    ▼
Agent State Machine
(GatewayStep enum: COLLECT → COLLECT → COLLECT → VALIDATE → COMPLETE)
    │
    ▼
Payment Processor API Client
(creates connection, returns structured success/error response)
    │
    ▼
Error Diagnosis & Rollback
(maps API error fields back to collection steps)
```

### Key Design Decisions

**State machine over free-form chat** — Each step has a defined success condition before advancing. This prevents incomplete configurations from reaching the API call.

**Field-level error rollback** — When the API returns an error tied to a specific field, the agent rolls back only to that step rather than restarting the full flow. This preserves already-validated data.

**Structured output validation** — All inputs are validated before the agent stores them. Invalid inputs trigger specific, actionable error messages rather than generic failures.

**Attempt limiting** — After 3 failed attempts on a single field, the agent shifts to extended guidance mode rather than repeating the same error.

---

## Production Context

The pattern this implements was deployed at a platform serving thousands of nonprofit organizations globally. The production version:

- Used Claude (Anthropic) for the conversational layer and dynamic error message generation
- Integrated with multiple payment processors (Stripe, Authorize.net, PayPal) via a unified gateway abstraction
- Ran under PCI-DSS compliance with full audit logging of every agent action
- Included human-in-the-loop escalation paths for edge cases the agent couldn't resolve
- Reduced merchant activation time from 2–3 days to under 2 hours

---

## Getting Started

```bash
# Clone the repo
git clone https://github.com/yourusername/ai-gateway-agent.git
cd ai-gateway-agent

# Install dependencies
pip install -r requirements.txt

# Run the demo
python agent.py

# Run tests
pytest tests.py -v
```

### Test Credentials (Demo Mode)
```
Merchant ID:   MERCH_87654321        (valid format)
API Key:       sk_live_abcdef...     (any sk_ key ≥ 32 chars)
Webhook URL:   https://your-domain.com/webhooks
```

To simulate an API authentication failure, use an API key ending in `_test_invalid`.

---

## Extending This

**Add a real LLM layer** — Replace the static `STEP_PROMPTS` with calls to your preferred LLM (Claude, GPT-4, etc.) for dynamic, context-aware messaging.

**Connect a real payment processor** — Replace `create_gateway_connection()` with your actual processor SDK (Stripe, Braintree, etc.).

**Add audit logging** — Every agent action and state transition should be logged with timestamps for PCI-DSS compliance.

**Add human escalation** — Implement a `HUMAN_HANDOFF` step that triggers when the agent exceeds max attempts or encounters an unrecognized error code.

---

## Files

```
ai-gateway-agent/
├── agent.py          # Core agent: state machine, validators, API client
├── tests.py          # Unit and integration tests
├── requirements.txt  # Dependencies
└── README.md
```

---

## Author

**Yehouda Abecassis** — AI engineering leader with production experience deploying LLM orchestration, agentic AI, and RAG systems in regulated FinTech and healthcare environments.

- LinkedIn: [linkedin.com/in/yehouda-abecassis](https://linkedin.com/in/yehouda-abecassis)
- Email: yehoudaabecassis@gmail.com
