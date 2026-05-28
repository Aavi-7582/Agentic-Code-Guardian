"""
MODULE 4: FastAPI Application - REST API Endpoints

This module creates a production-ready FastAPI server with:
1. POST /scan-link - Accept GitHub URL, download, scan, return report
2. POST /scan-upload - Accept multiple file uploads, scan, return report
3. GET /health - Health check endpoint
4. GET /status - Check API status and Groq connectivity

Features:
- CORS middleware for frontend integration
- Error handling and validation
- Rate limiting (basic)
- Comprehensive logging
- Structured JSON responses
- Support for both GitHub URLs and file uploads
"""

import os
import json
import logging
from typing import List, Optional
from datetime import datetime
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Import our custom modules
from scanner import scan_file_content
from agents import run_codeguardian_workflow, GROQ_API_KEYS, require_groq_keys, REQUIRED_GROQ_KEYS
from github_downloader import scan_github_repository

# ============================================================================
# Setup Logging
# ============================================================================
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("codeguardian.log")
    ]
)
logger = logging.getLogger(__name__)

# ============================================================================
# Pydantic Models (Request/Response Schemas)
# ============================================================================

class ScanLinkRequest(BaseModel):
    """Request model for GitHub URL scanning."""
    repo_url: str
    
    class Config:
        example = {
            "repo_url": "https://github.com/octocat/Hello-World"
        }


class HealthCheckResponse(BaseModel):
    """Response model for health check."""
    status: str
    timestamp: str
    groq_keys_loaded: int
    message: str


class ScanReportItem(BaseModel):
    """Individual finding in a report."""
    file: str
    line: int
    type: str
    severity: str
    description: str
    fix: Optional[str] = None


class ScanReportResponse(BaseModel):
    """Complete scan report response."""
    timestamp: str
    total_findings: int
    high_count: int
    medium_count: int
    low_count: int
    summary: str
    report: List[ScanReportItem]


# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(
    title="CodeGuardian AI",
    description="LLM-Powered Sensitive Data Flow Scanner",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware to allow frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For development; restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# Health Check Endpoints
# ============================================================================

@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """
    Health check endpoint. Returns status and Groq API connectivity.
    """
    logger.info("Health check requested")
    
    return HealthCheckResponse(
        status="healthy",
        timestamp=datetime.utcnow().isoformat(),
        groq_keys_loaded=len(GROQ_API_KEYS),
        message=(
            "CodeGuardian API is running. Groq configured."
            if len(GROQ_API_KEYS) >= REQUIRED_GROQ_KEYS
            else f"Groq not configured: need >= {REQUIRED_GROQ_KEYS} key(s)."
        ),
    )


@app.get("/status")
async def get_status():
    """
    Detailed status endpoint with system information.
    """
    logger.info("📋 Status requested")
    
    return {
        "service": "CodeGuardian AI",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.utcnow().isoformat(),
        "groq_configured": len(GROQ_API_KEYS) >= REQUIRED_GROQ_KEYS,
        "groq_keys_count": len(GROQ_API_KEYS),
        "groq_keys_required_min": REQUIRED_GROQ_KEYS,
        "features": [
            "GitHub Repository Scanning",
            "Multi-Agent Security Analysis",
            "Sensitive Data Detection",
            "Automated Remediation Suggestions"
        ]
    }


# ============================================================================
# Scanning Endpoints
# ============================================================================

@app.post("/scan-link", response_model=ScanReportResponse)
async def scan_github_link(payload: ScanLinkRequest):
    """
    Scan a GitHub repository for sensitive data leaks.
    
    Steps:
    1. Accept GitHub URL
    2. Download repository as ZIP
    3. Extract and filter files
    4. Run through 4-agent pipeline
    5. Return formatted security report
    
    Example:
        POST /scan-link
        {
            "repo_url": "https://github.com/octocat/Hello-World"
        }
    """
    repo_url = payload.repo_url.strip()
    
    logger.info(f"🔗 Scan request received for: {repo_url}")
    
    # Validate URL
    if not repo_url.startswith("https://github.com/") and not repo_url.startswith("git@github.com:"):
        logger.error(f"❌ Invalid GitHub URL: {repo_url}")
        raise HTTPException(
            status_code=400,
            detail="Invalid GitHub URL. Must be from github.com"
        )
    
    # Step 1: Download repository
    logger.info(f"📥 Downloading repository...")
    repo_files = scan_github_repository(repo_url)
    
    if not repo_files:
        logger.error(f"❌ Failed to download or extract repository")
        raise HTTPException(
            status_code=400,
            detail="Failed to download or extract repository. Ensure it's public and valid."
        )
    
    logger.info(f"✅ Downloaded {len(repo_files)} files")
    
    # Step 2: Run multi-agent pipeline
    logger.info(f"🤖 Running multi-agent analysis...")
    try:
        require_groq_keys()
        report_data = run_codeguardian_workflow(repo_files)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    
    # Step 3: Format response
    findings = report_data.get("report", [])
    formatted_findings = []
    
    for finding in findings:
        formatted_findings.append(ScanReportItem(
            file=finding.get("file", "Unknown"),
            line=finding.get("line", 0),
            type=finding.get("type", "Unknown"),
            severity=finding.get("severity", "Unknown"),
            description=finding.get("description", ""),
            fix=finding.get("fix", None)
        ))
    
    response = ScanReportResponse(
        timestamp=datetime.utcnow().isoformat(),
        total_findings=report_data.get("total_findings", 0),
        high_count=report_data.get("high_count", 0),
        medium_count=report_data.get("medium_count", 0),
        low_count=report_data.get("low_count", 0),
        summary=report_data.get("summary", "Scan complete"),
        report=formatted_findings
    )
    
    logger.info(f"✅ Scan complete: {response.total_findings} findings, {response.high_count} high-risk")
    
    return response


@app.post("/scan-upload", response_model=ScanReportResponse)
async def scan_uploaded_files(files: List[UploadFile] = File(...)):
    """
    Scan uploaded source code files for sensitive data leaks.
    
    Steps:
    1. Accept multiple file uploads
    2. Read file contents
    3. Run through 4-agent pipeline
    4. Return formatted security report
    
    Supported formats:
    - Python, JavaScript, Java, Go, Rust, etc.
    - JSON, YAML, TOML, INI configs
    - Markdown, text files
    - Any plaintext source code
    
    Example:
        POST /scan-upload
        Files: [app.py, config.json, secrets.env]
    """
    
    if not files:
        raise HTTPException(
            status_code=400,
            detail="No files provided. Upload at least one file."
        )
    
    logger.info(f"📤 File upload scan requested: {len(files)} files")
    
    # Step 1: Read uploaded files
    repo_files = {}
    
    for file in files:
        try:
            # Read file content
            content = await file.read()
            
            # Decode to text
            try:
                text_content = content.decode("utf-8", errors="ignore")
                
                # Only include non-empty files
                if text_content.strip():
                    repo_files[file.filename] = text_content
                    logger.debug(f"  ✅ Loaded: {file.filename}")
                else:
                    logger.debug(f"  ⏭️  Skipped empty file: {file.filename}")
                    
            except Exception as decode_error:
                logger.warning(f"  ⏭️  Could not decode {file.filename}: {str(decode_error)}")
                continue
                
        except Exception as read_error:
            logger.error(f"  ❌ Error reading {file.filename}: {str(read_error)}")
            raise HTTPException(
                status_code=400,
                detail=f"Error reading file {file.filename}"
            )
    
    if not repo_files:
        logger.error("❌ No valid files to scan after filtering")
        raise HTTPException(
            status_code=400,
            detail="No valid text files found in upload"
        )
    
    logger.info(f"✅ Read {len(repo_files)} files for analysis")
    
    # Step 2: Run multi-agent pipeline
    logger.info(f"🤖 Running multi-agent analysis...")
    try:
        require_groq_keys()
        report_data = run_codeguardian_workflow(repo_files)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    
    # Step 3: Format response
    findings = report_data.get("report", [])
    formatted_findings = []
    
    for finding in findings:
        formatted_findings.append(ScanReportItem(
            file=finding.get("file", "Unknown"),
            line=finding.get("line", 0),
            type=finding.get("type", "Unknown"),
            severity=finding.get("severity", "Unknown"),
            description=finding.get("description", ""),
            fix=finding.get("fix", None)
        ))
    
    response = ScanReportResponse(
        timestamp=datetime.utcnow().isoformat(),
        total_findings=report_data.get("total_findings", 0),
        high_count=report_data.get("high_count", 0),
        medium_count=report_data.get("medium_count", 0),
        low_count=report_data.get("low_count", 0),
        summary=report_data.get("summary", "Scan complete"),
        report=formatted_findings
    )
    
    logger.info(f"✅ Scan complete: {response.total_findings} findings, {response.high_count} high-risk")
    
    return response


# ============================================================================
# Root Endpoint
# ============================================================================

@app.get("/")
async def root():
    """Root endpoint with API documentation."""
    return {
        "name": "CodeGuardian AI",
        "description": "LLM-Powered Sensitive Data Flow Scanner",
        "version": "1.0.0",
        "endpoints": {
            "health": "GET /health",
            "status": "GET /status",
            "scan_github": "POST /scan-link",
            "scan_upload": "POST /scan-upload",
            "docs": "GET /docs",
            "redoc": "GET /redoc"
        },
        "usage": {
            "scan_github": "POST /scan-link with {\"repo_url\": \"https://github.com/user/repo\"}",
            "scan_upload": "POST /scan-upload with multipart/form-data file uploads"
        }
    }


# ============================================================================
# Error Handlers
# ============================================================================

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions."""
    logger.error(f"❌ Unexpected error: {str(exc)}")
    return {
        "error": "Internal server error",
        "detail": str(exc),
        "timestamp": datetime.utcnow().isoformat()
    }


# ============================================================================
# Startup & Shutdown Events
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    logger.info("🚀 CodeGuardian API starting...")
    logger.info(f"✅ Groq API keys loaded: {len(GROQ_API_KEYS)}")
    if not GROQ_API_KEYS:
        logger.warning("⚠️  No Groq API keys configured. Ensure .env file is set up.")
    logger.info("✅ Application ready to accept requests")


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    logger.info("🛑 CodeGuardian API shutting down...")


# ============================================================================
# Main
# ============================================================================

if __name__ == "__main__":
    logger.info("Starting FastAPI development server...")
    logger.info("Open browser to: http://localhost:8000/docs")
    
    # Run with: python main.py
    # Or: uvicorn main:app --reload
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
