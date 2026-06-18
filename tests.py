"""
Tests for the AI Gateway Onboarding Agent
"""

import pytest
from agent import (
    GatewayOnboardingAgent,
    GatewayStep,
    validate_merchant_id,
    validate_api_key,
    validate_webhook_url,
)


# ─────────────────────────────────────────────
# Validation unit tests
# ─────────────────────────────────────────────

class TestValidateMerchantId:
    def test_valid_id(self):
        valid, _ = validate_merchant_id("MERCH_12345678")
        assert valid is True

    def test_too_short(self):
        valid, msg = validate_merchant_id("ABC123")
        assert valid is False
        assert "8–20" in msg

    def test_empty(self):
        valid, msg = validate_merchant_id("")
        assert valid is False
        assert "empty" in msg

    def test_special_chars(self):
        valid, msg = validate_merchant_id("MERCH@12345!")
        assert valid is False


class TestValidateApiKey:
    def test_valid_key(self):
        valid, _ = validate_api_key("sk_live_abcdef1234567890abcdef1234567890")
        assert valid is True

    def test_missing_prefix(self):
        valid, msg = validate_api_key("pk_live_abcdef1234567890abcdef1234567890")
        assert valid is False
        assert "sk_" in msg

    def test_too_short(self):
        valid, msg = validate_api_key("sk_short")
        assert valid is False
        assert "too short" in msg


class TestValidateWebhookUrl:
    def test_valid_url(self):
        valid, _ = validate_webhook_url("https://mysite.com/webhooks/payments")
        assert valid is True

    def test_http_rejected(self):
        valid, msg = validate_webhook_url("http://mysite.com/webhooks")
        assert valid is False
        assert "HTTPS" in msg

    def test_invalid_format(self):
        valid, _ = validate_webhook_url("https://")
        assert valid is False


# ─────────────────────────────────────────────
# Agent integration tests
# ─────────────────────────────────────────────

class TestGatewayAgent:
    def test_happy_path(self):
        agent = GatewayOnboardingAgent()
        assert agent.state.step == GatewayStep.COLLECT_MERCHANT_ID

        r1 = agent.process_input("MERCH_87654321")
        assert agent.state.step == GatewayStep.COLLECT_API_KEY

        r2 = agent.process_input("sk_live_abcdef1234567890abcdef1234567890")
        assert agent.state.step == GatewayStep.COLLECT_WEBHOOK_URL

        r3 = agent.process_input("https://mycompany.com/webhooks/payments")
        assert agent.state.step == GatewayStep.COMPLETE
        assert "active" in r3.lower() or "✅" in r3

    def test_invalid_merchant_id_retries(self):
        agent = GatewayOnboardingAgent()
        r = agent.process_input("bad!")
        assert agent.state.step == GatewayStep.COLLECT_MERCHANT_ID
        assert "doesn't look right" in r or "trouble" in r

    def test_api_key_error_rolls_back(self):
        agent = GatewayOnboardingAgent()
        agent.process_input("MERCH_87654321")
        # The mock API treats any key ending in "_test_invalid" as auth failure
        agent.process_input("sk_live_abcdef1234567890abcdef_test_invalid")
        agent.process_input("https://mycompany.com/webhooks/payments")
        # Should roll back to api_key step due to auth failure
        assert agent.state.step == GatewayStep.COLLECT_API_KEY

    def test_conversation_history_recorded(self):
        agent = GatewayOnboardingAgent()
        agent.process_input("MERCH_87654321")
        assert len(agent.conversation_history) == 2  # user + assistant
