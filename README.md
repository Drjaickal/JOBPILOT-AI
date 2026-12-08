<div align="center">

<img src="assets/jobpilot-scribble.svg" alt="JOBPILOT AI — hand-drawn animated underline" width="100%" />

# JOBPILOT AI

### Your local-first AI career copilot

**Find direction. Prove your strengths. Prepare with confidence.**

<p>
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/AI-Ollama-111111?style=for-the-badge&logo=ollama&logoColor=white" alt="Ollama">
  <img src="https://img.shields.io/badge/Model-Qwen3--4B-6E56CF?style=for-the-badge" alt="Qwen3 4B">
  <img src="https://img.shields.io/badge/Desktop-PySide6-41CD52?style=for-the-badge" alt="PySide6">
  <img src="https://img.shields.io/badge/Database-SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite">
</p>

<p>
  <strong>Local-first</strong> · <strong>Evidence-aware</strong> ·
  <strong>Human-approved</strong> · <strong>No paid AI API required</strong>
</p>

<p>
  <a href="#-what-it-does">Explore</a> ·
  <a href="#-architecture">Architecture</a> ·
  <a href="#-get-started">Get started</a> ·
  <a href="#-roadmap">Roadmap</a>
</p>

</div>

---

## The idea

Job searching shouldn't feel like a second full-time job.

Opportunities live across job boards and company career pages. Requirements are inconsistent. Resumes need careful tailoring. It is easy to lose track of applications—or to let an AI tool make claims that are not true.

**JOBPILOT AI is an open-source-minded desktop career assistant being built to bring these tasks into one focused workspace.**

It combines a Python desktop application, a local language model served by Ollama, structured candidate and application data, and evidence-aware analysis. The goal is to make career preparation faster without taking control away from the candidate.

> **The rule:** AI can analyse, organise and suggest. The candidate verifies and decides.

## ✦ What it does

The project is under active development. The status labels below distinguish implemented foundations from planned product workflows.

| Area | Current capability | Status |
|---|---|---|
| Desktop workspace | PySide6 application shell, dashboard navigation and overview page | **Implemented** |
| Candidate data | Candidate profile model and service layer | **Implemented** |
| Jobs & applications | Job CRUD/search, application records and approval-state transitions | **Implemented foundation** |
| Resume intake | PDF text extraction, page details, hyperlinks and section detection | **Implemented** |
| Resume history | Original and tailored resume version records | **Implemented foundation** |
| Resume intelligence | Local Qwen analysis with structured output and quotation-based evidence checks | **Implemented prototype** |
| GitHub discovery | Public repository discovery, metadata, language statistics and README retrieval | **Implemented** |
| Source inspection | Bounded source-file inspection with best-effort secret redaction | **Implemented prototype** |
| Project intelligence | Qwen-based project analysis with source references and evidence validation | **Implemented prototype; live output validation ongoing** |
| Job-source integrations | Connectors for job boards and company career pages | **Planned** |
| Job matching | Explainable role-to-candidate fit and eligibility checks | **Planned** |
| Resume tailoring | Job-specific draft generation with integrity checks | **Planned** |
| Application submission | Candidate-reviewed, explicitly approved workflows | **Planned** |
| Career reports | Application insights and scheduled briefings | **Planned** |

### The intended career workflow

1. **Discover** — collect opportunities from supported sources.
2. **Understand** — extract skills, responsibilities and eligibility criteria.
3. **Compare** — explain where a candidate profile aligns and where it does not.
4. **Prepare** — suggest a tailored resume draft using verified information.
5. **Review** — inspect every claim and application detail.
6. **Approve** — proceed only after explicit candidate approval.
7. **Track** — maintain application history and useful progress summaries.

## 🧠 Evidence before confidence

JOBPILOT AI is designed to avoid the most dangerous shortcut in AI-assisted career tools: making a resume or project sound impressive by inventing details.

- Resume facts are paired with supporting quotations from the source resume.
- GitHub project claims are checked against inspected repository files.
- README statements are treated as documentation claims, not proof that code implements a feature.
- Missing or uncertain information should be reported as unknown—not guessed.
- Evidence matching confirms that a quotation exists; it does **not** guarantee that the interpretation is semantically correct. Human review remains necessary.

**No fabricated experience, skills, dates, certifications, ownership claims or performance metrics.**

## 🏗️ Architecture

```mermaid
flowchart TD
    UI["PySide6 Desktop UI"] --> CORE["Application & Service Layer"]
    CORE --> DB["SQLAlchemy + SQLite"]
    CORE --> RES["Resume Pipeline"]
    CORE --> GH["GitHub Intelligence"]
    CORE --> JOBS["Jobs & Applications"]
    RES --> PDF["PDF Parser"]
    RES --> RAI["Resume Analyzer"]
    GH --> DISC["GitHub REST API"]
    GH --> INSPECT["Bounded Source Inspector"]
    GH --> GAI["Project Analyzer"]
    RAI --> OLLAMA["Ollama Runtime"]
    GAI --> OLLAMA
    OLLAMA --> MODEL["Qwen3:4B"]
    JOBS --> REVIEW["Human Review & Approval"]
```

### Technology stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Core application and orchestration |
| PySide6 | Native desktop interface |
| SQLAlchemy | Database models and service persistence |
| SQLite | Local application database |
| Ollama + Qwen3:4B | Local language-model inference |
| HTTPX | HTTP and GitHub API communication |
| Pydantic | Structured AI output validation |
| pypdf | PDF text and link extraction |
| pytest | Automated tests |

## 🔒 Local-first by design

- **Local inference:** the configured Ollama model runs on the user's machine.
- **Local records:** candidate profiles, resume metadata, jobs and application history are stored locally.
- **No paid AI API dependency:** the core AI workflow is designed around local inference.
- **Network use is explicit:** GitHub discovery and future job-source integrations require internet access.
- **Human control:** analysis does not authorise an application submission.
- **Bounded inspection:** repository source inspection limits the number and size of files it reads.
- **Best-effort redaction:** secret detection reduces accidental exposure but is not a guarantee. Never inspect untrusted repositories with credentials or secrets in scope.

Local-first does not mean offline-only. Any connected feature should document what external service it contacts and what data it sends.

## ⚙️ Get started

### Requirements

- Windows 10/11
- Python 3.12
- Git
- [Ollama](https://ollama.com/download)

The project has been developed on a Windows machine with 16 GB RAM and an NVIDIA RTX 3050 (4 GB VRAM). Model performance varies with available memory, context size and other running applications.

### 1. Clone the repository

```powershell
git clone https://github.com/Drjaickal/JOBPILOT-AI.git
cd JOBPILOT-AI
```

### 2. Create and activate the virtual environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation for this terminal session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Start Ollama and pull the model

```powershell
ollama pull qwen3:4b
```

Ollama normally runs as a background service on Windows. If it is not running, start it in a separate terminal:

```powershell
ollama serve
```

### 5. Launch JOBPILOT AI

From the repository root, with `.venv` activated:

```powershell
$env:PYTHONPATH = "$PWD\src"
python -m jobpilot.main
```

The local Ollama endpoint defaults to:

```text
http://127.0.0.1:11434
```

### Run the tests

```powershell
$env:PYTHONPATH = "$PWD\src"
python -m pytest -v
```

The development test suite has reached **80 passing tests** in a local run. Test coverage and live-model validation continue to evolve; a passing unit test does not mean every planned workflow is production-ready.

## 🗂️ Project layout

```text
JOBPILOT-AI/
├── config/
├── data/                         # Local database and development data
├── logs/
├── reports/
├── src/
│   └── jobpilot/
│       ├── ai/
│       │   └── ollama_client.py
│       ├── database/
│       │   ├── models.py
│       │   ├── connection.py
│       │   └── init_db.py
│       ├── desktop/
│       │   ├── dashboard.py
│       │   ├── overview_page.py
│       │   ├── profile_page.py
│       │   └── window.py
│       ├── intelligence/
│       │   └── resume_analyzer.py
│       └── services/
│           ├── application_service.py
│           ├── candidate_service.py
│           ├── dashboard_service.py
│           ├── github_project_analyzer.py
│           ├── github_project_service.py
│           ├── github_service.py
│           ├── github_source_inspector.py
│           ├── job_service.py
│           ├── resume_parser.py
│           └── resume_service.py
├── tests / test_*.py
├── requirements.txt
└── README.md
```

## 🧭 Roadmap

- [x] Python project and virtual environment
- [x] Local Ollama client and Qwen3:4B integration
- [x] PySide6 desktop shell, dashboard and navigation
- [x] SQLAlchemy models and SQLite initialization
- [x] Candidate, job, application and dashboard service foundations
- [x] Resume PDF parsing, section detection and hyperlink extraction
- [x] Resume version registration and history
- [x] Evidence-aware resume analysis prototype
- [x] GitHub repository discovery API
- [x] Bounded GitHub source inspection and best-effort secret redaction
- [x] Evidence-grounded GitHub project analysis prototype
- [ ] Validate and harden live local-model project analysis
- [ ] Complete candidate profile workflow in the desktop UI
- [ ] Add supported job-source connectors
- [ ] Build explainable job matching and eligibility checks
- [ ] Generate and validate tailored resume PDFs
- [ ] Add human-approved application workflow
- [ ] Add career reports and optional email integrations
- [ ] Package, document and security-harden the desktop release

## 🤝 Contributing

Issues, ideas and pull requests are welcome. For substantial changes, open an issue first so the scope and approach can be discussed.

When contributing AI workflows, include tests for schema validation, evidence handling, failure cases and factuality safeguards.

## 📄 License

No open-source license has been selected yet. Until a license is added, the repository remains **all rights reserved**. Public availability does not grant permission to reuse, modify or redistribute the code.

---

<div align="center">

### Built with care by Avijit Acharya

[![GitHub](https://img.shields.io/badge/GitHub-Drjaickal-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Drjaickal)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Avijit_Acharya-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/avijit-acharya-532a76209/)

*Make the job search more focused. Keep the candidate in control.*

</div>
