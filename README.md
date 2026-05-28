# CodeGuardian AI 🛡️

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19.0.0-20232A?style=flat&logo=react)](https://react.dev/)
[![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-3.4.17-38B2AC?style=flat&logo=tailwind-css)](https://tailwindcss.com/)
[![Groq](https://img.shields.io/badge/Powered_by-Groq_Llama_3.3-orange?style=flat)](https://groq.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

CodeGuardian AI is an intelligent, autonomous **Multi-Agent AI Security Platform** engineered to safeguard codebases from critical security vulnerabilities, credential exposures, and PII leaks. By utilizing a specialized, decoupled **4-Agent Pipeline** powered by **Groq (Llama 3.3 70B)**, the platform replaces rigid traditional scanners with context-aware semantic reasoning to discover secrets, analyze architectural risk severities, and generate production-ready code fixes.

Built with high-performance modern web technologies, CodeGuardian AI combines deterministic local execution with probabilistic cloud LLM intelligence to build a fast, secure, and privacy-first code auditing experience.

---

## ✨ Key Features

### 🤖 Autonomous Multi-Agent Pipeline
* **Decoupled Workflows:** The analysis is broken into 4 distinct, domain-specific agent roles to prevent model hallucination.
* **Hybrid Processing:** Combines high-speed, local CPU-bound regular expression scanners with cloud-hosted LLM cognitive capabilities.

### 🔒 Context-Aware Security Analysis
* **Intelligent Risk Evaluation:** Uses semantic parsing to distinguish between active production risks and harmless mock variables.
* **Severity Grading Matrix:** Classically categorizes vulnerabilities into distinct risk profiles (**High/Medium/Low**).

### 🛠️ Self-Healing Code Remediation
* **Automated Patches:** Autonomously generates localized code modifications to secure detected leaks instantly.
* **Best Practice Generation:** Provides structural suggestions, such as environment tracking wrappers, alongside code fixes.

### ⚡ Resilient Core Engineering
* **Multi-Key API Rotator Module:** Features a thread-safe, round-robin credentials key-rotation system to bypass Groq rate-limiting.
* **Zero Persistence Privacy:** Scanned code is processed in volatile memory and transient directories, which are purged post-execution.

---
## 🏗️ System Architecture & Data Flow

CodeGuardian AI utilizes a decoupled, event-driven-style architecture to process repositories safely and efficiently. The pipeline is split into a **Stateless Ingestion Layer**, a **Deterministic Regex Engine**, and an **LLM-Powered Semantic Pipeline** backed by a custom, fault-tolerant API rotation middleware.

### 🧩 Architectural Overview



Below is the end-to-end data sequence when a user requests a scan:

```text
 ┌────────────────┐        ┌────────────────┐        ┌─────────────────┐
 │  React Client  │ ──────►│  FastAPI App   │ ──────►│   Git Engine    │
 │ (Vite/Tailwind)│◄───────│ (Uvicorn Core) │◄───────│(Repo Downloader)│
 └────────────────┘        └───────┬────────┘        └─────────────────┘
                                   │
                                   ▼
                       ┌───────────────────────┐
                       │   4-AGENT PIPELINE    │
                       └───────────────────────┘
                                   │
       ┌───────────────────────────┴───────────────────────────┐
       ▼                                                       ▼
 ┌───────────┐       ┌───────────┐       ┌───────────┐       ┌───────────┐
 │  Agent 1  │ ─────►│  Agent 2  │ ─────►│  Agent 3  │ ─────►│  Agent 4  │
 │  Reader   │       │ Detector  │       │ Analyzer  │       │ Generator │
 └───────────┘       └─────┬─────┘       └─────┬─────┘       └─────┬─────┘
                           │                   │                   │
                     (Local Engine)      (Groq Llama 3)      (Groq Llama 3)
                           │                   │                   │
                           ▼                   ▼                   ▼
                     [Regex Sweep]       [Risk Metric]       [Code Fixes]
                                               │                   │
                                               ▼                   ▼
                                     ┌───────────────────────────────┐
                                     │  Groq API Key Rotator Core    │
                                     │  [Key 1] ──► [Key 2] ──► Retry│
                                     └───────────────────────────────┘
```
#### 🔁 Flow Sequence Breakpoints

1. **Ingestion Loop:** The `React Client` dispatches payloads to the `FastAPI App`. If a remote URL is provided, the `Git Engine` extracts components into temporary scratch memory.
2. **Deterministic Sieve (Agent 1 & 2):** Files are read by the `Repository Reader` (Agent 1) and fed to the `PII/Secret Detector` (Agent 2). Agent 2 runs a local regex sweep to drop safe files, minimizing token costs.
3. **Cognitive Evaluation (Agent 3 & 4):** Flagged snippets are escalated to the `Risk Analyzer` (Agent 3) to filter false positives via **Groq (Llama 3.3 70B)**. The `Fix Generator` (Agent 4) then formulates a code mitigation patch.
4. **Rotator Shield Core:** All cloud inference queries pass through a centralized API key-rotator to hot-swap tokens upon encountering rate limit exceptions.

### 📂 Directory Structure

```text
CodeGuardianAI/
├── frontend/                        # React Frontend Workspace
│   ├── src/                         # Application Source
│   │   ├── components/              # Reusable UI Architecture Elements
│   │   ├── pages/                   # Application Layout Views
│   │   └── main.jsx                 # Client entry point initialization
│   ├── package.json                 # Client environment dependency matrix
├── agents.py                        # Multi-Agent pipeline, LLM prompts & key rotation
├── scanner.py                       # High-speed deterministic regex layer (Agent 2)
├── github_downloader.py             # Stateless Git ingestion & repo extract tool
├── main.py                          # FastAPI endpoint router & core entry point
├── vuln_test.py                     # Mock insecure module for demo validations
├── requirements.txt                 # Core backend package matrix
├── .env.example                     # Reference tracking template file
└── .gitignore                       # Core version-control restriction rules

```

## Prerequisites

- Python **3.10+**
- Node.js **18+** (for frontend)
- Groq API keys (free tier): https://console.groq.com/

## Setup

### 1) Backend (FastAPI)

Create an env file and add your Groq keys:

```powershell
copy .env.example .env
```

Edit `.env` and set **at least 2** keys:

```env
GROQ_API_KEY_1=gsk_...
GROQ_API_KEY_2=gsk_...
# Optional extras
GROQ_API_KEY_3=gsk_...
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Run the API:

```powershell
python main.py
```

Open Swagger docs:

- `http://localhost:8000/docs`

### 2) Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

Open:

- `http://localhost:5173`

If your backend is not on `http://localhost:8000`, set:

```powershell
$env:VITE_API_BASE_URL="http://localhost:8000"
```

## API reference

### Health

- `GET /health` — returns service status and Groq key count/requirement
- `GET /status` — returns detailed status and feature list

### Scan a GitHub repository

- `POST /scan-link`
- Body:

```json
{ "repo_url": "https://github.com/user/repo" }
```

### Scan uploaded files

- `POST /scan-upload`
- `multipart/form-data` field name: `files` (multiple files allowed)

## Running the included scripts

These are simple “manual test” scripts you can run locally:

```powershell
python test_agents.py
python test_integration.py
python test_github_downloader.py
python test_api.py
```

## Common issues / troubleshooting

- **503 Groq not configured**: you must set at least `GROQ_API_KEY_1` and `GROQ_API_KEY_2` in `.env` (see `.env.example`).
- **Groq rate limits**: add more keys (`GROQ_API_KEY_3`, `GROQ_API_KEY_4`, …). Rotation is automatic.
- **Frontend can’t reach backend**: confirm backend is running on port 8000, or set `VITE_API_BASE_URL`.
- **Large repos are slow**: scanning downloads + extracts many files; try a smaller repo first.

## Security notes (important)

- Never commit `.env` (use `.env.example` only).
- If you accidentally committed secrets to Git, rotate them immediately.
- This tool helps detection, but it’s not a substitute for a full security review.
