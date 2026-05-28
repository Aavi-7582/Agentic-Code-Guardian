"""
MODULE 3: GitHub Repository Downloader

This module handles:
1. Converting GitHub URLs to downloadable ZIP links
2. Downloading repositories from GitHub (no auth required for public repos)
3. Extracting ZIP files in-memory (no disk bloat)
4. Traversing directory structure intelligently
5. Filtering files by type and directory
6. Feeding extracted files to the multi-agent pipeline

Features:
- Supports multiple branch names (main, master, develop)
- Automatic fallback if branch doesn't exist
- Skips large directories (node_modules, .git, etc.)
- Skips binary files
- Memory-efficient in-memory extraction
- Comprehensive error handling
"""

import os
import io
import re
import zipfile
import requests
import logging
from typing import Dict, Optional, Tuple
from urllib.parse import urlparse

# Setup logging
logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# ============================================================================
# Constants
# ============================================================================

# GitHub URL patterns (handle various formats)
GITHUB_PATTERNS = [
    r"https://github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$",  # https://github.com/user/repo
    r"git@github\.com:([^/]+)/([^/]+?)(?:\.git)?/?$",       # git@github.com:user/repo
    r"https://github\.com/([^/]+)/([^/]+)/tree/([^/]+)",    # With branch
]

# Branches to try in order
BRANCH_PRIORITY = ["main", "master", "develop", "trunk"]

# File extensions to SKIP (binary, compiled, generated)
SKIP_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".svg",
    ".mp4", ".mov", ".avi", ".webm", ".mp3",
    ".zip", ".tar", ".gz", ".7z", ".rar",
    ".exe", ".dll", ".so", ".o", ".a", ".bin",
    ".pyc", ".pyo", ".class", ".o", ".obj",
    ".pdf", ".xlsx", ".xls", ".doc", ".docx",
    ".whl", ".egg", ".so", ".dylib",
    ".lock",  # Package lock files (too large)
}

# Directories to SKIP (large, binary, not relevant)
SKIP_DIRS = {
    "node_modules",      # npm packages (massive)
    ".git",              # Git history (massive)
    "__pycache__",       # Python compiled
    ".venv", "venv",     # Virtual environments
    "env", ".env",       # Environment folders
    ".idea", ".vscode",  # IDE configs
    "dist", "build",     # Build artifacts
    "target",            # Maven/Rust build
    ".gradle",           # Gradle cache
    "vendor",            # Composer packages
    "coverage",          # Coverage reports
    ".next", ".nuxt",    # Framework build
    "out", "bin",        # Compiled binaries
    "node_modules/.bin", # Binary wrappers
    ".pytest_cache",     # Pytest cache
    "site-packages",     # Installed packages
}

# Maximum total file size to scan (prevent downloading massive repos)
MAX_TOTAL_SIZE = 50 * 1024 * 1024  # 50 MB

# Maximum individual file size
MAX_FILE_SIZE = 5 * 1024 * 1024    # 5 MB

# Timeout for HTTP requests
REQUEST_TIMEOUT = 30  # seconds


# ============================================================================
# URL Parsing & Validation
# ============================================================================

def parse_github_url(url: str) -> Optional[Tuple[str, str, Optional[str]]]:
    """
    Parse GitHub URL to extract owner, repo name, and optionally branch.
    
    Returns:
        Tuple of (owner, repo, branch) or None if invalid
        
    Examples:
        "https://github.com/user/repo" -> ("user", "repo", None)
        "https://github.com/user/repo/tree/dev" -> ("user", "repo", "dev")
    """
    url = url.strip()
    
    # Remove common suffixes
    if url.endswith(".git"):
        url = url[:-4]
    if url.endswith("/"):
        url = url[:-1]
    
    # Try each pattern
    for pattern in GITHUB_PATTERNS:
        match = re.match(pattern, url)
        if match:
            groups = match.groups()
            if len(groups) == 2:
                return (groups[0], groups[1], None)
            elif len(groups) == 3:
                return (groups[0], groups[1], groups[2])
    
    return None


def should_skip_path(path: str) -> bool:
    """
    Determine if a file or directory path should be skipped.
    
    Returns: True if path should be skipped, False otherwise
    """
    # Check file extension
    if any(path.lower().endswith(ext) for ext in SKIP_EXTENSIONS):
        return True
    
    # Check directory names
    path_parts = path.replace("\\", "/").split("/")
    for part in path_parts:
        if part in SKIP_DIRS:
            return True
    
    return False


def is_text_file(filename: str, content_sample: bytes = None) -> bool:
    """
    Heuristic to determine if a file is text (not binary).
    
    Checks:
    1. File extension (if recognized code/text extension)
    2. Common text file names without extensions
    3. Content sampling (check for null bytes)
    """
    # Common text file extensions
    text_extensions = {
        ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".cpp", ".c", ".h",
        ".go", ".rs", ".rb", ".php", ".swift", ".kt", ".scala", ".groovy",
        ".sql", ".json", ".yaml", ".yml", ".xml", ".html", ".css", ".scss",
        ".md", ".txt", ".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd",
        ".gradle", ".maven", ".pom", ".properties", ".conf", ".cfg",
        ".env", ".example", ".template", ".tf", ".tfvars", ".hcl",
        ".toml", ".ini", ".gitignore", ".dockerignore", ".editorconfig",
        ".eslintrc", ".prettierrc", ".vue", ".lua", ".pl", ".r",
        ".m", ".swift", ".kt", ".clj", ".ex", ".exs", ".erl", ".hrl",
    }
    
    # Common text file names without extensions
    text_filenames = {
        "readme", "license", "makefile", "dockerfile", "gemfile", "rakefile",
        "procfile", "appfile", "fastfile", "guardfile", "capfile", "thorfile",
        "rakefile", "berksfile", "cheffile", "sinatra", "wirefile",
        "requirements", "setup", "install", "uninstall", "changelog",
        "authors", "contributors", "license", "manifest", "notice",
        ".gitignore", ".gitattributes", ".env", ".npmrc", ".babelrc",
        ".eslintrc", ".prettierrc", ".editorconfig", "tslint.json",
    }
    
    # Check extension
    filename_lower = filename.lower()
    
    # Check by extension
    if any(filename_lower.endswith(ext) for ext in text_extensions):
        return True
    
    # Check by filename (with or without extension)
    basename = os.path.basename(filename_lower)
    if basename in text_filenames:
        return True
    
    # For files without extension, check if they're in the common text names
    if "." not in basename and basename.lower() in text_filenames:
        return True
    
    # If we have content sample, check for binary markers (null bytes)
    if content_sample:
        # If no null bytes in first 8KB, likely text
        if b"\x00" not in content_sample[:8192]:
            return True
        return False
    
    # Default to False to be conservative with unknown formats
    return False


# ============================================================================
# Download & Extract
# ============================================================================

def download_github_repo_as_zip(owner: str, repo: str, branch: Optional[str] = None) -> Optional[io.BytesIO]:
    """
    Download GitHub repository as ZIP file.
    
    Args:
        owner: GitHub username or organization
        repo: Repository name
        branch: Branch name (optional, tries priority list if not specified)
        
    Returns:
        BytesIO object containing ZIP file, or None if download failed
    """
    branches_to_try = [branch] if branch else BRANCH_PRIORITY
    
    for attempt_branch in branches_to_try:
        zip_url = f"https://github.com/{owner}/{repo}/archive/refs/heads/{attempt_branch}.zip"
        
        logger.info(f"📥 Downloading: {owner}/{repo}/{attempt_branch}")
        
        try:
            response = requests.get(zip_url, timeout=REQUEST_TIMEOUT, stream=True)
            
            if response.status_code == 200:
                # Stream download to avoid loading entire file at once
                total_size = 0
                chunks = []
                
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        total_size += len(chunk)
                        if total_size > MAX_TOTAL_SIZE:
                            logger.warning(f"⚠️  Repo exceeds {MAX_TOTAL_SIZE / 1024 / 1024:.0f}MB limit")
                            return None
                        chunks.append(chunk)
                
                logger.info(f"✅ Downloaded {total_size / 1024 / 1024:.2f}MB")
                return io.BytesIO(b"".join(chunks))
            
            elif response.status_code == 404:
                logger.debug(f"  Branch '{attempt_branch}' not found, trying next...")
                continue
            
            else:
                logger.error(f"❌ HTTP {response.status_code}: {response.reason}")
                return None
                
        except requests.Timeout:
            logger.error(f"❌ Download timeout ({REQUEST_TIMEOUT}s). Repo might be too large or connection is slow.")
            return None
        except Exception as e:
            logger.error(f"❌ Download error: {str(e)}")
            return None
    
    logger.error(f"❌ Could not find valid branch. Tried: {', '.join(branches_to_try)}")
    return None


def extract_repo_files(zip_bytes: io.BytesIO) -> Dict[str, str]:
    """
    Extract and parse all text files from ZIP archive.
    
    Returns:
        Dictionary of {relative_path: file_content}
    """
    repo_files = {}
    total_files = 0
    skipped_files = 0
    
    try:
        with zipfile.ZipFile(zip_bytes) as z:
            # Get root folder name (usually repo-branch)
            namelist = z.namelist()
            if not namelist:
                logger.warning("⚠️  ZIP file is empty")
                return {}
            
            root_folder = namelist[0].split("/")[0]
            logger.info(f"📦 Extracting from: {root_folder}")
            
            for file_info in z.infolist():
                total_files += 1
                
                # Skip directories
                if file_info.is_dir():
                    continue
                
                # Skip files by path
                if should_skip_path(file_info.filename):
                    skipped_files += 1
                    continue
                
                # Remove root folder prefix
                relative_path = file_info.filename.split("/", 1)[-1] if "/" in file_info.filename else file_info.filename
                
                # Skip if file is too large
                if file_info.file_size > MAX_FILE_SIZE:
                    logger.debug(f"  ⏭️  Skipped {relative_path} ({file_info.file_size / 1024}KB, too large)")
                    skipped_files += 1
                    continue
                
                # Try to read file
                try:
                    with z.open(file_info) as f:
                        raw_content = f.read()
                        
                        # Check if file is actually text
                        if not is_text_file(file_info.filename, raw_content):
                            skipped_files += 1
                            continue
                        
                        # Decode to text (ignore binary markers)
                        try:
                            content = raw_content.decode("utf-8", errors="ignore")
                            if content.strip():  # Only include non-empty files
                                repo_files[relative_path] = content
                        except Exception as decode_error:
                            logger.debug(f"  ⏭️  Could not decode {relative_path}")
                            skipped_files += 1
                            
                except Exception as read_error:
                    logger.debug(f"  ⏭️  Could not read {relative_path}: {str(read_error)}")
                    skipped_files += 1
        
        logger.info(f"✅ Extracted {len(repo_files)} files (skipped {skipped_files}/{total_files})")
        return repo_files
        
    except zipfile.BadZipFile:
        logger.error("❌ Downloaded file is not a valid ZIP archive")
        return {}
    except Exception as e:
        logger.error(f"❌ Extraction error: {str(e)}")
        return {}


# ============================================================================
# Main Function: GitHub to Agent Pipeline
# ============================================================================

def scan_github_repository(repo_url: str) -> Dict[str, str]:
    """
    Complete pipeline: GitHub URL -> Download -> Extract -> Return file dict
    
    Args:
        repo_url: Full GitHub URL (e.g., https://github.com/user/repo)
        
    Returns:
        Dictionary of {filename: content} ready for agents.py workflow
    """
    logger.info("\n" + "="*70)
    logger.info("🔗 GITHUB REPO DOWNLOADER")
    logger.info("="*70)
    
    # Step 1: Parse URL
    logger.info(f"\n🔍 Parsing URL: {repo_url}")
    parsed = parse_github_url(repo_url)
    
    if not parsed:
        logger.error(f"❌ Invalid GitHub URL format")
        logger.info("Expected formats:")
        logger.info("  - https://github.com/user/repo")
        logger.info("  - https://github.com/user/repo.git")
        logger.info("  - git@github.com:user/repo.git")
        return {}
    
    owner, repo, branch = parsed
    logger.info(f"✅ Parsed: owner='{owner}', repo='{repo}', branch='{branch}'")
    
    # Step 2: Download ZIP
    logger.info(f"\n📥 Downloading repository...")
    zip_bytes = download_github_repo_as_zip(owner, repo, branch)
    
    if not zip_bytes:
        logger.error("❌ Failed to download repository")
        return {}
    
    # Step 3: Extract files
    logger.info(f"\n📂 Extracting files...")
    repo_files = extract_repo_files(zip_bytes)
    
    if not repo_files:
        logger.error("❌ No text files found to scan")
        return {}
    
    logger.info("="*70)
    logger.info(f"✅ Ready for analysis: {len(repo_files)} files")
    logger.info("="*70 + "\n")
    
    return repo_files


# ============================================================================
# Testing
# ============================================================================

if __name__ == "__main__":
    # Test with a real public repository
    test_repos = [
        "https://github.com/torvalds/linux",  # Large repo
        "https://github.com/octocat/Hello-World",  # Small test repo
        "https://github.com/python/cpython",  # Python repo
    ]
    
    logger.info("🧪 Testing GitHub Downloader\n")
    
    # Parse URL test
    logger.info("Testing URL parsing...")
    test_urls = [
        "https://github.com/user/repo",
        "https://github.com/user/repo.git",
        "https://github.com/user/repo/tree/main",
        "git@github.com:user/repo.git",
    ]
    
    for url in test_urls:
        result = parse_github_url(url)
        if result:
            logger.info(f"✅ {url} -> {result}")
        else:
            logger.error(f"❌ {url} -> FAILED TO PARSE")
    
    # Full download test
    logger.info("\n\nTesting full download pipeline...")
    result = scan_github_repository("https://github.com/octocat/Hello-World")
    
    if result:
        logger.info(f"\n✅ SUCCESS: Extracted {len(result)} files")
        for filename in list(result.keys())[:5]:
            logger.info(f"   - {filename}")
    else:
        logger.error("❌ FAILED: No files extracted")
