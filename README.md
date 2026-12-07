# 🚀 JOBPILOT AI

### Your Local AI-Powered Career & Job Application Assistant

\<p align="center">
&#x20; \<strong>Discover opportunities. Understand requirements. Optimize your resume. Take control of your career.\</strong>
\</p>

\<p align="center">
&#x20; \<img src="[https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white](https://img.shields.io/badge/Python-3.12-blue?logo=python\&logoColor=white)" alt="Python"/>
&#x20; \<img src="[https://img.shields.io/badge/AI-Qwen3--4B-purple](https://img.shields.io/badge/AI-Qwen3--4B-purple)" alt="Qwen3"/>
&#x20; \<img src="[https://img.shields.io/badge/Runtime-Ollama-black?logo=ollama](https://img.shields.io/badge/Runtime-Ollama-black?logo=ollama)" alt="Ollama"/>
&#x20; \<img src="[https://img.shields.io/badge/GUI-PySide6-green](https://img.shields.io/badge/GUI-PySide6-green)" alt="PySide6"/>
&#x20; \<img src="[https://img.shields.io/badge/Database-SQLite-lightgrey?logo=sqlite](https://img.shields.io/badge/Database-SQLite-lightgrey?logo=sqlite)" alt="SQLite"/>
&#x20; \<img src="[https://img.shields.io/badge/Cost-Free-brightgreen](https://img.shields.io/badge/Cost-Free-brightgreen)" alt="Free"/>
&#x20; \<img src="[https://img.shields.io/badge/Hosting-Local--Only-blue](https://img.shields.io/badge/Hosting-Local--Only-blue)" alt="Local Only"/>
\</p>

---

## 💡 What is JOBPILOT AI?

**JOBPILOT AI** is a privacy-first, locally running AI-powered job discovery and career automation platform designed to help students, fresh graduates, and software engineers discover relevant opportunities and manage their job application journey.

Finding a suitable job is not difficult because opportunities don't exist. It is difficult because opportunities are scattered across numerous job portals, eligibility requirements differ, resumes need to be tailored, and application tracking becomes increasingly time-consuming.

JOBPILOT AI aims to bring this entire workflow into one intelligent desktop application.

Powered by **Qwen3-4B through Ollama**, JOBPILOT AI is designed to operate directly on your personal computer without depending on paid AI APIs, cloud-hosted inference, or expensive infrastructure.

The goal is simple:

> Build your own personal AI career agent that discovers opportunities, understands job requirements, prepares tailored applications, and keeps you informed — while you remain in control.

## 🎯 The Problem We're Solving

Traditional job searching involves several repetitive activities:

- Searching multiple job portals every day.
- Finding opportunities matching your skills and eligibility.
- Reading lengthy job descriptions.
- Comparing requirements against your existing resume.
- Rewriting resumes for individual opportunities.
- Checking ATS-related keyword alignment.
- Tracking applications and deadlines.
- Researching salary expectations.
- Preparing for interviews based on individual job descriptions.

Doing all of this manually for 10–15 opportunities every day is exhausting.

**JOBPILOT AI aims to automate the repetitive work and make the job search process more intelligent, organized, and efficient.**

---

## ✨ Core Features

The following describes the complete project vision. Features are being implemented incrementally.

### 🔎 1. Intelligent Job Discovery

Discover relevant opportunities from supported job portals and public job listings.

Planned capabilities:

- Search Indian job opportunities.
- Discover international remote opportunities.
- Find Software Development Engineer (SDE) positions.
- Discover software engineering internships.
- Find graduate and entry-level opportunities.
- Filter by graduation year and eligibility.
- Filter by skills, technologies, location, and work mode.
- Identify duplicate job listings.
- Store discovered opportunities locally.

### 🧠 2. Local AI-Powered Job Matching

Use Qwen3-4B to understand job descriptions and compare them against the candidate's profile.

The matching engine will evaluate:

- Technical skills.
- Programming languages.
- Frameworks and technologies.
- Education requirements.
- Graduation year eligibility.
- Experience requirements.
- Relevant projects.
- Role responsibilities.
- Required and preferred qualifications.

Each opportunity will receive a job-match score with an explanation of matching and missing requirements.

*Note: Matching scores are estimates for prioritization, not guarantees of ATS results or selection.*

### 📄 3. Intelligent Resume Tailoring

Upload your original resume in PDF format.

JOBPILOT AI will analyze the job description and prepare a tailored resume version for that specific opportunity.

Planned capabilities:

- Extract resume content.
- Analyze job-specific keywords.
- Identify relevant existing experience and projects.
- Improve bullet-point relevance.
- Optimize technical skill presentation.
- Improve ATS readability.
- Generate job-specific resume versions.
- Export the tailored resume as PDF.

**Resume integrity is a core requirement.**

The system must preserve existing factual information and all original hyperlinks. It must never invent qualifications, experience, certifications, or achievements.

The original resume will remain untouched.

### 📊 4. ATS-Oriented Resume Analysis

Evaluate resume alignment against individual job descriptions.

The analysis will include:

- Keyword coverage.
- Required skill alignment.
- Missing technical keywords.
- Relevant experience alignment.
- Education and eligibility compatibility.
- Resume structure and readability.
- Improvement recommendations.

The objective is to identify opportunities for improvement rather than promise a particular ATS score.

### 🤖 5. Approval-Based Application Automation

JOBPILOT AI is designed around a human-in-the-loop application workflow.

Instead of blindly applying to every available opportunity, the agent will:

1. Discover a relevant job.
2. Extract and analyze its description.
3. Check candidate eligibility.
4. Calculate job-match scores.
5. Prepare a tailored resume.
6. Generate application information.
7. Present the complete application for review.
8. Wait for explicit user approval.
9. Proceed with the supported application workflow.
10. Record the application status.

**No application should be submitted without explicit user approval.**

The system will respect website access restrictions, supported application methods, and applicable platform terms.

### 📧 6. Gmail Integration & Daily Reports

Connect Gmail to deliver personalized career updates.

Planned email reports:

- Newly discovered opportunities.
- Job descriptions and application links.
- Company and position information.
- Resume-match summaries.
- Application approval requests.
- Application submission confirmations.
- Salary research and negotiation preparation.
- Skills to study for individual roles.
- Interview preparation recommendations.

The objective is to provide a useful daily career briefing rather than overwhelming the user with notifications.

### 💰 7. Salary Research & Negotiation Assistant

For relevant opportunities, the system will help research available compensation information.

Planned capabilities:

- Identify published salary ranges.
- Research comparable positions.
- Summarize compensation information.
- Prepare negotiation talking points.
- Suggest questions to ask recruiters.
- Highlight missing compensation information.

Recommendations will distinguish verified salary information from estimates.

### 📚 8. Personalized Learning Recommendations

Every job opportunity can become a learning opportunity.

Based on the job description and candidate profile, JOBPILOT AI will identify:

- Skills already demonstrated.
- Required skills that need improvement.
- Technologies worth prioritizing.
- Relevant DSA topics.
- System design preparation requirements.
- Potential interview questions.
- A role-specific preparation roadmap.

The goal is to help candidates prepare strategically instead of studying every technology without direction.

---

## 🏗️ System Architecture

JOBPILOT AI follows a modular, local-first architecture.

```mermaid
flowchart TD
    A[PySide6 Desktop Application] --> B[Agent Controller]
    B --> C[Job Discovery Engine]
    B --> D[Local AI Engine]
    B --> E[Resume Engine]
    B --> F[Application Manager]

    C --> G[Supported Job Sources]
    G --> H[Job Normalization]
    H --> I[Duplicate Detection]

    D --> J[Ollama]
    J --> K[Qwen3-4B]

    I --> L[Job Matching]
    E --> M[PDF Resume Analysis]
    L --> N[Candidate Profile Matching]
    M --> N

    N --> O[Human Approval]
    O --> F

    F --> P[Application Tracking]
    F --> Q[Gmail Notifications]

    P --> R[SQLite Database]
    Q --> S[Daily Career Reports]
```

### Architectural Components

| Component            | Responsibility                     |
| -------------------- | ---------------------------------- |
| Desktop Interface    | Application controls and dashboard |
| Agent Controller     | Coordinates background tasks       |
| Job Discovery Engine | Retrieves supported job listings   |
| AI Engine            | Local reasoning and job analysis   |
| Matching Engine      | Candidate-job compatibility        |
| Resume Engine        | PDF extraction and tailoring       |
| Application Manager  | Approval and application tracking  |
| Email Service        | Gmail notifications                |
| Database Layer       | Persistent local storage           |

---

## 🛠️ Technology Stack

| Technology       | Purpose                     |
| ---------------- | --------------------------- |
| Python 3.12      | Core application            |
| PySide6          | Desktop GUI                 |
| Ollama           | Local LLM runtime           |
| Qwen3-4B         | Main AI model               |
| HTTPX            | API communication           |
| Pydantic         | Data validation             |
| SQLAlchemy       | Database ORM                |
| SQLite           | Local database              |
| Nomic Embed Text | Planned semantic embeddings |
| PyMuPDF          | Planned PDF extraction      |
| Gmail API        | Planned email integration   |

### Hardware Target

The initial development target is a Windows desktop with:

- NVIDIA RTX 3050 4GB VRAM.
- 16GB system RAM.
- Local Ollama installation.
- Qwen3-4B model.

The model can use GPU acceleration alongside CPU offloading when GPU memory is insufficient.

The architecture is designed to be lightweight and avoid unnecessary cloud infrastructure.

---

## 🔐 Privacy-First & Local-First Design

Privacy is one of the fundamental design principles of JOBPILOT AI.

The project aims to:

- Run AI inference locally through Ollama.
- Store candidate information locally.
- Keep original resumes on the user's computer.
- Avoid paid third-party AI APIs.
- Keep application history in a local database.
- Protect credentials using environment-based configuration.
- Require explicit approval before job applications.
- Keep sensitive files outside version control.

**Local AI inference does not automatically make every external interaction private.**

Job discovery and Gmail integration may communicate with external services when enabled. Their permissions, data handling, and authentication will be handled explicitly.

---

## 📂 Project Structure

```text
JOBPILOT-AI/
│
├── config/
│
├── data/                       # Local application data
│
├── logs/                       # Application logs
│
├── reports/                    # Generated reports
│
├── src/
│   └── jobpilot/
│       ├── __init__.py
│       │
│       ├── ai/
│       │   ├── __init__.py
│       │   └── ollama_client.py
│       │
│       ├── desktop/
│       │   ├── __init__.py
│       │   └── window.py
│       │
│       └── main.py
│
├── tests/
│
├── .gitignore
├── requirements.txt
└── README.md
```

The architecture will expand as individual modules are implemented.

---

## 🚀 Getting Started

### Prerequisites

- Windows 10/11.
- Python 3.12.
- Git.
- Ollama.
- Qwen3-4B model.

### 1. Clone the repository

```bash
git clone https://github.com/Drjaickal/JOBPILOT-AI.git

cd JOBPILOT-AI
```

### 2. Create a virtual environment

```powershell
py -3.12 -m venv .venv

.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip

python -m pip install -r requirements.txt
```

### 4. Download the local model

```powershell
ollama pull qwen3:4b
```

### 5. Start Ollama

Ollama normally runs as a background service on Windows.

If it is not already running:

```powershell
ollama serve
```

### 6. Launch JOBPILOT AI

```powershell
$env:PYTHONPATH = "$PWD\src"

python -m jobpilot.main
```

The desktop application should connect to the local Ollama server at:

```text
http://127.0.0.1:11434
```

---

## 🗺️ Development Roadmap

JOBPILOT AI is being developed incrementally.

| Phase     | Milestone                                      | Status      |
| --------- | ---------------------------------------------- | ----------- |
| Phase 1.1 | Python environment and project foundation      | ✅ Completed |
| Phase 1.2 | Local Ollama and Qwen3-4B integration          | ✅ Completed |
| Phase 1.3 | Initial PySide6 desktop interface              | ✅ Completed |
| Phase 1.4 | SQLite database foundation                     | 🔜 Next     |
| Phase 1.5 | Candidate profile management                   | Planned     |
| Phase 2   | Job discovery engine                           | Planned     |
| Phase 3   | Job matching and eligibility analysis          | Planned     |
| Phase 4   | PDF resume analysis and tailoring              | Planned     |
| Phase 5   | ATS-oriented evaluation                        | Planned     |
| Phase 6   | Human-approved application workflow            | Planned     |
| Phase 7   | Gmail integration and daily reports            | Planned     |
| Phase 8   | Salary research and learning recommendations   | Planned     |
| Phase 9   | Testing, security and performance optimization | Planned     |

---

## 🎯 Project Philosophy

JOBPILOT AI is built around five principles:

1. **Local First:** AI inference should run on the user's own hardware.
2. **Privacy First:** Personal information and resumes deserve protection.
3. **Human in Control:** The user approves applications before submission.
4. **Open Source:** Prefer free and open-source technologies.
5. **Practical AI:** Automate repetitive work while keeping decisions transparent.

This is not intended to be another chatbot that simply recommends jobs.

It is intended to become a personal AI career operating system.

---

## 👨‍💻 Developer

**Avijit Acharya**

Computer Science & Engineering Student | Software Development | AI & GenAI | RAG | Cloud & DevOps

\<p>   \<a href="[https://github.com/Drjaickal](https://github.com/Drjaickal)">     \<img src="[https://img.shields.io/badge/GitHub-Drjaickal-181717?style=for-the-badge&logo=github](https://img.shields.io/badge/GitHub-Drjaickal-181717?style=for-the-badge\&logo=github)" alt="GitHub"/>   \</a>   \<a href="[https://www.linkedin.com/in/avijit-acharya-532a76209/](https://www.linkedin.com/in/avijit-acharya-532a76209/)">     \<img src="[https://img.shields.io/badge/LinkedIn-Avijit%20Acharya-0A66C2?style=for-the-badge&logo=linkedin](https://img.shields.io/badge/LinkedIn-Avijit%20Acharya-0A66C2?style=for-the-badge\&logo=linkedin)" alt="LinkedIn"/>   \</a> \</p>

**GitHub:** [https://github.com/Drjaickal](https://github.com/Drjaickal)

**LinkedIn:** [https://www.linkedin.com/in/avijit-acharya-532a76209/](https://www.linkedin.com/in/avijit-acharya-532a76209/)

---

## 🤝 Contributions

Contributions, ideas, bug reports, and suggestions are welcome.

If you are interested in local AI, intelligent automation, job discovery, or open-source career tools, feel free to explore the project and contribute.

---

## 📜 License

License not yet selected. Licensing will be added in a future development milestone.

---

\<p align="center">
&#x20; \<strong>Built with ❤️ by Avijit Acharya\</strong>
&#x20; \<br/>
&#x20; \<em>Making job searching smarter, more private, and more accessible.\</em>
\</p>
