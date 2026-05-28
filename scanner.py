"""
Module 1: Local Scanner - Repository Reader (Agent 1) + PII Detector (Agent 2)
This is the first pass that filters suspicious lines before hitting Groq.
"""

import re
import os
from typing import List, Dict, Any

# Define patterns for detecting sensitive information
PATTERNS = {
    "API Key/Secret": r"(?i)(api[_-]?key|secret|password|passwd|jwt|auth[_-]?token)['\"]?\s*[:=]\s*['\"]([A-Za-z0-9%@#\-+=_]{16,})['\"]",
    "JWT": r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b",
    "Email Leak": r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
    "Phone Number": r"\b\d{3}[-.\s]??\d{3}[-.\s]??\d{4}\b",
    "Private Key": r"-----BEGIN [A-Z ]+ PRIVATE KEY-----",
    "AWS Key Pattern": r"AKIA[0-9A-Z]{16}",
    "Slack Webhook": r"https://hooks\.slack\.com/services/[A-Z0-9]{6,}/[A-Z0-9]{6,}/[A-Za-z0-9]{10,}",
    "Stripe Secret Key": r"\bsk_(?:live|test)_[0-9a-zA-Z]{16,}\b",
    "Generic Credentials": r"(?i)(username|login|password|passwd|pwd|credentials)\s*[:=]\s*['\"]([^'\"]{8,})['\"]"
}

# File extensions to skip (binary, compiled, generated)
SKIP_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".mp4", ".mov", ".zip", 
    ".tar", ".gz", ".exe", ".dll", ".so", ".pyc", ".o", ".a", ".bin",
    ".pdf", ".xlsx", ".xls", ".doc", ".docx", ".ppt", ".pptx"
}

# Directories to skip (large, not useful for scanning)
SKIP_DIRS = {
    "node_modules", ".git", "__pycache__", "dist", "build", ".venv", 
    "venv", "env", "vendor", ".vscode", ".idea", "target", "out", ".gradle"
}


def should_skip_file(filepath: str) -> bool:
    """Check if a file should be skipped during scanning."""
    # Check extension
    if any(filepath.endswith(ext) for ext in SKIP_EXTENSIONS):
        return True
    
    # Check directory name
    for skip_dir in SKIP_DIRS:
        if f"\\{skip_dir}\\" in filepath or f"/{skip_dir}/" in filepath:
            return True
    
    return False


def scan_file_content(file_name: str, content: str) -> List[Dict[str, Any]]:
    """
    Agent 1 & 2 Combined:
    - Reads raw file content (Agent 1: Repository Reader)
    - Scans for PII patterns (Agent 2: PII Detector)
    Returns list of suspicious lines for Agent 3 analysis.
    """
    findings = []
    lines = content.split('\n')
    
    for line_num, line in enumerate(lines, 1):
        # Skip empty lines or comments-only lines
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("//"):
            continue
        
        # Check each pattern
        for scan_type, regex in PATTERNS.items():
            try:
                if re.search(regex, line):
                    # Truncate line to 150 chars for readability
                    snippet = line.strip()[:150]
                    findings.append({
                        "file": file_name,
                        "line": line_num,
                        "type": scan_type,
                        "snippet": snippet,
                        "full_line": line  # Keep full line for later analysis
                    })
                    break  # Only record first match per line to avoid duplicates
            except re.error:
                # Skip malformed regex patterns
                continue
    
    return findings


def scan_directory(directory_path: str) -> List[Dict[str, Any]]:
    """
    Walk through a directory and scan all eligible files.
    """
    all_findings = []
    
    for root, dirs, files in os.walk(directory_path):
        # Remove skip directories in-place to prevent descending into them
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        
        for file in files:
            filepath = os.path.join(root, file)
            relative_path = os.path.relpath(filepath, directory_path)
            
            if should_skip_file(filepath):
                continue
            
            try:
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    file_findings = scan_file_content(relative_path, content)
                    all_findings.extend(file_findings)
            except Exception as e:
                print(f"[WARN] Could not scan {filepath}: {str(e)}")
                continue
    
    return all_findings


if __name__ == "__main__":
    # Test the scanner
    test_content = """
    import os
    
    # This is a test file
    API_KEY = "AIzaSyDaxxxxxxxxx123456789abc"
    SECRET = "super_secret_password_123"
    
    email = "user@example.com"
    
    print("Hello World")
    """
    
    findings = scan_file_content("test.py", test_content)
    print(f"Found {len(findings)} suspicious items:")
    for finding in findings:
        print(f"  Line {finding['line']}: {finding['type']} - {finding['snippet']}")
