"""
AI Gateway Onboarding Agent
----------------------------
A conversational AI agent that guides users through payment gateway setup.
Uses LLM orchestration with structured tool use, real-time input validation,
and direct API invocation — no human support required.

Author: Yehouda Abecassis
"""

import json
import re
from typing import Optional
from dataclasses import dataclass, field
from enum import Enum


class GatewayStep(Enum):
    COLLECT_MERCHANT_ID = "collect_merchant_id"
    COLLECT_API_KEY = "collect_api_key"
    COLLECT_WEBHOOK_URL = "collect_webhook_url"
    VALIDATE_CONNECTION = "validate_connection"
    COMPLETE = "complete"


@dataclass
class GatewayConfig:
    merchant_id: Optional[str] = None
    api_key: Optional[str] = None
    webhook_url: Optional[str] = None
    validated: bool = False


@dataclass
class AgentState:
    step: GatewayStep = GatewayStep.COLLECT_MERCHANT_ID
    config: GatewayConfig = field(default_factory=GatewayConfig)
    errors: list = field(default_factory=list)
    attempts: int = 0
    max_attempts: int = 3


# ─────────────────────────────────────────────
# Validation helpers
# ─────────────────────────────────────────────

def validate_merchant_id(value: str) -> tuple[bool, str]:
    """Merchant IDs must be alphanumeric, 8–20 characters."""
    value = value.strip()
    if not value:
        return False, "Merchant ID cannot be empty."
    if not re.match(r'^[A-Za-z0-9_-]{8,20}$', value):
        return False, "Merchant ID must be 8–20 alphanumeric characters (hyphens and underscores allowed)."
    return True, ""


def validate_api_key(value: str) -> tuple[bool, str]:
    """API keys must start with 'sk_' and be at least 32 characters."""
    value = value.strip()
    if not value.startswith("sk_"):
        return False, "API key must start with 'sk_'. Check your payment processor dashboard for the correct key."
    if len(value) < 32:
        return False, "API key appears too short. Please verify you copied the full key."
    return True, ""


def validate_webhook_url(value: str) -> tuple[bool, str]:
    """Webhook URL must be a valid HTTPS URL."""
    value = value.strip()
    if not value.startswith("https://"):
        return False, "Webhook URL must use HTTPS for security. Please provide a URL starting with 'https://'."
    if not re.match(r'https://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(/.*)?$', value):
        return False, "That doesn't look like a valid URL. Example: https://yourdomain.com/webhooks/payments"
    return True, ""


# ─────────────────────────────────────────────
# Gateway API client (mock for demo)
# ─────────────────────────────────────────────

def create_gateway_connection(config: GatewayConfig) -> dict:
    """
    Invokes the payment processor API to create and validate the gateway connection.
    Returns success status, connection ID, or structured error details.

    In production: replace with your actual payment processor SDK call.
    """
    # Simulate API call with validation logic
    if config.merchant_id and config.api_key and config.webhook_url:
        # Simulate occasional API errors for realistic demo
        if config.api_key.endswith("_test_invalid"):
            return {
                "success": False,
                "error_code": "AUTH_FAILED",
                "error_message": "API key authentication failed. Please verify the key is active and has gateway permissions.",
                "field": "api_key"
            }
        return {
            "success": True,
            "connection_id": f"conn_{config.merchant_id[:6]}_live",
            "status": "active",
            "webhook_registered": True,
        }
    return {
        "success": False,
        "error_code": "MISSING_FIELDS",
        "error_message": "Required fields are missing.",
    }


# ─────────────────────────────────────────────
# Prompt templates
# ─────────────────────────────────────────────

SYSTEM_PROMPT = """You are a helpful payment gateway setup assistant. Your job is to guide users 
through activating their payment gateway connection step by step.

Be conversational, clear, and encouraging. When a user provides a value:
1. Validate it immediately
2. If invalid, explain exactly what's wrong and how to fix it
3. If valid, confirm and move to the next step

Never ask for multiple pieces of information at once. One step at a time.
If the user seems confused, offer to explain where to find the required information.
Always maintain a professional but friendly tone."""

STEP_PROMPTS = {
    GatewayStep.COLLECT_MERCHANT_ID: (
        "Welcome! I'll help you activate your payment gateway in just a few steps. "
        "Let's start with your Merchant ID. You can find this in your payment processor "
        "dashboard under Account Settings → Merchant Information. "
        "What's your Merchant ID?"
    ),
    GatewayStep.COLLECT_API_KEY: (
        "Your Merchant ID is confirmed. Now I need your API key. "
        "This is found in your dashboard under Developers → API Keys. "
        "Make sure to copy the live key (starts with 'sk_live_') not the test key. "
        "What's your API key?"
    ),
    GatewayStep.COLLECT_WEBHOOK_URL: (
        "Almost there! Last item — your webhook URL. "
        "This is the endpoint on your server where we'll send payment event notifications. "
        "It must use HTTPS. What's your webhook URL?"
    ),
    GatewayStep.VALIDATE_CONNECTION: (
        "I have everything I need. Let me connect to the payment processor now and activate your gateway..."
    ),
    GatewayStep.COMPLETE: (
        "Your payment gateway is now active and ready to process transactions."
    ),
}


# ─────────────────────────────────────────────
# Core agent
# ─────────────────────────────────────────────

class GatewayOnboardingAgent:
    """
    Conversational AI agent for payment gateway activation.
    Collects credentials through structured dialogue, validates in real time,
    and invokes the payment processor API directly to create the connection.
    """

    def __init__(self):
        self.state = AgentState()
        self.conversation_history = []

    def process_input(self, user_input: str) -> str:
        """Process user input and return the agent's next response."""
        self.conversation_history.append({"role": "user", "content": user_input})

        response = self._handle_step(user_input.strip())

        self.conversation_history.append({"role": "assistant", "content": response})
        return response

    def _handle_step(self, user_input: str) -> str:
        step = self.state.step

        if step == GatewayStep.COLLECT_MERCHANT_ID:
            return self._collect_field(
                user_input, "merchant_id", validate_merchant_id,
                GatewayStep.COLLECT_API_KEY
            )

        elif step == GatewayStep.COLLECT_API_KEY:
            return self._collect_field(
                user_input, "api_key", validate_api_key,
                GatewayStep.COLLECT_WEBHOOK_URL
            )

        elif step == GatewayStep.COLLECT_WEBHOOK_URL:
            return self._collect_field(
                user_input, "webhook_url", validate_webhook_url,
                GatewayStep.VALIDATE_CONNECTION
            )

        elif step == GatewayStep.VALIDATE_CONNECTION:
            return self._activate_gateway()

        elif step == GatewayStep.COMPLETE:
            return "Your gateway is already active. Is there anything else I can help you with?"

        return "Something unexpected happened. Let me restart the setup process."

    def _collect_field(self, value: str, field_name: str, validator, next_step: GatewayStep) -> str:
        valid, error_msg = validator(value)

        if not valid:
            self.state.attempts += 1
            if self.state.attempts >= self.state.max_attempts:
                return (
                    f"I'm having trouble with your {field_name.replace('_', ' ')}. "
                    f"Here's what I need: {error_msg} "
                    f"If you need help finding this, I can walk you through your dashboard."
                )
            return f"That doesn't look right — {error_msg} Please try again."

        # Valid — store and advance
        setattr(self.state.config, field_name, value)
        self.state.attempts = 0
        self.state.step = next_step

        if next_step == GatewayStep.VALIDATE_CONNECTION:
            return self._activate_gateway()

        return STEP_PROMPTS[next_step]

    def _activate_gateway(self) -> str:
        """Invoke the payment processor API and handle the result."""
        result = create_gateway_connection(self.state.config)

        if result["success"]:
            self.state.step = GatewayStep.COMPLETE
            self.state.config.validated = True
            return (
                f"✅ Your gateway is now active! "
                f"Connection ID: {result['connection_id']}. "
                f"Webhook registered: {result['webhook_registered']}. "
                f"You're ready to process payments."
            )
        else:
            error_code = result.get("error_code", "UNKNOWN")
            error_msg = result.get("error_message", "An unexpected error occurred.")
            affected_field = result.get("field")

            if affected_field:
                # Roll back to re-collect the problematic field
                step_map = {
                    "merchant_id": GatewayStep.COLLECT_MERCHANT_ID,
                    "api_key": GatewayStep.COLLECT_API_KEY,
                    "webhook_url": GatewayStep.COLLECT_WEBHOOK_URL,
                }
                self.state.step = step_map.get(affected_field, GatewayStep.COLLECT_MERCHANT_ID)
                return (
                    f"The payment processor returned an error with your {affected_field.replace('_', ' ')}: "
                    f"{error_msg} Please provide a corrected value."
                )

            return (
                f"The connection failed (Error: {error_code}). {error_msg} "
                f"Please contact your payment processor support if this persists."
            )

    def get_opening_message(self) -> str:
        return STEP_PROMPTS[GatewayStep.COLLECT_MERCHANT_ID]


# ─────────────────────────────────────────────
# CLI runner for demo
# ─────────────────────────────────────────────

def run_demo():
    print("\n" + "="*60)
    print("  AI Gateway Onboarding Agent — Demo")
    print("="*60 + "\n")

    agent = GatewayOnboardingAgent()
    print(f"Agent: {agent.get_opening_message()}\n")

    while agent.state.step != GatewayStep.COMPLETE:
        try:
            user_input = input("You: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["quit", "exit"]:
                print("\nSetup cancelled.")
                break
            response = agent.process_input(user_input)
            print(f"\nAgent: {response}\n")
        except KeyboardInterrupt:
            print("\n\nSetup cancelled.")
            break


if __name__ == "__main__":
    run_demo()
