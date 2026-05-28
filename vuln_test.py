"""
Test file for CodeGuardian Scanner
This file intentionally contains fake secrets for testing purposes.
"""

import os
import json

# Intentional security issues for testing

# Fake API Key exposure
AWS_API_KEY = "FAKE_AWS_API_KEY_FOR_TESTING"
STRIPE_KEY = "FAKE_STRIPE_TEST_KEY"

# Database credentials
DB_PASSWORD = "demo_password_123"
DB_USERNAME = "demo_admin"

# Fake JWT Token
JWT_TOKEN = "fake.jwt.token.for.testing"

# Email in code
developer_email = "dev@example.com"
support_email = "support@example.com"

# Fake Private Key
PRIVATE_KEY = "FAKE_RSA_PRIVATE_KEY"

# Fake Slack webhook
SLACK_WEBHOOK = "https://fake-slack-webhook-url.com/testing"

# Function with exposed phone number in config
def get_support_contact():
    phone = "555-123-4567"
    return phone


class Config:
    SECRET_KEY = "fake_secret_key_for_testing"
    DEBUG = True