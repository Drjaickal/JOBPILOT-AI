::: {align="center"}
# JOBPILOT AI

### Your Personal AI Career Agent

**Discover opportunities. Understand requirements. Prepare better
applications. Stay in control.**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Ollama](https://img.shields.io/badge/AI-Ollama-111111?style=for-the-badge&logo=ollama&logoColor=white)](https://ollama.com/)
[![Qwen3](https://img.shields.io/badge/Model-Qwen3--4B-6E56CF?style=for-the-badge)](https://ollama.com/library/qwen3)
[![PySide6](https://img.shields.io/badge/Desktop-PySide6-41CD52?style=for-the-badge)](https://doc.qt.io/qtforpython-6/)
[![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)

**Local-first · Privacy-conscious · Human-approved · Designed for ₹0 AI
API spend**
:::

------------------------------------------------------------------------

## The vision

Job searching is fragmented. Opportunities are spread across job boards
and company career pages. Eligibility rules vary. Every job description
takes time to evaluate, and tailoring and tracking applications can
become a second job.

**JOBPILOT AI is being built to bring that workflow into one desktop
application.**

It uses a locally running language model through Ollama to help
candidates discover relevant software roles, understand job
requirements, compare them with a candidate profile, prepare
job-specific resume drafts, and manage applications with explicit human
approval.

> **The principle:** automate repetitive work, explain the decisions,
> and leave the final application decision with the candidate.

## The workflow

  -----------------------------------------------------------------------
  Step                                What JOBPILOT AI is designed to do
  ----------------------------------- -----------------------------------
  **01 --- Discover**                 Find relevant roles from supported
                                      job sources

  **02 --- Understand**               Extract responsibilities, skills
                                      and eligibility requirements

  **03 --- Match**                    Compare a job description with the
                                      candidate profile and explain gaps

  **04 --- Prepare**                  Create a tailored resume draft
                                      using verified candidate
                                      information

  **05 --- Review**                   Let the candidate inspect the job,
                                      resume and application details

  **06 --- Apply**                    Proceed only after explicit
                                      approval and through permitted
                                      methods

  **07 --- Track**                    Save application status and prepare
                                      useful career reports
  -----------------------------------------------------------------------

## Product capabilities

The following is the intended product scope. Capabilities are being
implemented incrementally; see the status table below.

### 🔎 Intelligent job discovery

-   Search supported Indian job sources and public listings.
-   Find software engineering internships, graduate roles and
    entry-level positions.
-   Explore eligible international remote opportunities.
-   Filter by role, skills, location, work mode and graduation year.
-   Normalize listings and identify duplicates.

### 🧠 Local AI job analysis

-   Parse job descriptions into structured requirements.
-   Identify required and preferred skills.
-   Check education, graduation-year and experience requirements.
-   Compare role requirements with a candidate profile.
-   Explain strengths, missing skills and eligibility concerns.

### 📄 Resume tailoring with integrity

-   Use an original PDF resume as the source document.
-   Suggest job-relevant wording and content ordering.
-   Preserve factual claims and original hyperlinks.
-   Never invent experience, qualifications, certifications or
    achievements.
-   Generate a separate job-specific resume draft and validate the
    output.

The original resume should remain untouched. Resume-match scores, when
implemented, will be estimates for prioritization---not guarantees of
ATS performance or selection.

### ✅ Human-approved applications

-   Prepare application details for review.
-   Show the job description and tailored resume before submission.
-   Require explicit user approval for every application.
-   Record the outcome in the application tracker.
-   Respect website access restrictions and platform terms.

### 📬 Career briefings and preparation

-   Summarize discovered opportunities and application status.
-   Include salary information when reliable sources provide it.
-   Suggest role-specific skills and interview topics to study.
-   Prepare negotiation talking points based on available evidence.
-   Send daily reports through Gmail (planned).

## Architecture

JOBPILOT AI is designed as a modular, local-first desktop application.
The Python application coordinates the workflow, while Ollama serves the
language model locally.

``` mermaid
flowchart TD
    UI[PySide6 Desktop UI] --> CORE[Application Core]
    CORE --> DISC[Job Discovery]
    CORE --> AI[Local AI Service]
    CORE --> RES[Resume Pipeline]
    CORE --> APPROVE[Human Approval]
    DISC --> NORMALIZE[Normalize and Deduplicate]
    NORMALIZE --> MATCH[Eligibility and Job Matching]
    AI --> OLLAMA[Ollama Runtime]
    OLLAMA --> QWEN[Qwen3-4B]
    MATCH --> RES
    RES --> VALIDATE[Resume Integrity Checks]
    VALIDATE --> APPROVE
    APPROVE --> APPLY[Permitted Application Workflow]
    APPLY --> TRACK[Application Tracking]
    TRACK --> DB[(SQLite)]
    TRACK --> MAIL[Gmail Reports - Planned]
```

### Technology choices

  Technology    Role
  ------------- ------------------------------------
  Python 3.12   Core application and orchestration
  PySide6       Desktop interface
  Ollama        Local LLM runtime
  Qwen3-4B      Main local language model
  HTTPX         HTTP communication
  Pydantic      Structured data validation
  SQLAlchemy    Database ORM (planned integration)
  SQLite        Local persistence (next milestone)
  PyMuPDF       PDF extraction (planned)
  Gmail API     Email reporting (planned)

## Local-first by design

-   **Local inference:** prompts sent to the configured Ollama instance
    are processed on the user's machine.
-   **Local candidate data:** the intended design keeps profiles,
    resumes, generated documents and application history locally.
-   **No paid AI API dependency:** the target architecture uses a
    locally running model rather than paid hosted LLM APIs.
-   **Internet is still required for connected features:** job discovery
    and Gmail reporting communicate with external services when enabled.
-   **Human control:** applications are not submitted without explicit
    approval.
-   **Platform-aware automation:** public visibility of a job listing
    does not imply permission to scrape a website or automate its
    application process.

"Local-first" does not mean every network interaction is local. External
integrations will be opt-in and documented.

## Current development status

This repository is an early prototype. The working foundation is
intentionally small.

  Capability                             Status
  -------------------------------------- -------------------
  Python 3.12 project environment        ✅ Working
  Ollama connectivity                    ✅ Working
  Qwen3-4B local inference               ✅ Tested
  Initial PySide6 desktop window         ✅ Working
  Background inference worker            ✅ Prototype
  SQLite persistence layer               🧭 Next milestone
  Candidate profile management           Planned
  Job-source connectors                  Planned
  Eligibility and job-match analysis     Planned
  PDF resume extraction and generation   Planned
  Hyperlink-preservation validation      Planned
  Approval and application tracking      Planned
  Gmail reports                          Planned

## Roadmap

-   [x] Python environment and project foundation
-   [x] Local Ollama and Qwen3-4B integration
-   [x] Initial PySide6 desktop interface
-   [ ] SQLite database and persistent settings
-   [ ] Candidate profile and configurable search filters
-   [ ] Job discovery connectors and normalized listings
-   [ ] Job-description analysis and eligibility checks
-   [ ] Job-match explanations and scoring
-   [ ] PDF resume pipeline and integrity validation
-   [ ] Human-approved application workflow
-   [ ] Gmail reporting and career preparation insights
-   [ ] Testing, security hardening and packaging

## Run locally

### Prerequisites

-   Windows 10/11
-   Python 3.12
-   Git
-   [Ollama for Windows](https://ollama.com/download)

### 1. Clone the repository

``` powershell
git clone https://github.com/Drjaickal/JOBPILOT-AI.git
cd JOBPILOT-AI
```

### 2. Create and activate a virtual environment

``` powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

``` powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Pull the model

``` powershell
ollama pull qwen3:4b
```

Ollama normally runs as a background service on Windows. If it is not
already running, start it in a separate terminal:

``` powershell
ollama serve
```

### 5. Launch the desktop application

From the repository root, with the virtual environment active:

``` powershell
$env:PYTHONPATH = "$PWD\src"
python -m jobpilot.main
```

The prototype connects to Ollama at `http://127.0.0.1:11434`.

## Hardware target

The first development machine has:

-   NVIDIA GeForce RTX 3050 with 4 GB VRAM
-   16 GB system RAM
-   Windows 11
-   Qwen3-4B through Ollama

The model may use both GPU and system memory. Performance depends on
available VRAM, context length, other running applications and Ollama's
runtime configuration. The design favors lightweight, sequential
inference rather than loading multiple models concurrently.

## Repository structure

``` text
JOBPILOT-AI/
├── config/
├── data/                   # Local-only data (gitignored)
├── logs/                   # Local-only logs (gitignored)
├── reports/                # Local-only reports (gitignored)
├── src/
│   └── jobpilot/
│       ├── ai/
│       │   └── ollama_client.py
│       ├── desktop/
│       │   └── window.py
│       └── main.py
├── tests/
├── .gitignore
├── requirements.txt
└── README.md
```

The structure will expand as database, discovery, resume and application
modules are implemented.

## Developer

::: {align="center"}
### Avijit Acharya

Computer Science & Engineering · Software Development · AI / GenAI · RAG
· Cloud & DevOps

[![GitHub](https://img.shields.io/badge/GitHub-Drjaickal-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Drjaickal)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Avijit_Acharya-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/avijit-acharya-532a76209/)
:::

## Contributing

Ideas, bug reports and contributions are welcome. The project is
evolving, so opening an issue to discuss a substantial change before
submitting a pull request is appreciated.

## License

No license has been selected yet. Until one is added, the repository
should be treated as **all rights reserved**. Public visibility alone
does not grant permission to reuse, modify or redistribute the code.

------------------------------------------------------------------------

::: {align="center"}
**Built with care by Avijit Acharya.**

*Make the job search more focused. Keep the candidate in control.*
:::
