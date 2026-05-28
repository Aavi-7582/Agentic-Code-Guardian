"""
MODULE 2: Multi-Agent Pipeline with Groq (Llama 3.3 70B)

This module contains 4 distinct agents that work sequentially:
1. Agent 1: Repository Reader - Prepares file data for scanning
2. Agent 2: PII Detector - Local regex-based scanning (uses scanner.py)
3. Agent 3: Risk Analyzer - LLM-based risk classification (Groq API)
4. Agent 4: Fix Generator - LLM-based code remediation (Groq API)

Key Features:
- Automatic key rotation across multiple Groq accounts (handles free tier limits)
- Fallback mechanisms if one key hits rate limit
- Structured JSON output for UI rendering
- Temperature tuning for consistent responses
"""

import os
import json
import random
import logging
from typing import List, Dict, Any, Optional
from groq import Groq
from dotenv import load_dotenv
from scanner import scan_file_content

# Setup logging
logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Pool of Groq API keys from environment (.env file)
# Format: GROQ_API_KEY_1, GROQ_API_KEY_2, GROQ_API_KEY_3, etc.
def load_groq_keys() -> List[str]:
    """Load all Groq API keys from environment."""
    keys = []
    counter = 1
    while True:
        key = os.getenv(f"GROQ_API_KEY_{counter}")
        if not key or key.startswith("your_"):
            break
        keys.append(key)
        counter += 1
    
    # Fallback to single key if numbered keys not found
    if not keys:
        single_key = os.getenv("GROQ_API_KEY")
        if single_key and not single_key.startswith("your_"):
            keys.append(single_key)
    
    return keys

GROQ_API_KEYS = load_groq_keys()
CURRENT_KEY_INDEX = 0

REQUIRED_GROQ_KEYS = 2


def require_groq_keys(min_keys: int = REQUIRED_GROQ_KEYS) -> None:
    """
    Enforce Groq configuration for LLM-backed agents.

    Agent 3 (Risk Analyzer) and Agent 4 (Fix Generator) require Groq.
    We enforce >=2 keys so key rotation can reduce rate-limit failures.
    """
    if len(GROQ_API_KEYS) < min_keys:
        raise RuntimeError(
            f"Groq is required for Agent 3/4. Configure at least {min_keys} key(s) via "
            f"GROQ_API_KEY_1..N in .env (currently loaded: {len(GROQ_API_KEYS)})."
        )


def get_groq_client(retry_on_fail: bool = True) -> Optional[Groq]:
    """
    Get a Groq client with automatic key rotation.
    If a key fails (rate limit), automatically switch to the next one.
    """
    global CURRENT_KEY_INDEX
    
    if not GROQ_API_KEYS:
        logger.error("❌ No Groq API keys found in .env file!")
        logger.info("Please set GROQ_API_KEY_1, GROQ_API_KEY_2, etc. in .env")
        return None
    
    try:
        selected_key = GROQ_API_KEYS[CURRENT_KEY_INDEX]
        logger.info(f"🔑 Using Groq API key #{CURRENT_KEY_INDEX + 1}/{len(GROQ_API_KEYS)}")
        return Groq(api_key=selected_key)
    except Exception as e:
        logger.error(f"❌ Failed to initialize Groq client: {str(e)}")
        if retry_on_fail and len(GROQ_API_KEYS) > 1:
            logger.info(f"🔄 Rotating to next API key...")
            CURRENT_KEY_INDEX = (CURRENT_KEY_INDEX + 1) % len(GROQ_API_KEYS)
            return get_groq_client(retry_on_fail=False)
        return None


def rotate_api_key():
    """Manually rotate to the next API key (used on rate limit errors)."""
    global CURRENT_KEY_INDEX
    CURRENT_KEY_INDEX = (CURRENT_KEY_INDEX + 1) % len(GROQ_API_KEYS)
    logger.info(f"🔄 Rotated to API key #{CURRENT_KEY_INDEX + 1}")

def _is_rate_limit_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "rate" in msg or "429" in msg or "too many requests" in msg

def _groq_chat_json(prompt: str, *, temperature: float, max_tokens: int) -> Optional[dict]:
    """
    Call Groq chat completion in JSON mode with simple retry + key rotation.
    Returns parsed JSON dict on success, otherwise None.
    """
    if not GROQ_API_KEYS:
        return None

    last_error: Optional[Exception] = None

    # Try each key at most once.
    for _ in range(max(1, len(GROQ_API_KEYS))):
        client = get_groq_client()
        if not client:
            return None
        try:
            completion = client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.3-70b-versatile",
                temperature=temperature,
                response_format={"type": "json_object"},
                max_tokens=max_tokens,
            )
            response_text = completion.choices[0].message.content
            return json.loads(response_text)
        except Exception as e:
            last_error = e
            if _is_rate_limit_error(e) and len(GROQ_API_KEYS) > 1:
                logger.info("Rate limited, rotating API key and retrying...")
                rotate_api_key()
                continue
            break

    if last_error:
        logger.error(f"Groq call failed: {last_error}")
    return None


# ============================================================================
# AGENT 1: Repository Reader
# ============================================================================
def agent_1_repository_reader(repo_files: Dict[str, str]) -> List[Dict[str, Any]]:
    """
    AGENT 1: Repository Reader
    
    Task: Read and structure raw code assets for downstream processing.
    Input: Dictionary of {filename: content}
    Output: List of structured file objects
    
    This agent doesn't do heavy processing—just organizes the data.
    """
    logger.info("📖 [AGENT 1] Repository Reader - Processing files...")
    
    processed_files = []
    for filename, content in repo_files.items():
        processed_files.append({
            "filename": filename,
            "raw_text": content,
            "char_count": len(content),
            "line_count": len(content.split('\n'))
        })
    
    logger.info(f"✅ [AGENT 1] Prepared {len(processed_files)} files for analysis")
    return processed_files


# ============================================================================
# AGENT 2: PII & Secret Detector
# ============================================================================
def agent_2_pii_detector(processed_files: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    AGENT 2: PII & Secret Detector
    
    Task: Use local regex patterns to identify suspicious lines.
    This is a "high-recall, low-precision" pass—catch everything suspicious.
    
    Input: List of processed file objects
    Output: List of findings with {file, line, type, snippet}
    
    Key Insight: We intentionally over-detect here to avoid missing real issues.
    Agent 3 (Risk Analyzer) will filter false positives.
    """
    logger.info("🔍 [AGENT 2] PII Detector - Scanning for exposed secrets...")
    
    isolated_findings = []
    
    for file_obj in processed_files:
        filename = file_obj["filename"]
        content = file_obj["raw_text"]
        
        # Use the scanner module's local detection
        findings = scan_file_content(filename, content)
        isolated_findings.extend(findings)
    
    logger.info(f"✅ [AGENT 2] Found {len(isolated_findings)} suspicious patterns")
    return isolated_findings


# ============================================================================
# AGENT 3: Risk Analyzer
# ============================================================================
def agent_3_risk_analyzer(isolated_findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    AGENT 3: Risk Analyzer
    
    Task: Examine context of suspicious findings, classify severity, 
    distinguish real threats from false positives.
    
    Input: List of suspicious findings from Agent 2
    Output: List of analyzed risks with severity ratings
    
    Uses: Groq + Llama 3.3 70B with temperature=0.0 for consistency
    """
    logger.info("⚠️  [AGENT 3] Risk Analyzer - Evaluating severity levels...")
    
    if not isolated_findings:
        logger.info("ℹ️  No suspicious patterns found. Returning clean report.")
        return []
    
    require_groq_keys()
    
    # Prepare findings summary for the LLM
    findings_json = json.dumps(isolated_findings[:50], indent=2)  # Limit to 50 to save tokens
    
    prompt = f"""You are Agent 3 - Risk Analyzer. Your job is to evaluate these suspicious code patterns and determine:
1. If each finding is a REAL vulnerability or a FALSE POSITIVE
2. Severity level: High, Medium, or Low
3. Brief explanation

FINDINGS TO ANALYZE:
{findings_json}

Return a JSON object with structure:
{{
  "report": [
    {{
      "file": "filename.py",
      "line": 12,
      "type": "API Key/Secret",
      "severity": "High",
      "is_false_positive": false,
      "description": "AWS API key hardcoded in production code",
      "confidence": 0.95
    }}
  ]
}}

Rules:
- "High" = credentials, API keys, private keys in non-test files
- "Medium" = emails, database passwords, auth tokens
- "Low" = metadata, test credentials, placeholder values
- Mark dummy test values like "test123" or "12345" as Low or false_positive
- Return ONLY valid JSON, no markdown blocks"""

    result = _groq_chat_json(prompt, temperature=0.1, max_tokens=2000)
    if not result:
        return []

    analyzed_risks = result.get("report", [])
    logger.info(f"✅ [AGENT 3] Analyzed and classified {len(analyzed_risks)} findings")
    return analyzed_risks


# ============================================================================
# AGENT 4: Fix Generator
# ============================================================================
def agent_4_fix_generator(analyzed_risks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    AGENT 4: Fix Generator
    
    Task: For each validated risk, generate secure code remediation.
    Show developers EXACTLY how to fix each vulnerability.
    
    Input: List of analyzed risks from Agent 3
    Output: Same list with added "fix" field containing remediation code
    
    Uses: Groq + Llama 3.3 70B with temperature=0.3 for creative but focused suggestions
    """
    logger.info("🔧 [AGENT 4] Fix Generator - Creating remediation patches...")
    
    if not analyzed_risks:
        logger.info("No risks to fix. Returning empty report.")
        return {"report": [], "summary": "No vulnerabilities found!"}
    
    require_groq_keys()
    
    # Prepare risks for the LLM
    risks_json = json.dumps(analyzed_risks, indent=2)
    
    prompt = f"""You are Agent 4 - Fix Generator. For each vulnerability below, provide:
1. A clear, actionable fix
2. Specific code examples
3. Best practices to prevent recurrence

VULNERABILITIES TO FIX:
{risks_json}

Return the same JSON structure with a new "fix" field added to each item:
{{
  "report": [
    {{
      ... (all previous fields) ...,
      "fix": "Specific code fix or mitigation steps"
    }}
  ]
}}

Fix recommendations should be:
- Practical and implementable in seconds
- Use environment variables or secrets managers (e.g., os.getenv, python-dotenv)
- Include code snippets where helpful
- Reference industry standards (e.g., OWASP, 12-Factor App)

Return ONLY valid JSON."""

    final_report = _groq_chat_json(prompt, temperature=0.2, max_tokens=3000)
    if not final_report:
        return {
            "report": analyzed_risks,
            "error": "Could not generate fixes (Groq call failed).",
        }
        
    report_items = final_report.get("report", [])
    logger.info(f"✅ [AGENT 4] Generated fixes for {len(report_items)} vulnerabilities")

    # Add summary
    high_count = sum(1 for r in report_items if r.get("severity") == "High")
    med_count = sum(1 for r in report_items if r.get("severity") == "Medium")
    low_count = sum(1 for r in report_items if r.get("severity") == "Low")

    summary = f"Found {high_count} High, {med_count} Medium, {low_count} Low severity issues."

    return {
        "report": report_items,
        "summary": summary,
        "total_findings": len(report_items),
        "high_count": high_count,
        "medium_count": med_count,
        "low_count": low_count,
    }


# ============================================================================
# ORCHESTRATOR: Sequential Agent Execution
# ============================================================================
def run_codeguardian_workflow(repo_files: Dict[str, str]) -> Dict[str, Any]:
    """
    ORCHESTRATOR: Runs all 4 agents sequentially.
    
    Flow:
    repo_files (dict)
        ↓ (Agent 1)
    processed_files (list)
        ↓ (Agent 2)
    isolated_findings (list)
        ↓ (Agent 3)
    analyzed_risks (list)
        ↓ (Agent 4)
    final_report (dict)
    """
    logger.info("\n" + "="*60)
    logger.info("🚀 CODEGUARDIAN WORKFLOW STARTED")
    logger.info("="*60)
    
    # Step 1: Agent 1 - Repository Reader
    processed_files = agent_1_repository_reader(repo_files)
    
    # Step 2: Agent 2 - PII Detector
    isolated_findings = agent_2_pii_detector(processed_files)
    
    if not isolated_findings:
        logger.info("\n✨ Clean scan! No suspicious patterns detected.")
        return {
            "report": [],
            "summary": "No sensitive data exposure found!",
            "total_findings": 0,
            "high_count": 0,
            "medium_count": 0,
            "low_count": 0
        }

    # Groq is required for Agent 3/4 in this project.
    require_groq_keys()
    
    # Step 3: Agent 3 - Risk Analyzer
    analyzed_risks = agent_3_risk_analyzer(isolated_findings)
    
    # Step 4: Agent 4 - Fix Generator
    final_report = agent_4_fix_generator(analyzed_risks)
    
    logger.info("="*60)
    logger.info("✅ CODEGUARDIAN WORKFLOW COMPLETE")
    logger.info("="*60 + "\n")
    
    return final_report


# ============================================================================
# Testing & Debugging
# ============================================================================
if __name__ == "__main__":
    logger.info("🧪 Testing Multi-Agent Pipeline")
    
    # Check if keys are loaded
    if not GROQ_API_KEYS:
        logger.error("❌ No Groq API keys found!")
        logger.info("Please add GROQ_API_KEY_1 to your .env file")
        logger.info("Get free keys from: https://console.groq.com/")
        exit(1)
    
    logger.info(f"✅ Loaded {len(GROQ_API_KEYS)} Groq API key(s)")
    
    # Test with sample code
    test_repo = {
        "test.py": """
import os
API_KEY = "AIzaSyDxxxxxxxxxxxxxxxxxx"
SECRET = "super_secret_password_123"
email = "dev@company.com"
print("Hello")
"""
    }
    
    result = run_codeguardian_workflow(test_repo)
    logger.info("\n📊 Final Report:")
    logger.info(json.dumps(result, indent=2))
