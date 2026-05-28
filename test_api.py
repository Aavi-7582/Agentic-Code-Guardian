"""
Test Suite for Module 4: FastAPI Endpoints

This script tests all API endpoints:
1. GET /health - Health check
2. GET /status - System status
3. GET / - Root endpoint
4. POST /scan-link - GitHub URL scanning
5. POST /scan-upload - File upload scanning

Prerequisites:
- Start the FastAPI server: python main.py
- Or: uvicorn main:app --reload
- Then run: python -c "import requests; requests.post('http://localhost:8000/health')"
"""

import json
import sys
import time
import logging
from pathlib import Path

# Try to import requests
try:
    import requests
except ImportError:
    print("❌ requests library not found. Install with: pip install requests")
    sys.exit(1)

# Setup logging
logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# API Configuration
API_BASE_URL = "http://localhost:8000"
REQUEST_TIMEOUT = 60  # seconds (scans can be slow)

# ============================================================================
# Utilities
# ============================================================================

def print_section(title: str):
    """Pretty print test section."""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")


def check_api_running():
    """Check if API server is running."""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            logger.info(f"✅ API is running at {API_BASE_URL}")
            return True
    except requests.ConnectionError:
        logger.error(f"❌ Cannot connect to API at {API_BASE_URL}")
        logger.error("   Start the API with: python main.py")
        logger.error("   Or: uvicorn main:app --reload")
        return False
    except Exception as e:
        logger.error(f"❌ Error connecting to API: {str(e)}")
        return False


# ============================================================================
# Test Cases
# ============================================================================

def test_health_endpoint():
    """Test GET /health endpoint."""
    print_section("TEST 1: Health Check Endpoint (GET /health)")
    
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=10)
        
        if response.status_code != 200:
            print(f"❌ FAIL: Expected 200, got {response.status_code}")
            return False
        
        data = response.json()
        
        # Validate response structure
        required_fields = ["status", "timestamp", "groq_keys_loaded", "message"]
        for field in required_fields:
            if field not in data:
                print(f"❌ FAIL: Missing field '{field}' in response")
                return False
        
        print(f"✅ PASS: Health check successful")
        print(f"   Status: {data['status']}")
        print(f"   Groq Keys Loaded: {data['groq_keys_loaded']}")
        print(f"   Message: {data['message']}")
        
        if data['groq_keys_loaded'] == 0:
            print(f"   ⚠️  WARNING: No Groq keys loaded. Set GROQ_API_KEY_1 in .env")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ FAIL: {str(e)}")
        return False


def test_status_endpoint():
    """Test GET /status endpoint."""
    print_section("TEST 2: Status Endpoint (GET /status)")
    
    try:
        response = requests.get(f"{API_BASE_URL}/status", timeout=10)
        
        if response.status_code != 200:
            print(f"❌ FAIL: Expected 200, got {response.status_code}")
            return False
        
        data = response.json()
        
        # Validate response
        required_fields = ["service", "version", "status"]
        for field in required_fields:
            if field not in data:
                print(f"❌ FAIL: Missing field '{field}'")
                return False
        
        print(f"✅ PASS: Status endpoint working")
        print(f"   Service: {data['service']}")
        print(f"   Version: {data['version']}")
        print(f"   Status: {data['status']}")
        print(f"   Groq Configured: {data['groq_configured']}")
        
        return True
        
    except Exception as e:
        print(f"❌ FAIL: {str(e)}")
        return False


def test_root_endpoint():
    """Test GET / endpoint."""
    print_section("TEST 3: Root Endpoint (GET /)")
    
    try:
        response = requests.get(f"{API_BASE_URL}/", timeout=10)
        
        if response.status_code != 200:
            print(f"❌ FAIL: Expected 200, got {response.status_code}")
            return False
        
        data = response.json()
        
        # Check required fields
        if "name" not in data or "endpoints" not in data:
            print(f"❌ FAIL: Missing required fields")
            return False
        
        print(f"✅ PASS: Root endpoint working")
        print(f"   Service: {data['name']}")
        print(f"   Available endpoints: {len(data['endpoints'])}")
        
        return True
        
    except Exception as e:
        print(f"❌ FAIL: {str(e)}")
        return False


def test_scan_upload_endpoint():
    """Test POST /scan-upload endpoint with file uploads."""
    print_section("TEST 4: File Upload Endpoint (POST /scan-upload)")
    
    try:
        # Create temporary test file with mock vulnerabilities
        test_content = """
# Temporary test file for API testing
import os

# Mock API key (test purposes)
AWS_API_KEY = "AKIA2EXAMPLE1234567890"
DB_PASSWORD = "super_secret_password_123"
email_list = ["test@example.com", "admin@company.com"]

def get_api_key():
    return "sk_live_test1234567890"
"""
        
        # Create temporary file
        temp_file = Path("temp_test_file.py")
        temp_file.write_text(test_content)
        
        try:
            # Prepare file upload
            with open(temp_file, "rb") as f:
                files = {"files": (temp_file.name, f, "text/plain")}
                
                print(f"📤 Uploading test file: {temp_file.name}")
                response = requests.post(
                    f"{API_BASE_URL}/scan-upload",
                    files=files,
                    timeout=REQUEST_TIMEOUT
                )
            
            if response.status_code != 200:
                print(f"❌ FAIL: Expected 200, got {response.status_code}")
                print(f"   Response: {response.text}")
                return False
            
            data = response.json()
            
            # Validate response structure
            required_fields = ["timestamp", "total_findings", "high_count", "report"]
            for field in required_fields:
                if field not in data:
                    print(f"❌ FAIL: Missing field '{field}'")
                    return False
            
            print(f"✅ PASS: File upload scan successful")
            print(f"   Total Findings: {data['total_findings']}")
            print(f"   High Risk: {data['high_count']}")
            print(f"   Medium Risk: {data['medium_count']}")
            print(f"   Low Risk: {data['low_count']}")
            
            if data['total_findings'] > 0:
                print(f"\n   Top Finding:")
                first = data['report'][0]
                print(f"     - Type: {first['type']}")
                print(f"     - Severity: {first['severity']}")
                print(f"     - Line: {first['line']}")
            
            return True
            
        finally:
            # Clean up temp file
            if temp_file.exists():
                temp_file.unlink()
        
    except Exception as e:
        print(f"❌ FAIL: {str(e)}")
        return False


def test_scan_link_endpoint():
    """Test POST /scan-link endpoint with GitHub URL."""
    print_section("TEST 5: GitHub URL Endpoint (POST /scan-link)")
    
    print("⏳ This test scans a real repository. It may take 20-60 seconds...")
    
    try:
        # Use a small public repository for testing
        test_repo = "https://github.com/octocat/Hello-World"
        
        payload = {"repo_url": test_repo}
        
        print(f"📍 Scanning repository: {test_repo}")
        start_time = time.time()
        
        response = requests.post(
            f"{API_BASE_URL}/scan-link",
            json=payload,
            timeout=REQUEST_TIMEOUT
        )
        
        elapsed = time.time() - start_time
        
        if response.status_code != 200:
            print(f"❌ FAIL: Expected 200, got {response.status_code}")
            print(f"   Response: {response.text[:200]}")
            return False
        
        data = response.json()
        
        # Validate response
        required_fields = ["timestamp", "total_findings", "report"]
        for field in required_fields:
            if field not in data:
                print(f"❌ FAIL: Missing field '{field}'")
                return False
        
        print(f"✅ PASS: GitHub URL scan successful (completed in {elapsed:.1f}s)")
        print(f"   Repository: {test_repo}")
        print(f"   Total Findings: {data['total_findings']}")
        print(f"   High Risk: {data['high_count']}")
        print(f"   Medium Risk: {data['medium_count']}")
        print(f"   Low Risk: {data['low_count']}")
        print(f"   Summary: {data['summary']}")
        
        if data['total_findings'] > 0:
            print(f"\n   Top Finding:")
            first = data['report'][0]
            print(f"     - File: {first['file']}")
            print(f"     - Type: {first['type']}")
            print(f"     - Severity: {first['severity']}")
        
        return True
        
    except requests.Timeout:
        print(f"❌ FAIL: Request timeout after {REQUEST_TIMEOUT}s")
        print("   The repository scan took too long. Try with a smaller repo.")
        return False
    except Exception as e:
        print(f"❌ FAIL: {str(e)}")
        return False


def test_invalid_github_url():
    """Test error handling with invalid GitHub URL."""
    print_section("TEST 6: Error Handling - Invalid URL")
    
    try:
        payload = {"repo_url": "https://invalid-domain.com/user/repo"}
        
        response = requests.post(
            f"{API_BASE_URL}/scan-link",
            json=payload,
            timeout=10
        )
        
        if response.status_code != 400:
            print(f"❌ FAIL: Expected 400 for invalid URL, got {response.status_code}")
            return False
        
        print(f"✅ PASS: API correctly rejected invalid URL")
        print(f"   Status Code: {response.status_code}")
        error_data = response.json()
        print(f"   Error: {error_data.get('detail', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"❌ FAIL: {str(e)}")
        return False


def test_no_files_upload():
    """Test error handling with no files in upload."""
    print_section("TEST 7: Error Handling - No Files Upload")
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/scan-upload",
            files={},
            timeout=10
        )
        
        if response.status_code not in [400, 422]:  # 422 for Pydantic validation
            print(f"❌ FAIL: Expected 400/422 for no files, got {response.status_code}")
            return False
        
        print(f"✅ PASS: API correctly rejected empty upload")
        print(f"   Status Code: {response.status_code}")
        
        return True
        
    except Exception as e:
        print(f"❌ FAIL: {str(e)}")
        return False


# ============================================================================
# Main Test Runner
# ============================================================================

def main():
    print("\n")
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║   CodeGuardian AI - Module 4: FastAPI Endpoint Test Suite         ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    
    # Check if API is running
    print("\n🔍 Checking if API server is running...")
    if not check_api_running():
        print("\n" + "="*70)
        print("❌ CANNOT PROCEED - API IS NOT RUNNING")
        print("="*70)
        print("\nStart the API server in a separate terminal:")
        print("  cd d:\\projects\\codeguardianAI")
        print("  venv\\Scripts\\activate")
        print("  python main.py")
        print("\nThen run this test script again.")
        return False
    
    # Run tests
    results = []
    
    # Basic endpoints (fast)
    results.append(("Health Check", test_health_endpoint()))
    results.append(("Status Endpoint", test_status_endpoint()))
    results.append(("Root Endpoint", test_root_endpoint()))
    
    # Error handling
    results.append(("Invalid URL Error", test_invalid_github_url()))
    results.append(("No Files Error", test_no_files_upload()))
    
    # Scanning endpoints (slower)
    results.append(("File Upload Scan", test_scan_upload_endpoint()))
    results.append(("GitHub URL Scan", test_scan_link_endpoint()))
    
    # Print summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED!")
        print("\n🌐 API Ready for Production!")
        print("   - FastAPI Docs: http://localhost:8000/docs")
        print("   - ReDoc: http://localhost:8000/redoc")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
    
    print("="*70 + "\n")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
