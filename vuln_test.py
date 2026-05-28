"""
Test file for CodeGuardian Scanner
This file intentionally contains fake secrets for testing purposes.
"""

import os
import json

# Intentional security issues for testing

# API Key exposure
AWS_API_KEY = "AIzaSyDxxxxxxxxxxxxxxxxxxxx"
STRIPE_KEY = "sk_live_4eC39HqLyjWDarFT12345678"

# Database credentials
DB_PASSWORD = "postgres_pass_secureDB123"
DB_USERNAME = "admin_user"

# JWT Token hardcoded
JWT_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP3THiWkU"

# Email in code
developer_email = "dev@company.com"
support_email = "support@company.com"

# Private API Secret
PRIVATE_KEY = "-----BEGIN RSA PRIVATE KEY-----MIIEpAIBAAKCAQEA2Z3qX2BTLS..."

# Slack webhook (intentional test)
SLACK_WEBHOOK = "https://hooks.slack.com/services/T00000000/B00000000/XXXXXXXXXXXXXXXXXXXX"

# Function with exposed phone number in config
def get_support_contact():
    phone = "555-123-4567"
    return phone


class Config:
    SECRET_KEY = "my_super_secret_key_12345678901234567"
    DEBUG = True
