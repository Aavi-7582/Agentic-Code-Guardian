"""
Integration Test: GitHub Downloader + Multi-Agent Pipeline

This script tests the complete flow:
1. GitHub URL Input
2. Download & Extract (Module 3)
3. Pass to Multi-Agent Pipeline (Module 2)
4. Return risk report

Run with: python test_integration.py
"""

import json
import sys
import logging
from github_downloader import scan_github_repository
from agents import run_codeguardian_workflow

# Setup logging
logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def test_integration_with_repo(repo_url: str):
    """
    Complete end-to-end test:
    GitHub URL -> Download -> Extract -> Scan -> Report
    """
    print("\n" + "="*70)
    print("🔗 E2E INTEGRATION TEST: GitHub → Agents → Report")
    print("="*70)
    
    print(f"\n📍 Target Repository: {repo_url}\n")
    
    # Step 1: Download from GitHub
    print("STEP 1: Downloading from GitHub...")
    print("-" * 70)
    repo_files = scan_github_repository(repo_url)
    
    if not repo_files:
        logger.error("❌ Failed to download repository")
        return False
    
    print(f"✅ Downloaded {len(repo_files)} files")
    
    # Show file preview
    print("\nFiles to scan:")
    for i, filename in enumerate(sorted(repo_files.keys())[:10]):
        file_content = repo_files[filename]
        lines = len(file_content.split('\n'))
        print(f"  {i+1}. {filename:50} ({lines} lines)")
    
    if len(repo_files) > 10:
        print(f"  ... and {len(repo_files) - 10} more files")
    
    # Step 2: Run multi-agent pipeline
    print("\n\nSTEP 2: Running Multi-Agent Pipeline...")
    print("-" * 70)
    report = run_codeguardian_workflow(repo_files)
    
    # Step 3: Display results
    print("\n\nSTEP 3: Security Report")
    print("-" * 70)
    
    total = report.get("total_findings", 0)
    high = report.get("high_count", 0)
    medium = report.get("medium_count", 0)
    low = report.get("low_count", 0)
    
    print(f"\n📊 Summary:")
    print(f"   Total Findings: {total}")
    print(f"   🔴 High:   {high}")
    print(f"   🟡 Medium: {medium}")
    print(f"   🟢 Low:    {low}")
    
    if report.get("summary"):
        print(f"\n   {report['summary']}")
    
    # Show top findings
    findings = report.get("report", [])
    if findings:
        print(f"\n\n📋 Top Vulnerabilities:")
        for i, finding in enumerate(findings[:5], 1):
            print(f"\n   {i}. {finding.get('type', 'Unknown')}")
            print(f"      File: {finding.get('file', 'Unknown')}")
            print(f"      Line: {finding.get('line', 'N/A')}")
            print(f"      Severity: {finding.get('severity', 'Unknown')}")
            desc = finding.get('description', '')[:80]
            print(f"      Description: {desc}")
            
            fix = finding.get('fix', '')[:100]
            if fix:
                print(f"      Fix: {fix}...")
        
        if len(findings) > 5:
            print(f"\n   ... and {len(findings) - 5} more findings")
    
    print("\n" + "="*70)
    print("✅ E2E Test Complete!")
    print("="*70 + "\n")
    
    return True


def main():
    print("\n")
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║  CodeGuardian AI - E2E Integration Test                           ║")
    print("║  GitHub Downloader + Multi-Agent Pipeline                        ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    
    # Small test repositories (fast to download and scan)
    test_repos = [
        "https://github.com/octocat/Hello-World",  # ~3 files
        # You can add more test repos here
    ]
    
    print("\nAvailable test repositories:")
    for i, repo in enumerate(test_repos, 1):
        print(f"  {i}. {repo}")
    
    # For this test, use the first small repo
    print(f"\nUsing test repo: {test_repos[0]}")
    print("(This is a fast test repo - ~3 small files)")
    
    if test_integration_with_repo(test_repos[0]):
        print("\n🎉 Integration test successful!")
        return True
    else:
        print("\n❌ Integration test failed")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
