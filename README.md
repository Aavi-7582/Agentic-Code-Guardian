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