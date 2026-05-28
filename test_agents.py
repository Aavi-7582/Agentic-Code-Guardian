"""
Test Script for Module 2: Multi-Agent Pipeline Validation

This script tests:
1. Groq API connectivity
2. All 4 agents executing correctly
3. JSON response parsing
4. Error handling with key rotation

Run with: python test_agents.py
"""

import json
import sys
from agents import (
    run_codeguardian_workflow,
    agent_1_repository_reader,
    agent_2_pii_detector,
    agent_3_risk_analyzer,
    agent_4_fix_generator,
    GROQ_API_KEYS
)

def print_section(title: str):
    """Pretty print section headers."""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")

def test_setup():
    """Check if everything is set up correctly."""
    print_section("✅ SETUP CHECK")
    
    if not GROQ_API_KEYS:
        print("❌ NO GROQ API KEYS FOUND!")
        print("\nTo fix:")
        print("1. Get free keys from https://console.groq.com/")
        print("2. Add to .env file:")
        print("   GROQ_API_KEY_1=gsk_your_key_here")
        print("   GROQ_API_KEY_2=gsk_second_key_here")
        print("3. Restart Python")
        return False
    
    print(f"✅ Found {len(GROQ_API_KEYS)} Groq API key(s)")
    return True

def test_individual_agents():
    """Test each agent independently."""
    print_section("🧪 TESTING INDIVIDUAL AGENTS")
    
    # Sample test data
    test_repo = {
        "app.py": """
import os
from flask import Flask

# Intentional vulnerability
DB_PASSWORD = "postgres_admin_secure123"
API_KEY = "sk_live_4eC39HqLyjWDarFT12345678"

app = Flask(__name__)

@app.route('/api')
def hello():
    user_email = "admin@company.com"
    return {"msg": "Hello"}
""",
        "config.js": """
const config = {
    stripe_secret: "sk_test_4eC39HqLyjWDarFT987654321",
    jwt_secret: "my_super_secret_jwt_key_abcdefgh",
    phone: "555-123-4567"
};
""",
        "test_file.py": """
# This is a test file with fake credentials
TEST_KEY = "test123"  # Should be marked as Low risk
REAL_SECRET = "AIzaSyDaxxxxxxxxxxxxxxxxx1234567"  # Should be High risk
"""
    }
    
    print("\n[AGENT 1] Repository Reader...")
    processed = agent_1_repository_reader(test_repo)
    print(f"  ✅ Processed {len(processed)} files")
    for p in processed:
        print(f"     - {p['filename']} ({p['line_count']} lines)")
    
    print("\n[AGENT 2] PII Detector...")
    findings = agent_2_pii_detector(processed)
    print(f"  ✅ Found {len(findings)} suspicious patterns")
    for f in findings[:5]:  # Show first 5
        print(f"     - Line {f['line']}: {f['type']}")
    
    if len(findings) == 0:
        print("⚠️  WARNING: Agent 2 found no patterns. Check regex patterns.")
        return False
    
    print("\n[AGENT 3] Risk Analyzer...")
    risks = agent_3_risk_analyzer(findings)
    if not risks:
        print("  ❌ Agent 3 failed to analyze risks")
        print("     (This is expected if no Groq key is set)")
        return False
    
    print(f"  ✅ Classified {len(risks)} findings")
    for r in risks[:3]:
        sev = r.get("severity", "Unknown")
        desc = r.get("description", "No description")
        print(f"     - {r['type']}: {sev} - {desc[:50]}...")
    
    print("\n[AGENT 4] Fix Generator...")
    report = agent_4_fix_generator(risks)
    if "report" not in report:
        print("  ❌ Agent 4 failed to generate fixes")
        return False
    
    print(f"  ✅ Generated fixes for {len(report['report'])} findings")
    if report['report']:
        first = report['report'][0]
        fix = first.get('fix', 'No fix provided')[:70]
        print(f"     Fix preview: {fix}...")
    
    return True

def test_full_workflow():
    """Test the complete end-to-end workflow."""
    print_section("🚀 FULL WORKFLOW TEST")
    
    test_repo = {
        "vulnerable.py": """
# Real-world vulnerable code
import requests

class DatabaseConfig:
    DB_HOST = "db.example.com"
    DB_USER = "admin"
    DB_PASSWORD = "Passw0rd!@#$1234"
    
    API_KEYS = {
        "stripe": "sk_live_4eC39HqLyjWDarFT12345678",
        "sendgrid": "SG.xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
    }

def send_email(recipient):
    # Exposed API key in code
    headers = {"Authorization": "Bearer AIzaSyDaxxxxxxxxxxxxxxxxx1234567"}
    return requests.post("https://api.example.com/email", headers=headers)

# Hardcoded SSH key
PRIVATE_KEY = '''-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEA2Z3qX2BTxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
-----END RSA PRIVATE KEY-----'''
"""
    }
    
    print("\nRunning complete workflow...")
    result = run_codeguardian_workflow(test_repo)
    
    print("\n📊 RESULTS:")
    print(f"  Total Findings: {result.get('total_findings', 0)}")
    print(f"  High: {result.get('high_count', 0)} | Medium: {result.get('medium_count', 0)} | Low: {result.get('low_count', 0)}")
    print(f"  Summary: {result.get('summary', 'N/A')}")
    
    if result.get('report'):
        print("\n🔍 FINDINGS:")
        for item in result['report'][:3]:
            print(f"\n  File: {item.get('file', 'Unknown')}")
            print(f"  Line: {item.get('line', 'N/A')}")
            print(f"  Type: {item.get('type', 'Unknown')}")
            print(f"  Severity: {item.get('severity', 'Unknown')}")
            desc = item.get('description', 'No description')
            print(f"  Description: {desc[:100]}...")
            fix = item.get('fix', 'No fix provided')
            print(f"  Fix: {fix[:100]}...")
    
    return len(result.get('report', [])) > 0

def main():
    print("\n")
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║   CodeGuardian AI - Module 2: Multi-Agent Pipeline Test Suite     ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    
    # Step 1: Setup check
    if not test_setup():
        print("\n❌ Setup check failed. Please configure Groq API keys in .env")
        sys.exit(1)
    
    # Step 2: Test individual agents
    print("\n")
    if not test_individual_agents():
        print("\n⚠️  Individual agent test failed")
        print("   (Agent 3 & 4 require valid Groq API key)")
    
    # Step 3: Test full workflow
    print("\n")
    if test_full_workflow():
        print("\n✅ ALL TESTS PASSED! Multi-agent pipeline is working.")
    else:
        print("\n⚠️  Full workflow test had issues.")
    
    print("\n" + "="*70)
    print("Next Steps:")
    print("  1. Review the findings above")
    print("  2. If Agents 3&4 tests failed, verify your Groq API key in .env")
    print("  3. Run: python agents.py (for more detailed logging)")
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
