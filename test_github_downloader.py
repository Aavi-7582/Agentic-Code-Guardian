"""
Test Script for Module 3: GitHub Repo Downloader

This script tests:
1. URL parsing (various GitHub URL formats)
2. Downloading public repositories
3. File extraction and filtering
4. Integration with the multi-agent pipeline

Run with: python -m pytest test_github_downloader.py -v
Or simply: python test_github_downloader.py
"""

import logging
from github_downloader import (
    parse_github_url,
    should_skip_path,
    is_text_file,
    scan_github_repository
)

# Setup logging
logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def test_url_parsing():
    """Test GitHub URL parsing."""
    print("\n" + "="*70)
    print("TEST 1: GitHub URL Parsing")
    print("="*70)
    
    test_cases = [
        ("https://github.com/user/repo", ("user", "repo", None)),
        ("https://github.com/user/repo.git", ("user", "repo", None)),
        ("https://github.com/user/repo/", ("user", "repo", None)),
        ("https://github.com/user/repo/tree/main", ("user", "repo", "main")),
        ("https://github.com/user/repo/tree/develop", ("user", "repo", "develop")),
        ("git@github.com:user/repo.git", ("user", "repo", None)),
        ("invalid-url", None),
        ("", None),
    ]
    
    passed = 0
    failed = 0
    
    for url, expected in test_cases:
        result = parse_github_url(url)
        if result == expected:
            print(f"✅ PASS: {url[:40]:40} -> {result}")
            passed += 1
        else:
            print(f"❌ FAIL: {url[:40]:40}")
            print(f"   Expected: {expected}")
            print(f"   Got: {result}")
            failed += 1
    
    print(f"\nResults: {passed} passed, {failed} failed")
    return failed == 0


def test_path_filtering():
    """Test file path filtering logic."""
    print("\n" + "="*70)
    print("TEST 2: Path Filtering (Skip Logic)")
    print("="*70)
    
    test_cases = [
        ("README.md", False),                                    # Should include
        ("src/app.py", False),                                   # Should include
        ("src/main.js", False),                                  # Should include
        ("node_modules/package/index.js", True),                 # Should skip
        ("dist/bundle.js", True),                                # Should skip
        (".git/objects/abc123", True),                           # Should skip
        ("__pycache__/module.pyc", True),                        # Should skip
        ("image.png", True),                                     # Should skip
        ("video.mp4", True),                                     # Should skip
        ("archive.zip", True),                                   # Should skip
        ("venv/lib/python3.9/site.py", True),                    # Should skip
        (".vscode/settings.json", True),                         # Should skip
        ("build/output.o", True),                                # Should skip
        ("test.py", False),                                      # Should include
        ("config.json", False),                                  # Should include
    ]
    
    passed = 0
    failed = 0
    
    for path, should_skip in test_cases:
        result = should_skip_path(path)
        if result == should_skip:
            status = "SKIP" if should_skip else "INCLUDE"
            print(f"✅ PASS: {path:45} -> {status}")
            passed += 1
        else:
            expected_status = "SKIP" if should_skip else "INCLUDE"
            actual_status = "SKIP" if result else "INCLUDE"
            print(f"❌ FAIL: {path:45}")
            print(f"   Expected: {expected_status}, Got: {actual_status}")
            failed += 1
    
    print(f"\nResults: {passed} passed, {failed} failed")
    return failed == 0


def test_text_file_detection():
    """Test text vs binary file detection."""
    print("\n" + "="*70)
    print("TEST 3: Text File Detection")
    print("="*70)
    
    test_cases = [
        ("app.py", True),
        ("index.js", True),
        ("config.json", True),
        ("README.md", True),
        ("Dockerfile", True),
        ("image.png", False),
        ("video.mp4", False),
        ("archive.zip", False),
        ("binary.so", False),
        ("compiled.o", False),
    ]
    
    passed = 0
    failed = 0
    
    for filename, expected_is_text in test_cases:
        result = is_text_file(filename)
        if result == expected_is_text:
            file_type = "TEXT" if expected_is_text else "BINARY"
            print(f"✅ PASS: {filename:30} -> {file_type}")
            passed += 1
        else:
            expected_type = "TEXT" if expected_is_text else "BINARY"
            actual_type = "TEXT" if result else "BINARY"
            print(f"❌ FAIL: {filename:30}")
            print(f"   Expected: {expected_type}, Got: {actual_type}")
            failed += 1
    
    print(f"\nResults: {passed} passed, {failed} failed")
    return failed == 0


def test_full_download():
    """Test downloading and extracting a real GitHub repository."""
    print("\n" + "="*70)
    print("TEST 4: Full Download & Extract")
    print("="*70)
    print("\nDownloading small public repo (octocat/Hello-World)...")
    print("This may take 10-30 seconds...\n")
    
    try:
        result = scan_github_repository("https://github.com/octocat/Hello-World")
        
        if result and len(result) > 0:
            print(f"\n✅ PASS: Downloaded and extracted {len(result)} files")
            print("\nFiles found:")
            for filename in sorted(result.keys())[:10]:
                content_preview = result[filename][:50].replace("\n", " ")
                print(f"  - {filename:40} ({len(result[filename])} bytes)")
            return True
        else:
            print("❌ FAIL: No files extracted")
            return False
            
    except Exception as e:
        print(f"❌ FAIL: {str(e)}")
        return False


def main():
    print("\n")
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║   CodeGuardian AI - Module 3: GitHub Downloader Test Suite        ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    
    results = []
    
    # Run tests
    results.append(("URL Parsing", test_url_parsing()))
    results.append(("Path Filtering", test_path_filtering()))
    results.append(("Text Detection", test_text_file_detection()))
    results.append(("Full Download", test_full_download()))
    
    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\nOverall: {passed}/{total} test suites passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED!")
    else:
        print(f"\n⚠️  {total - passed} test suite(s) failed")
    
    print("="*70 + "\n")
    return passed == total


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
