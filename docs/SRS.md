# Software Requirements Specification (SRS)
## Prism 2.0 — Personalized Research Paper Analysis, Bank & Project Management Platform

| Attribute | Details |
| :--- | :--- |
| **Document ID** | `PRISM-SRS-2.0` |
| **Version** | `2.0.0` (Baseline Draft) |
| **Date** | `2026-12-05` |
| **Standard Compliance** | ISO/IEC/IEEE 29148:2018 |
| **Baseline Codebase** | Prism 2.0 (`Next.js 14` / `FastAPI` / `PostgreSQL 16 + pgvector` / `Redis 7`) |
| **Deployment Scope** | Application & Logical Architecture Only *(Infrastructure & Deployment planned separately)* |

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Overall Description](#2-overall-description)
3. [System Architectural Diagrams](#3-system-architectural-diagrams)
4. [Functional Requirements](#4-functional-requirements)
5. [External Interface Requirements & API Surface](#5-external-interface-requirements--api-surface)
6. [Non-Functional Requirements](#6-non-functional-requirements)
7. [Requirements Traceability Matrix (RTM)](#7-requirements-traceability-matrix-rtm)
8. [Open Decisions & Separately Planned Scope](#8-open-decisions--separately-planned-scope)

---

## 1. Introduction

### 1.1 Purpose
This Software Requirements Specification (SRS) defines the functional, non-functional, data, interface, and logical architectural requirements to evolve the **Prism 2.0** academic paper analysis platform. The **flagship core feature** of Prism 2.0 is to analyze any uploaded research paper and synthesize **one comprehensive, easy-to-understand Comprehension Document condensed strictly into 4 to 5 sections**, calibrated to the reader's academic and technical background. Building around this centerpiece, the specification unifies six core user-centric capabilities:

1. **US-1 *(Flagship Core Feature)***: Upload a research paper, parse its underlying structure, and synthesize **a single comprehensive, understandable Comprehension Document containing strictly 4 to 5 sections** that explains the paper's context clearly to the user (with PDF deduplication, OCR fallback, and optional arXiv/DOI import).
2. **US-2**: Browse a structured personal Research Paper Bank organized by **Topic → Year** folders (e.g., clicking `Computer Vision` → `2026` displays all Computer Vision papers placed in `2026`).
3. **US-3**: Secure user authentication and interactive background onboarding (e.g., Undergraduate vs. PhD) that calibrates the 4–5 section Comprehension Document and AI outputs to the user's background.
4. **US-4**: Zotero-style reference-based **Research Projects** (sub-collections, tags, reading status, and BibTeX/RIS export) referencing papers without duplicating files or analyses.
5. **US-5**: Strict **user-only ownership** of the Research Paper Bank folder structure—zero AI/system involvement in creating, naming, or auto-sorting folders.
6. **US-6**: Structured academic **Paper Notes** backed by built-in templates, selectable presets, a custom template builder, Markdown + KaTeX rendering, section anchoring, and optional project scoping.

### 1.2 Scope

#### 1.2.1 In-Scope
- **Evolved Prism 2.0 Capabilities**:
  - **Flagship 4–5 Section Comprehension Document Generation**: Layout-aware **Docling** document conversion (structured Markdown/JSON, TableFormer tables, formula enrichment, conditional OCR, and filtered cropped figure extraction) feeding a **Multimodal LLM with configurable Thinking Mode (`On/Off`)** to synthesize **one cohesive, readable Comprehension Document strictly bounded to 4–5 sections** (`4 <= section_count <= 5`) tailored to the user's background, with inline extracted figures, KaTeX math, and Markdown/PDF export.
  - **Authentication & Tenant Isolation**: Upgrading existing authentication (`backend/app/api/routes/auth.py`) from stateless random tokens to cryptographic JWT access tokens + rotating `HttpOnly` refresh tokens, Argon2id/bcrypt password hashing, optional OAuth 2.0 (Google/GitHub), email verification/reset, rate limiting, and per-user data isolation across all endpoints.
  - **User Background Profiling & Adaptive AI**: Interactive onboarding questionnaire capturing academic level, domain familiarity, math comfort, and explanation style; dynamic prompt calibration for the Multimodal 4–5 Section Document Synthesizer and complementary agents with `(paper_id, profile_hash)` caching.
  - **Paper Ingestion, Docling Conversion & Parallel Indexing**: PDF upload (up to 50 MB) with `%PDF-` magic-byte validation, per-user SHA-256 deduplication, optional arXiv/DOI URL import, Docling conversion (text + filtered key figure images + conditional OCR), decoupled/parallel `pgvector` chunk embeddings, and asynchronous job progress tracking.
  - **Personal Research Paper Bank**: Private per-user two-level hierarchy (**Topic Folder → Year Subfolder → Papers**) created and maintained exclusively by the user.
  - **Zotero-Style Research Projects**: Reference-based project workspaces linking papers many-to-many from the Paper Bank, nested sub-collections, tags, reading statuses, priority ratings, and BibTeX/RIS export.
  - **Structured Notes Engine**: Default 7-section academic note template, built-in presets, custom template builder, Markdown + KaTeX editor with auto-save, section-level anchoring, project scoping, and Markdown/PDF export.
  - **Existing Prism 2.0 Core Features Retained**: Mathematical equation breakdown & SymPy/Matplotlib visualizations (`MathAgent`), related works & research gap inference (`RelatedWorksAgent`), and output validation (`ValidationAgent`).

#### 1.2.2 Out-of-Scope (Planned Separately)
- **Production Deployment & Infrastructure Topology**: Cloud provider selection, Kubernetes/container orchestration, load balancing, CDN, multi-region replication, SLA uptime tiers, and CI/CD pipelines are intentionally excluded and will be planned in a dedicated Infrastructure/Deployment Specification.
- **Multi-User Collaboration**: Shared team folders, real-time collaborative note editing, and role-based project sharing (Owner/Editor/Viewer) are deferred to a future release.
- **External Browser Clipper / Mobile Native Apps**: Deferred beyond v2.0.

### 1.3 Definitions, Acronyms, and Abbreviations

| Term | Definition |
| :--- | :--- |
| **Comprehension Document (4–5 Sections)** | The flagship user-facing deliverable synthesized from a parsed paper into **strictly 4 to 5 cohesive, background-adapted sections**, enabling the user to grasp the paper's full context without wading through 15–25+ raw PDF sections. |
| **Docling** | Open-source document conversion engine providing layout-aware academic PDF parsing, TableFormer table extraction, formula enrichment, conditional OCR, and cropped figure image extraction. |
| **Thinking Mode (Configurable Reasoning)** | Toggleable LLM reasoning budget (`OFF`, `LOW`, `MEDIUM`, `HIGH`) enabled for complex 4–5 section, diagram, and mathematical synthesis and disabled for lightweight metadata or formatting tasks. |
| **Paper Bank** | Each user's canonical, private, manually structured archive of uploaded/imported papers organized strictly into `Topic → Year` folders. |
| **Research Project** | A Zotero-style thematic workspace containing references (links) to papers in the Paper Bank, sub-collections, tags, reading statuses, and project-scoped notes. |
| **Profile Hash (`profile_hash`)** | A deterministic SHA-256 digest of a user's explanation-affecting background attributes (`academic_level`, `domain_familiarity`, `math_comfort_level`, `preferred_explanation_style`), used as a cache key for AI outputs. |
| **Zero System Involvement** | The strict architectural invariant (US-5) forbidding automated folder creation, AI topic classification, or automatic paper-to-folder routing in the Paper Bank. |
| **OCR** | Optical Character Recognition applied conditionally by Docling when PDF pages lack selectable embedded text layers. |
| **JWT** | JSON Web Token (RFC 7519) used for short-lived stateless API bearer authentication. |
| **pgvector** | PostgreSQL extension enabling vector similarity search over `PaperChunk` embeddings. |
| **BibTeX / RIS** | Standard bibliographic citation interchange formats (`.bib`, `.ris`) supported by Zotero, LaTeX, and Mendeley. |
| **KaTeX** | Fast client-side LaTeX math typesetting library used in Prism 2.0's frontend. |

### 1.4 Baseline Architecture Summary (Current Prism 2.0 Codebase)
This SRS builds directly on the existing workspace implementation:
- **API Layer (`backend/app/api/routes/`)**: Currently exposes `auth.py`, `papers.py`, `jobs.py`, and `results.py` under `/api/v1`. *Gap addressed*: `papers.py`, `jobs.py`, and `results.py` currently lack authenticated `user_id` tenant scoping; `auth.py` issues unpersisted `secrets.token_urlsafe(32)` tokens without JWT/refresh rotation.
- **Domain & Database Models (`backend/app/database/models/models.py`)**: Defines `User`, `Paper`, `PaperSection`, `PaperChunk`, `Equation`, `Figure`, `Citation`, `RelatedPaper`, `AnalysisJob`, `AnalysisResult`, `AgentRun`, and `Visualization`. *Gap addressed*: Missing `UserBackgroundProfile`, `RefreshToken`, `OAuthAccount`, `BankFolder`, `ResearchProject`, `ProjectCollection`, `ProjectPaper`, `Tag`, `NoteTemplate`, and `PaperNote`; `AnalysisResult` lacks `profile_hash` keying, and `Figure` lacks `image_path`/filtering metadata.
- **Pipeline & Multi-Agent Engine (`backend/app/workers/pipeline/`)**: `PaperAnalysisPipeline` currently runs a legacy PyMuPDF (`fitz`) + regex `ParsingStage`, `ChunkingStage`, `EmbeddingStage`, `MultiAgentAnalysisStage` (`SectionOverviewAgent`, `MathAgent`, `RelatedWorksAgent`, `ValidationAgent`), `VisualizationRenderingStage`, and `PersistenceStage`. *Evolution*: Replace legacy PyMuPDF + regex extraction with a **Docling multimodal parsing & figure-filtering stage** feeding a unified **Multimodal LLM** interface (supporting cloud APIs and local Ollama backends with configurable thinking on/off), while decoupling `pgvector` indexing to run in parallel.
- **Security Utilities (`backend/app/core/security.py`)**: Provides filename sanitization, `%PDF` magic-byte checks, and PBKDF2 password hashing. *Gap addressed*: Upgrade password hashing to Argon2id (with backward-compatible PBKDF2 migration verification) and add JWT/OAuth2 security middleware.
- **Frontend (`frontend/app/`)**: Next.js 14 App Router with `(main)/dashboard`, `(main)/papers/[id]/{summary,intuition,citations,future}`, `login`, `register`, and `UploadPaperModal`. *Gap addressed*: Add Onboarding Wizard, Paper Bank `Topic → Year` Explorer, Research Projects Workspace, and Structured Note Editor.

---

## 2. Overall Description

### 2.1 Product Perspective
Prism 2.0 evolves from a raw paper analyzer into a **personal end-to-end research operating system** centered around one flagship capability and three supporting pillars:
1. **Flagship 4–5 Section Comprehension Engine *(Core Value Proposition)***: Automatically analyzes any dense academic paper and distills it into **one comprehensive, plain-language Comprehension Document with strictly 4 to 5 sections**, calibrated to the user's academic background.
2. **Identity & Cognitive Calibration**: Secure workspace with background profiling so every section of the Comprehension Document speaks the user's language.
3. **Manual Archival Paper Bank**: A clean, predictable `Topic → Year` repository where the researcher retains 100% control over taxonomy.
4. **Synthesis & Reference Tooling**: Zotero-style non-duplicating Research Projects and structured Markdown/KaTeX Note Templates.

### 2.2 User Classes and Characteristics

| User Class | Typical Characteristics | Primary System Calibration |
| :--- | :--- | :--- |
| **Undergraduate Student** | Learning foundational domain vocabulary; prefers intuitive analogies, step-by-step definitions, and gentle math unpacking. | High jargon expansion, conceptual analogies, intuitive equation walkthroughs, foundational takeaways. |
| **Master's / Graduate Student** | Familiar with core field concepts; seeks methodological clarity, experimental baselines, and thesis-relevant synthesis. | Balanced technical rigor, clear methodology steps, benchmark comparisons, structured literature notes. |
| **PhD Candidate** | Deep domain specialist; focuses on mathematical proofs, subtle assumptions, research gaps, and citation lineage. | Full mathematical formalism, minimal hand-holding on standard terms, emphasis on limitations and novel deltas. |
| **Industry / Academic Researcher** | Time-constrained; needs rapid signal extraction, reproducibility details, and fast BibTeX/RIS project curation. | Concise executive takeaways, dataset/metric focus, architecture deltas, fast project tagging & export. |
| **Self-Learner / Cross-Domain Practitioner** | Strong in an adjacent field (e.g., software engineering) entering a new field (e.g., NLP); variable math comfort. | Cross-domain analogies, explicit symbol-to-code intuition, customizable math comfort depth. |

### 2.3 Operating Environment & Technology Stack
- **Frontend**: Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS, Framer Motion, KaTeX.
- **Backend**: FastAPI (Async Python 3.11+), Async SQLAlchemy 2.x, Pydantic v2.
- **Database & Vector Store**: PostgreSQL 16 with `pgvector` extension.
- **Cache & Messaging**: Redis 7 (session/refresh revocation lists, rate-limiting counters, analysis progress pub/sub, background job queue, profile-tier cache).
- **Document & Math Processing**: **Docling** (layout detection, TableFormer tables, formula enrichment, conditional OCR, cropped figure image extraction), Pillow (image filtering & downscaling), SymPy, Matplotlib.
- **AI Orchestration & Multimodal Inference**: Provider-agnostic Multimodal LLM layer (`ILLMProvider`) supporting **Cloud Multimodal APIs** (`google-genai` / Gemini, OpenAI, Anthropic), **Local Open-Weight Multimodal Backends** via **Ollama / vLLM** (e.g., `qwen3.5:9b`, `gemma4:e4b`, `gemma4:12b`, `gemma4:26b` MoE), and deterministic `MockLLMProvider`, with configurable **Thinking Mode (`off | low | medium | high`)**.
- **Storage Abstraction**: `FileStorageService` interface supporting local filesystem or object storage backends without coupling business logic to infrastructure.

### 2.4 Design and Implementation Constraints
1. **OOP & SOLID Architecture**: All new backend modules must adhere to the established Repository (`BaseRepository`), Service (`IPaperService`, etc.), Pipeline Stage (`IPipelineStage`), and Provider abstractions in `backend/app/`.
2. **Zero System Involvement in Paper Bank Folders**: No LLM agent, background job, or heuristic rule may create, rename, move, or suggest-by-auto-inserting folders in a user's Paper Bank.
3. **Single Source of Truth for Papers**: Linking a paper into multiple Research Projects must create database references (`ProjectPaper`) only—never duplicate PDF binaries, chunks, embeddings, or analysis records.
4. **Deployment Agnosticism**: Requirements must avoid hardcoding cloud vendor specifics or deployment topologies, keeping infrastructure modular and separately plannable.
5. **Multimodal Token & Memory Budget Guardrails**: Extracted Docling images must be filtered and downscaled before LLM submission; workers must reuse a single pre-loaded `DocumentConverter` instance, avoid Docling + local LLM VRAM overlap, and cap local KV-cache context (`num_ctx`) cleanly.

### 2.5 Assumptions and Dependencies
- Users have modern evergreen web browsers supporting ES2022, Fetch/SSE, and CSS Grid/Flexbox for KaTeX and interactive workspaces.
- Configured LLM and Embedding providers are reachable via valid API keys (or `mock` mode is active for offline/test environments).
- Optional arXiv, CrossRef/DOI, and Semantic Scholar external APIs may experience rate limits or downtime; ingestion must degrade gracefully when external enrichment is unavailable.

---

## 3. System Architectural Diagrams

### 3.1 High-Level Logical System Architecture

```mermaid
flowchart TB
    subgraph ClientLayer["Client Layer - Next.js 14 App Router"]
        UI_Auth["Auth & Onboarding Wizard"]
        UI_Bank["Paper Bank Explorer - Topic and Year"]
        UI_Projects["Research Projects Workspace - Zotero Model"]
        UI_Reader["Flagship 4-5 Section Comprehension Reader, Math & Citations"]
        UI_Notes["Structured Note Editor - Markdown + KaTeX"]
    end

    subgraph APILayer["Application & API Layer - FastAPI Async"]
        MW_Auth["JWT, Refresh Rotation & Tenant Guard Middleware"]
        MW_Rate["Rate Limiter & Request Validation"]
        R_Auth["/auth & /profile Routers"]
        R_Bank["/bank Manual Folder Router"]
        R_Papers["/papers, /jobs & /results Routers"]
        R_Projects["/projects & /tags Routers"]
        R_Notes["/notes & /note-templates Routers"]
        SvcLayer["Domain Services & Repository Layer"]
    end

    subgraph AsyncLayer["Async Processing & Multimodal AI Layer"]
        Queue["Redis Task Queue & Worker Pool"]
        Pipeline["PaperAnalysisPipeline"]
        Stage1["1. Validation, SHA-256 Dedup & arXiv/DOI Fetch"]
        Stage2["2. Docling Parser - Markdown, Tables, Formulas, OCR & Cropped Figures"]
        Stage3["3. Figure Filter & Downscaler - Max 1024px, Top 8-12 Key Figures"]
        Stage4["4. Profile-Aware Multimodal LLM - Thinking On/Off - 4-5 Section Synthesizer"]
        Agents["Comprehension Synthesizer + Math/Diagram Explainer + ValidationAgent"]
        Stage5["5. Persistence, Figure Linking & Profile-Hash Cache"]
        Stage6["6. Parallel Async SmartChunker & pgvector Embeddings"]
    end

    subgraph DataLayer["Data & Storage Layer"]
        PG["PostgreSQL 16 + pgvector"]
        Redis["Redis 7 - Cache, Revocation, PubSub"]
        FileStore["Abstract FileStorageService - PDFs, Cropped Figures & Graphs"]
    end

    subgraph External["External Providers & APIs"]
        LLM["Multimodal LLMs - Cloud Gemini/OpenAI/Anthropic or Local Ollama"]
        OAuth["OAuth 2.0 IdPs - Google, GitHub"]
        Academic["Academic APIs - arXiv, CrossRef DOI, Semantic Scholar"]
    end

    ClientLayer --> MW_Auth
    MW_Auth --> MW_Rate
    MW_Rate --> R_Auth & R_Bank & R_Papers & R_Projects & R_Notes
    R_Auth & R_Bank & R_Papers & R_Projects & R_Notes --> SvcLayer

    SvcLayer --> PG
    SvcLayer --> Redis
    SvcLayer --> FileStore
    SvcLayer --> Queue
    R_Auth -.-> OAuth
    SvcLayer -.-> Academic

    Queue --> Pipeline
    Pipeline --> Stage1 --> Stage2 --> Stage3 --> Stage4 --> Stage5
    Stage2 --> Stage6 --> PG
    Stage2 --> FileStore
    Stage4 <--> Agents
    Agents <--> LLM
    Stage5 --> FileStore
    Stage5 --> PG
    Stage5 --> Redis
```

### 3.2 End-to-End Ingestion & Background-Adapted Analysis Sequence

```mermaid
sequenceDiagram
    actor User
    participant FE as Next.js Frontend
    participant API as FastAPI + Tenant Guard
    participant Store as FileStorageService
    participant DB as PostgreSQL + pgvector
    participant Q as Redis Queue / PubSub
    participant Worker as Pipeline Worker
    participant AI as Multimodal LLM - Thinking On/Off

    User->>FE: Authenticate & complete Onboarding Profile
    FE->>API: POST /api/v1/profile/onboarding
    API->>DB: Save UserBackgroundProfile + compute profile_hash
    API-->>FE: 200 OK (profile saved)

    User->>FE: Select manual folder "Computer Vision / 2026" & upload PDF
    FE->>API: POST /api/v1/papers/upload (folder_id, file)
    API->>API: Validate JWT, folder ownership, MIME & %PDF- magic bytes
    API->>API: Compute content_sha256 & check per-user duplicates
    alt Duplicate paper exists for user
        API-->>FE: 409 Conflict (existing paper_id & option to open/link)
    else New paper
        API->>Store: Persist sanitized PDF binary
        API->>DB: Create Paper (folder_id) & AnalysisJob (QUEUED)
        API->>Q: Enqueue job_id
        API-->>FE: 201 Created (job_id, paper_id)
    end

    FE->>API: GET /api/v1/jobs/{job_id}/events (SSE / Poll)
    Q->>Worker: Dequeue job_id
    Worker->>DB: Load Paper + UserBackgroundProfile (profile_hash)
    Worker->>Worker: Parse PDF via Docling (Markdown, tables, formulas, conditional OCR, cropped figures)
    Worker->>Store: Persist filtered & downscaled key figure images (max 1024px)
    Worker->>DB: Persist PaperSection, Figure (image_path), Equation, Citation
    Worker->>Q: Publish progress (MULTIMODAL_SYNTHESIS, 55%)
    Worker->>AI: Send Docling Markdown + filtered key figures + profile (Thinking ON)
    AI-->>Worker: Validated 4-5 Section Comprehension Document + figure refs + confidence
    Worker->>DB: Persist AnalysisResult (comprehension_document, section_count 4..5, thinking_mode)
    Worker->>DB: Update AnalysisJob (COMPLETED, 100%) & run parallel pgvector chunk indexing
    Worker->>Q: Publish completion event
    Q-->>FE: Stream COMPLETED event
    FE->>API: GET /api/v1/results/{paper_id}
    API-->>FE: Return Flagship 4-5 Section Comprehension Document, inline figures & citations
```

### 3.3 Logical Data Model (Entity-Relationship Diagram)

```mermaid
erDiagram
    USER ||--|| USER_BACKGROUND_PROFILE : "has"
    USER ||--o{ REFRESH_TOKEN : "owns"
    USER ||--o{ OAUTH_ACCOUNT : "links"
    USER ||--o{ BANK_FOLDER : "manually creates"
    USER ||--o{ PAPER : "owns"
    USER ||--o{ RESEARCH_PROJECT : "owns"
    USER ||--o{ TAG : "defines"
    USER ||--o{ NOTE_TEMPLATE : "customizes"
    USER ||--o{ PAPER_NOTE : "authors"

    BANK_FOLDER ||--o{ BANK_FOLDER : "TOPIC contains YEAR"
    BANK_FOLDER ||--o{ PAPER : "organizes"

    PAPER ||--o{ PAPER_SECTION : "parsed into"
    PAPER_SECTION ||--o{ PAPER_SECTION : "parent of"
    PAPER ||--o{ PAPER_CHUNK : "chunked into"
    PAPER_SECTION ||--o{ PAPER_CHUNK : "contains"
    PAPER ||--o{ EQUATION : "contains"
    PAPER ||--o{ FIGURE : "contains"
    PAPER ||--o{ CITATION : "references"
    PAPER ||--o{ ANALYSIS_JOB : "processed by"
    PAPER ||--o{ ANALYSIS_RESULT : "yields per profile"
    PAPER ||--o{ VISUALIZATION : "renders"
    PAPER ||--o{ PROJECT_PAPER : "linked to projects"
    PAPER ||--o{ PAPER_NOTE : "annotated by"

    RESEARCH_PROJECT ||--o{ PROJECT_COLLECTION : "contains"
    PROJECT_COLLECTION ||--o{ PROJECT_COLLECTION : "nested under"
    RESEARCH_PROJECT ||--o{ PROJECT_PAPER : "includes"
    PROJECT_COLLECTION ||--o{ PROJECT_PAPER : "groups"
    PROJECT_PAPER ||--o{ PROJECT_PAPER_TAG : "tagged with"
    TAG ||--o{ PROJECT_PAPER_TAG : "applied via"

    NOTE_TEMPLATE ||--o{ PAPER_NOTE : "structures"
    PAPER_SECTION ||--o{ PAPER_NOTE : "optionally anchors"
    RESEARCH_PROJECT ||--o{ PAPER_NOTE : "optionally scopes"

    USER {
        uuid id PK
        string email UK
        string name
        string hashed_password
        boolean email_verified
        int failed_login_attempts
        datetime locked_until
        datetime created_at
    }
    USER_BACKGROUND_PROFILE {
        uuid id PK
        uuid user_id FK
        string academic_level
        string domain_familiarity
        string math_comfort_level
        string preferred_explanation_style
        string affiliation
        string primary_field
        string profile_hash
        boolean onboarding_completed
        datetime updated_at
    }
    BANK_FOLDER {
        uuid id PK
        uuid user_id FK
        uuid parent_id FK
        string folder_type "TOPIC or YEAR"
        string name
        string normalized_name
        datetime created_at
    }
    PAPER {
        uuid id PK
        uuid user_id FK
        uuid folder_id FK
        string title
        jsonb authors
        text abstract
        string file_path
        string content_sha256
        int file_size_bytes
        int page_count
        int publication_year
        string doi
        string venue
        string source_type "UPLOAD, ARXIV, DOI"
        boolean ocr_applied
        datetime created_at
    }
    FIGURE {
        uuid id PK
        uuid paper_id FK
        string figure_number
        text caption
        string image_path
        int width_px
        int height_px
        boolean sent_to_llm
        int page_number
        string figure_type "figure or table"
    }
    ANALYSIS_RESULT {
        uuid id PK
        uuid paper_id FK
        string profile_hash
        jsonb profile_snapshot
        int section_count "Strictly 4 to 5"
        string thinking_mode "OFF, LOW, MEDIUM, HIGH"
        string model_used
        jsonb comprehension_document
        jsonb section_overview
        jsonb math_visuals
        jsonb related_research
        jsonb validation_status
        datetime created_at
    }
    RESEARCH_PROJECT {
        uuid id PK
        uuid user_id FK
        string title
        text description
        text research_question
        boolean is_archived
        datetime created_at
        datetime updated_at
    }
    PROJECT_COLLECTION {
        uuid id PK
        uuid project_id FK
        uuid parent_collection_id FK
        string name
        int sort_order
    }
    PROJECT_PAPER {
        uuid id PK
        uuid project_id FK
        uuid paper_id FK
        uuid collection_id FK
        string reading_status "TO_READ, READING, READ, KEY_REF"
        string priority "LOW, MEDIUM, HIGH"
        datetime added_at
    }
    NOTE_TEMPLATE {
        uuid id PK
        uuid user_id FK
        string name
        boolean is_system_preset
        int version
        jsonb fields_schema
        datetime created_at
    }
    PAPER_NOTE {
        uuid id PK
        uuid user_id FK
        uuid paper_id FK
        uuid template_id FK
        uuid section_id FK
        uuid project_id FK
        int template_version
        jsonb template_snapshot
        jsonb content_json
        text rendered_markdown
        int revision
        datetime updated_at
    }
```

---

## 4. Functional Requirements

Priority Legend: **Must** (Mandatory for v2.0), **Should** (High-value core expectation), **Could** (Enhancement).

### 4.1 Module 1: Secure Authentication & User Background Onboarding *(US-3)*

| ID | Requirement | Priority | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| **FR-AUTH-01** | **Email/Password Registration & Hashing**: Users shall register with unique normalized email, full name, and password (min 10 chars, mixed character classes). Passwords shall be hashed using Argon2id (or bcrypt cost >= 12); legacy PBKDF2 hashes in `security.py` shall be transparently upgraded on next valid login. | Must | Duplicate email returns `400`; plaintext password is never logged or persisted; valid registration creates user and triggers email verification token. |
| **FR-AUTH-02** | **JWT Access + Rotating Refresh Tokens**: Login shall issue a short-lived signed JWT access token (default 15 min TTL) and an `HttpOnly`, `Secure`, `SameSite=Lax` refresh token (7–30 days TTL) persisted as a hashed record in `REFRESH_TOKEN`. | Must | Refresh endpoint rotates refresh token, invalidates prior token, and rejects reuse of already-rotated tokens (revoking the token family). |
| **FR-AUTH-03** | **Logout & Session Revocation**: Users shall log out of current or all sessions, immediately revoking active refresh tokens in PostgreSQL and blacklisting the current access token JTI in Redis until expiry. | Must | Subsequent requests with a revoked refresh or access token fail with `401 Unauthorized`. |
| **FR-AUTH-04** | **Optional OAuth 2.0 Sign-In**: Users may register/sign in via Google or GitHub OAuth 2.0 PKCE/authorization-code flow, linking `OAUTH_ACCOUNT` to their Prism user record by verified email. | Should | Successful OAuth callback issues standard JWT + HttpOnly refresh token and routes new users to Onboarding. |
| **FR-AUTH-05** | **Email Verification & Password Reset**: The system shall issue single-use, time-limited (15–60 min) signed/hashed tokens for email verification and forgot-password reset flows. | Must | Expired or reused tokens are rejected; successful reset revokes all existing refresh tokens for that account. |
| **FR-AUTH-06** | **Brute-Force Protection & Tenant Isolation**: Auth endpoints shall enforce rate limiting and progressive account lockout (e.g., 5 consecutive failures -> 15 min lock). Every non-auth API route (`/bank`, `/papers`, `/projects`, `/notes`, `/jobs`, `/results`) shall enforce `resource.user_id == current_user.id`. | Must | Cross-tenant resource ID access returns `403` or `404` (never leaking foreign data); 6th rapid failed login returns `429` / locked error. |
| **FR-PROF-01** | **Interactive Onboarding Questionnaire**: Immediately after first login/signup (when `onboarding_completed == false`), the system shall present a structured onboarding wizard asking: (1) `academic_level` (`Undergraduate`, `Master's`, `PhD`, `Researcher/Industry`, `Self-Learner`), (2) `domain_familiarity` (`Beginner`, `Intermediate`, `Expert`), (3) `math_comfort_level` (`Conceptual/Minimal Math`, `Applied Calculus & Linear Algebra`, `Formal Proofs & Derivations`), (4) `preferred_explanation_style` (`Intuitive & Analogy-Driven`, `Balanced Academic`, `Concise & Technical`), plus optional `affiliation` and `primary_field`. | Must | User completes onboarding in <= 4 steps (or skips with sensible defaults); profile persists and computes `profile_hash`. |
| **FR-PROF-02** | **Profile Editing & Historical Regeneration**: Users shall update their background profile anytime in Settings. On viewing an existing paper analyzed under an older profile, the UI shall indicate the profile mismatch and allow one-click **Regenerate / Switch Explanation** for the active profile. | Must | Switching/regenerating checks `(paper_id, profile_hash)` cache first; only runs `MultiAgentAnalysisStage` if that `profile_hash` is absent. |
| **FR-PROF-03** | **Per-Profile Result Caching**: `AnalysisResult` records shall be keyed by `(paper_id, profile_hash)` (with `profile_snapshot` stored for auditability), preventing redundant LLM invocations across matching profile updates or switches. | Must | Re-selecting a previously generated profile tier returns cached sections in <= 200 ms without invoking an LLM call. |

---

### 4.2 Module 2: Paper Ingestion & Flagship 4–5 Section Comprehension Document *(US-1)*

> [!IMPORTANT]
> **Flagship Feature**: Analyzing an uploaded research paper and synthesizing **a single comprehensive, easy-to-understand Comprehension Document containing strictly 4 to 5 sections** tailored to the user's background is the primary centerpiece capability of Prism 2.0. Internal PDF section parsing (`FR-ING-04`) serves as the grounding substrate; the user-facing output is distilled into 4–5 cohesive sections.

| ID | Requirement | Priority | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| **FR-ING-01** | **PDF Upload & Security Validation**: Users shall upload PDF files up to 50 MB (`settings.MAX_FILE_SIZE_MB`) into a selected Paper Bank folder (or `Unfiled`). The backend shall verify `Content-Type`, file size, sanitized filename, and `%PDF-` magic bytes. | Must | Files > 50 MB, non-PDF binaries, or spoofed extensions are rejected with `400 Bad Request` before storage. |
| **FR-ING-02** | **Per-User SHA-256 Deduplication**: Upon upload/import, the system shall compute `content_sha256` and check against the authenticated user's existing `Paper` records. | Must | If a matching hash exists for the same user, the system blocks duplicate parsing (`409 Conflict` with existing `paper_id`, title, and folder location) and lets the user open or link the existing paper to a Project. |
| **FR-ING-03** | **Optional arXiv & DOI Import**: Users may submit an arXiv ID/URL (e.g., `2401.xxxxx`) or DOI string/URL. The backend shall query arXiv/CrossRef metadata APIs, retrieve open-access PDFs when available, populate bibliographic fields (`title`, `authors`, `publication_year`, `venue`, `doi`), and feed the PDF into the standard ingestion pipeline. | Should | Valid open-access arXiv/DOI creates a `Paper` (`source_type = ARXIV | DOI`) and queues parsing; paywalled/missing PDFs return a clear prompt to upload the PDF manually while preserving fetched metadata. |
| **FR-ING-04** | **Docling Layout-Aware Parsing, Conditional OCR & Cropped Figure Extraction**: `ParsingStage` shall use a pre-loaded **Docling** (`DocumentConverter`) instance in the async worker to extract reading-order Markdown/JSON, internal `PaperSection` hierarchy (`level 1`/`level 2`), `TableFormer` tables, LaTeX formulas (`Equation`), `Citation` entries, and cropped `Figure` images (persisted via `FileStorageService`). Docling's built-in OCR shall trigger **only** on pages lacking selectable embedded text (`ocr_applied = true`). | Must | Multi-column, table-heavy, and scanned PDFs yield clean structured Markdown and cropped figure image files without crashing. |
| **FR-ING-05** | **Multimodal Figure Filtering & Payload Budgeting**: Before multimodal LLM inference, `FigureFilterStage` shall discard decorative/tiny images (`< 150x150 px`), prioritize captioned main-body figures and architecture/results diagrams, downscale selected images to max `1024 px` longest edge, and cap the multimodal payload at a configurable limit (default 8–12 key figures; remaining figures referenced by caption text only). | Must | A 20-page paper with 40+ raw image fragments sends <= 12 downscaled key figures (`sent_to_llm = true`) without exceeding token or VRAM limits. |
| **FR-ING-06** | **Decoupled Parallel Semantic Chunking & Vector Indexing**: `ChunkingStage` and `EmbeddingStage` shall execute decoupled/in parallel on Docling's structured Markdown to populate section-linked `PaperChunk` records and `pgvector` embeddings, without blocking delivery of the flagship 4–5 Section Comprehension Document. | Must | Every `PaperChunk` links to `paper_id` and `section_id`; semantic search operates across the Paper Bank while comprehension synthesis remains unblocked. |
| **FR-ING-07** | **Real-Time Async Job Progress**: Paper processing shall execute asynchronously via Redis queue workers, updating `AnalysisJob` stages (`UPLOADING`, `DOCLING_PARSING`, `IMAGE_FILTERING`, `MULTIMODAL_SYNTHESIS`, `VALIDATING`, `COMPLETED`, `FAILED`, with background `INDEXING`) and pushing progress updates via SSE (with polling fallback). | Must | Frontend displays live stage label and percentage (0–100%); failures capture actionable `error_message` and allow retry. |

#### 4.2.1 Flagship Feature: 4–5 Section Comprehension Document Synthesis *(US-1 Core)*

| ID | Requirement | Priority | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| **FR-COMP-01** | **Holistic Multimodal 4–5 Section Synthesis Invariant**: Regardless of the source PDF's length or raw section count (e.g., 6 to 25+ sections and appendices), the **Multimodal LLM Synthesizer** shall ingest Docling's full structured Markdown together with the filtered cropped key figures in a unified pass to synthesize **one cohesive, comprehensive, understandable document containing strictly 4 to 5 sections** (`4 <= section_count <= 5`) following the canonical comprehension blueprint:<br>1. **Big Picture & Research Problem** *(context, motivation, problem addressed, and why it matters)*<br>2. **Core Methodology & How It Works** *(plain-language explanation of the approach, system flow, and embedded key architecture figure explanations)*<br>3. **Mathematical & Technical Intuition** *(key equations, symbols, visual intuition, and terminology unpacked — included as a dedicated section for mathematically/technically dense papers to yield **5 sections**, or integrated into Section 2 for purely conceptual/survey papers to yield **4 sections**)*<br>4. **Key Findings, Evidence & Related Context** *(main experimental results, chart/table takeaways, and positioning against prior literature)*<br>5. **Limitations, Key Takeaways & Future Directions** *(author-stated limitations, practical significance, concise glossary/takeaways, and open research gaps)* | Must | Every persisted `AnalysisResult` contains `comprehension_document` with `4 <= section_count <= 5` referencing relevant `Figure` IDs; documents outside 4–5 sections are rejected before persistence. |
| **FR-COMP-02** | **User-Background Calibration & Configurable Thinking Mode**: Each of the 4–5 sections shall dynamically adapt vocabulary, analogies, jargon definitions, and math rigor to the authenticated user's `UserBackgroundProfile` (`academic_level`, `domain_familiarity`, `math_comfort_level`, `preferred_explanation_style`). Inference shall support configurable **Thinking Mode (`OFF | LOW | MEDIUM | HIGH`)**: enabled (`LOW`/`MEDIUM`) for core 4–5 section, diagram, and mathematical synthesis, and disabled (`OFF`) for lightweight tasks (metadata cleanup, citation formatting, quick rewording). | Must | For the same paper, an `Undergraduate / Beginner / Conceptual` profile yields accessible analogies and diagram walkthroughs, while a `PhD / Expert / Formal` profile yields concise technical synthesis; `AnalysisResult` logs `thinking_mode` and `model_used`. |
| **FR-COMP-03** | **Unified Document Reader & Inline Figure Rendering**: The frontend shall render the **4–5 Section Comprehension Document** as the default primary reading experience for every paper—displaying a clean 4–5 item outline navigator, continuous plain-language narrative, **inline extracted Docling figure images**, KaTeX equations, SymPy visualizations, and one-click export to Markdown (`.md`) or print-ready PDF. Deeper Math Visuals, Citation Map, and Raw Parsed Sections remain accessible as secondary tabs. | Must | Opening any completed paper defaults directly to the 4–5 Section Comprehension Document view with embedded figure images; `.md` and print-ready PDF exports preserve headings, figures, and KaTeX formulas. |
| **FR-COMP-04** | **Structural & Source-Grounding Validation Gate**: `ValidationAgent` shall programmatically enforce `4 <= section_count <= 5` (triggering automated synthesis retry if violated), verify factual grounding against Docling's parsed Markdown/`PaperChunk` evidence, compute `validation_status.confidence`, and label author-stated claims separately from AI-inferred insights. | Must | `AnalysisResult.validation_status` verifies `section_count` compliance and grounding score; low-confidence sections display explicit provenance notices. |

---

### 4.3 Module 3: Personal Research Paper Bank & Manual Folder Hierarchy *(US-2 & US-5)*

| ID | Requirement | Priority | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| **FR-BANK-01** | **Strict Two-Level Manual Taxonomy (Topic → Year)**: Each user's Paper Bank shall support a two-level folder hierarchy: Level 1 **Topic Folders** (`folder_type = TOPIC`, `parent_id = NULL`, e.g., `Computer Vision`, `NLP`) and Level 2 **Year Subfolders** (`folder_type = YEAR`, `parent_id = <topic_folder_id>`, e.g., `2026`, `2025`). | Must | System enforces `TOPIC` at root and `YEAR` strictly as child of a `TOPIC` folder; depth > 2 is rejected with `400`. |
| **FR-BANK-02** | **Zero System Involvement Invariant *(US-5)***: The system shall **never** automatically create Topic or Year folders, **never** infer or assign a paper's Topic/Year folder from PDF content or metadata, and **never** automatically rename, merge, or move folders/papers. | Must | Newly registered users start with zero Topic/Year folders; uploading a 2026 CV paper does not auto-create `Computer Vision` or `2026`. |
| **FR-BANK-03** | **Manual Folder CRUD & Validation**: Users shall create, rename, and delete their own Topic and Year folders. Folder names shall be case-insensitively unique within the same parent (`(user_id, parent_id, normalized_name)`). Year subfolder names shall match a valid 4-digit year (`1900`–`2100`). | Must | Duplicate sibling folder names return `409 Conflict`; invalid Year names (e.g., `"abc"`) return `400` with clear validation guidance. |
| **FR-BANK-04** | **Hierarchical Topic → Year Navigation *(US-2)***: Selecting a Topic folder (e.g., `Computer Vision`) shall display its Year subfolders (sorted descending by year by default) with paper counts. Clicking a Year subfolder (e.g., `2026`) shall display all and only the papers manually placed in `Computer Vision / 2026`, with title/author search and sorting within that folder. | Must | Clicking `Computer Vision` → `2026` returns `200` with exact papers whose `folder_id == <2026_folder_id>` and excludes papers from other years or topics. |
| **FR-BANK-05** | **Manual Paper Placement & Re-filing**: When uploading/importing a paper, the user explicitly chooses a `Topic → Year` folder (or places it into a manual `Unfiled` staging list if desired). Users shall manually move papers between any of their `Topic → Year` folders via menu or drag-and-drop. | Must | Moving a paper updates `paper.folder_id` atomically while preserving all existing `ProjectPaper` links, `PaperNote` records, and `AnalysisResult` caches. |
| **FR-BANK-06** | **Safe Folder Deletion**: Deleting a non-empty Topic or Year folder shall prompt the user to confirm one of: (a) Cancel, (b) Move contained papers to `Unfiled`, or (c) Permanently delete contained papers (explicitly warning how many `ProjectPaper` links and `PaperNote` records will be removed). | Must | No papers are silently orphaned or deleted without explicit confirmation choice. |

---

### 4.4 Module 4: Zotero-Style Research Projects & Reference Management *(US-4)*

| ID | Requirement | Priority | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| **FR-PROJ-01** | **Research Project CRUD**: Users shall create, view, edit, archive, and delete Research Projects (`title`, `description`, `research_question`, `is_archived`). | Must | Project list supports filtering active vs. archived projects; deleting a Project removes `ProjectPaper` links and `ProjectCollection` rows **without** deleting underlying `Paper` records from the Paper Bank. |
| **FR-PROJ-02** | **Reference-Based Paper Linking (Zotero Model)**: Papers from the user's Paper Bank shall be linked many-to-many into one or more Research Projects via `ProjectPaper` without duplicating PDF files, parsed sections, embeddings, or analysis results. | Must | Adding a single Paper Bank entry to 3 projects creates 3 `ProjectPaper` rows and 0 duplicate `Paper` rows or PDF files; unique constraint `(project_id, paper_id)` prevents duplicate links in the same project. |
| **FR-PROJ-03** | **Hierarchical Project Sub-Collections**: Within a Research Project, users shall create, rename, nest, reorder, and delete `ProjectCollection` nodes (e.g., `Baselines`, `Datasets`, `Ablation Studies`) and assign/move linked papers between sub-collections. | Should | Moving a paper between sub-collections updates `ProjectPaper.collection_id`; deleting a sub-collection moves its papers to the project root (or parent collection) without unlinking them from the project. |
| **FR-PROJ-04** | **Tags, Reading Status & Priority Tracking**: Users shall create custom color-coded `Tag` labels, apply multiple tags to any `ProjectPaper`, set per-project `reading_status` (`TO_READ`, `READING`, `READ`, `KEY_REF`), and assign `priority` (`LOW`, `MEDIUM`, `HIGH`). | Should | Project view filters papers by sub-collection, tag(s), reading status, and priority in <= 250 ms. |
| **FR-PROJ-05** | **BibTeX & RIS Citation Export**: Users shall export a single paper, multi-selected papers, a sub-collection, or an entire Research Project as downloadable `.bib` (BibTeX) or `.ris` (RIS) files generated from paper metadata (`title`, `authors`, `publication_year`, `venue`, `doi`, `url`). Users may edit bibliographic metadata manually if PDF extraction was incomplete. | Must | Exported `.bib` and `.ris` files conform to standard syntax, escape special LaTeX/RIS characters properly, and import cleanly into Zotero/JabRef. |

---

### 4.5 Module 5: Structured Paper Notes & Template Engine *(US-6)*

| ID | Requirement | Priority | Acceptance Criteria |
| :--- | :--- | :--- | :--- |
| **FR-NOTE-01** | **Default Structured Academic Note Template**: The system shall provide a built-in default structured template containing 7 labeled sections with guidance prompts: (1) *Problem Statement & Motivation*, (2) *Core Methodology*, (3) *Key Findings & Contributions*, (4) *Datasets, Benchmarks & Metrics*, (5) *Limitations & Weaknesses*, (6) *Personal Takeaways*, and (7) *Future Work / Follow-Up Ideas*. | Must | Opening the Notes panel on any paper offers one-click creation using the default 7-section structured template. |
| **FR-NOTE-02** | **Selectable Built-In Presets**: In addition to the default template, the system shall ship selectable read-only system presets: *Literature Review Matrix*, *Critical Appraisal*, and *Cornell Research Notes*. | Should | Users can preview and select any preset when creating a new note on a paper. |
| **FR-NOTE-03** | **Custom Template Builder & Schema Versioning**: Users shall create, edit, duplicate, and delete custom `NoteTemplate` definitions composed of ordered fields (`field_id`, `label`, `helper_prompt`, `field_type`: `markdown | bullet_list | rating | key_value`, `required`). Existing notes store `template_version` and `template_snapshot` so later edits to a template never break historical notes. | Should | Modifying or deleting a custom template leaves all previously created `PaperNote` records fully readable and editable against their stored `template_snapshot`. |
| **FR-NOTE-04** | **Markdown + KaTeX Editor & Auto-Save**: Structured note fields shall support GitHub-flavored Markdown and inline/block LaTeX math (`$...$`, `$$...$$`) rendered with KaTeX, with debounced auto-save (1.5 s), optimistic revision checking (`revision`), and clear `Saving... / Saved / Conflict` status indicators. | Must | Typing and navigating away after auto-save preserves all structured field entries; concurrent edits in two tabs trigger conflict resolution instead of silent overwrite. |
| **FR-NOTE-05** | **Section-Level Anchoring & Optional Project Scoping**: Users shall attach notes at the paper level (`section_id = NULL`) or anchor a note to a specific parsed `PaperSection` (`section_id`), and optionally scope a note to a `ResearchProject` (`project_id`) or keep it global to the paper across all projects. | Must | Viewing a paper inside Project A displays global paper notes plus Project A-scoped notes; clicking a section-anchored note highlights/scrolls to the target section. |
| **FR-NOTE-06** | **Full-Text Search & Export**: Users shall search across their structured notes (scoped by Paper, Topic/Year folder, or Research Project) and export individual paper notes or compiled project notes to Markdown (`.md`) or print-formatted PDF. | Should | Search returns matching notes with highlighted snippet and direct link to paper/section; `.md` export preserves template headings and LaTeX blocks. |

---

## 5. External Interface Requirements & API Surface

### 5.1 User Interface Requirements
1. **Auth & Onboarding Flow**: Clean login/signup/OAuth view transitioning first-time users into a 4-step Onboarding Wizard (`Academic Level`, `Domain Familiarity`, `Math Comfort`, `Explanation Style`) with progress indicator and skip option.
2. **Unified Workspace Shell**: Persistent left navigation switching between **Paper Bank** (`Topic → Year` manual tree + `Unfiled`), **Research Projects** (Zotero-style project/sub-collection tree + tag filters), and **Profile/Templates Settings**.
3. **Flagship Paper Reader & Analysis Workspace**: Split-pane layout featuring:
   - *Primary Left/Center Pane (Default View)*: The **4–5 Section Comprehension Document**—displaying a crisp 4–5 section jump outline, continuous plain-language narrative calibrated to the user's background, inline KaTeX equations and visuals, and one-click `.md`/PDF export—plus secondary tabs for deep Math Intuition Visuals, Related Works & Citation Map, and Raw Parsed Sections.
   - *Right Collapsible Drawer*: Structured Note Editor with template selector, section anchor badge, project scope selector, Markdown/KaTeX live preview, and export button.

### 5.2 REST API Contract Summary (`/api/v1`)

| Domain | Endpoint | Method | Status | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **Auth** | `/auth/signup`, `/auth/login` | `POST` | Upgrade | Argon2id registration & JWT + HttpOnly refresh login |
| **Auth** | `/auth/refresh`, `/auth/logout` | `POST` | New | Refresh token rotation & Redis session revocation |
| **Auth** | `/auth/verify-email`, `/auth/forgot-password`, `/auth/reset-password` | `POST` | New | Email verification & secure password reset |
| **Auth** | `/auth/oauth/{provider}`, `/auth/oauth/{provider}/callback` | `GET` | New | Google / GitHub OAuth 2.0 authentication |
| **Profile** | `/profile/onboarding`, `/profile/background` | `POST`, `GET`, `PUT` | New | Save/retrieve/update `UserBackgroundProfile` & `profile_hash` |
| **Paper Bank** | `/bank/folders` | `GET`, `POST` | New | List user's `Topic → Year` tree; manually create Topic or Year folder |
| **Paper Bank** | `/bank/folders/{folder_id}` | `PATCH`, `DELETE` | New | Rename or safely delete manual folder (with move-to-unfiled/cascade mode) |
| **Paper Bank** | `/bank/folders/{folder_id}/papers` | `GET` | New | List papers inside a specific Year subfolder (or Topic summary) |
| **Papers** | `/papers/upload`, `/papers/import` | `POST` | Upgrade / New | Upload PDF (with `folder_id` & SHA-256 dedup) or import via arXiv/DOI |
| **Papers** | `/papers`, `/papers/{paper_id}` | `GET`, `PATCH`, `DELETE` | Upgrade | Tenant-scoped listing, metadata editing, and deletion |
| **Papers** | `/papers/{paper_id}/move` | `PATCH` | New | Manually move paper to another `Year` folder or `Unfiled` |
| **Papers** | `/papers/{paper_id}/sections`, `/papers/{paper_id}/citations` | `GET` | New / Upgrade | Retrieve parsed `PaperSection` tree and `Citation` list |
| **Jobs & Results** | `/jobs/{job_id}`, `/jobs/{job_id}/events` | `GET` | Upgrade / New | Job status polling & Server-Sent Events (SSE) progress stream |
| **Jobs & Results** | `/results/{paper_id}`, `/results/{paper_id}/regenerate` | `GET`, `POST` | Upgrade / New | Fetch cached profile-keyed 4–5 Section Comprehension Document + visuals; regenerate for active profile |
| **Jobs & Results** | `/results/{paper_id}/export` | `GET` | New | Export the 4–5 Section Comprehension Document as Markdown (`format=md`) or print-ready PDF (`format=pdf`) |
| **Projects** | `/projects`, `/projects/{project_id}` | `GET`, `POST`, `PATCH`, `DELETE` | New | Research Project CRUD (does not delete Bank papers) |
| **Projects** | `/projects/{project_id}/collections` | `GET`, `POST`, `PATCH`, `DELETE` | New | Nested Zotero-style sub-collection management |
| **Projects** | `/projects/{project_id}/papers` | `GET`, `POST`, `PATCH`, `DELETE` | New | Link Bank papers, update status/priority/collection/tags, unlink |
| **Projects** | `/projects/{project_id}/export` | `GET` | New | Export selected/all project papers as `.bib` (`bibtex`) or `.ris` (`ris`) |
| **Tags** | `/tags`, `/tags/{tag_id}` | `GET`, `POST`, `PATCH`, `DELETE` | New | Manage user's custom color-coded project tags |
| **Notes** | `/note-templates`, `/note-templates/{template_id}` | `GET`, `POST`, `PATCH`, `DELETE` | New | List presets + manage user custom note templates |
| **Notes** | `/papers/{paper_id}/notes`, `/notes/{note_id}`, `/notes/{note_id}/export` | `GET`, `POST`, `PATCH`, `DELETE` | New | Structured note CRUD (section/project scoped) & Markdown/PDF export |

---

## 6. Non-Functional Requirements

> [!NOTE]
> **Deployment Boundary**: Hosting infrastructure, container orchestration, scaling topology, and cloud vendor choices will be specified in a separate Deployment Architecture plan. All non-functional requirements below govern application-level behavior, security, quality, and data design independent of deployment target.

### 6.1 Performance & Efficiency

| ID | Requirement | Target Metric |
| :--- | :--- | :--- |
| **NFR-PERF-01** | Standard authenticated CRUD endpoints (Auth refresh, Bank folder tree, Project paper lists, Note auto-save) | **p95 <= 250 ms** under nominal load (excluding external LLM/API calls) |
| **NFR-PERF-02** | PDF upload intake (MIME, `%PDF-` magic-byte check, SHA-256 hash, enqueue) | **<= 2.0 s** for files up to 50 MB |
| **NFR-PERF-03** | End-to-end **Docling** conversion (using pre-loaded worker `DocumentConverter` singleton) + **Multimodal LLM** 4–5 section synthesis for a standard 15-page text PDF *(with `pgvector` indexing decoupled in parallel)* | **p90 <= 75 s** with Thinking ON (cloud or GPU-accelerated local); conditional OCR pages **<= 120 s** |
| **NFR-PERF-04** | Cached profile-tier retrieval (`AnalysisResult` hit for `(paper_id, profile_hash)`) | **<= 200 ms** |
| **NFR-PERF-05** | `pgvector` semantic chunk similarity retrieval (top-10 chunks per paper/project) | **p95 <= 150 ms** |
| **NFR-PERF-06** | **Local Inference Memory Efficiency**: When configured for local Ollama multimodal models (e.g., `qwen3.5:9b`, `gemma4:e4b`, `gemma4:26b` MoE), workers shall prevent concurrent Docling + LLM VRAM contention (running Docling on CPU or releasing GPU memory before LLM call), cap local `num_ctx` cleanly (16K–32K), and support Flash Attention + quantized KV cache (`q8_0`). | Fits reliably within **8–12 GB VRAM** (`qwen3.5:9b` / `gemma4:e4b`) or **16–24 GB VRAM** (`gemma4:26b`) without OOM |

### 6.2 Security & Data Protection

| ID | Requirement | Target Metric / Standard |
| :--- | :--- | :--- |
| **NFR-SEC-01** | **Password Storage**: Passwords hashed exclusively with Argon2id (memory >= 64 MiB, iterations >= 3) or bcrypt (cost >= 12); zero plaintext persistence or logging. | OWASP Password Storage Cheat Sheet |
| **NFR-SEC-02** | **Token Hygiene**: Access JWTs <= 15 min TTL; Refresh tokens opaque >= 256-bit random values stored SHA-256 hashed in DB and delivered via `HttpOnly`, `Secure`, `SameSite=Lax` cookies. | RFC 7519 / OWASP Session Mgmt |
| **NFR-SEC-03** | **Strict Tenant Isolation**: Every query and object storage read enforces `user_id == authenticated_user.id` at the repository/service boundary to eliminate IDOR/BOLA vulnerabilities. | 0 cross-tenant data leaks in security test suite |
| **NFR-SEC-04** | **Upload Hardening**: Validate `%PDF-` header, enforce 50 MB max payload, sanitize filenames, store with UUID prefixes outside web roots, and never execute embedded PDF JavaScript. | 100% rejection of malformed/oversized payloads |
| **NFR-SEC-05** | **Prompt-Injection Defense**: Parsed PDF text, titles, and user note inputs shall be strictly delimited as untrusted data blocks separate from system instructions in LLM prompts; rendered Markdown/KaTeX/SVG outputs shall be sanitized against XSS. | OWASP Top 10 & LLM Top 10 (LLM01 / XSS) |
| **NFR-SEC-06** | **Transport & At-Rest Protection**: Application contracts require TLS 1.3 in transit and AES-256 encryption at rest for stored PDFs, database volumes, and secrets. | Industry cryptographic baseline |

### 6.3 Reliability, Fault Tolerance & Data Integrity

| ID | Requirement | Target Metric / Standard |
| :--- | :--- | :--- |
| **NFR-REL-01** | **Idempotent & Retryable Pipeline**: Each `PaperAnalysisPipeline` stage must be idempotent; transient LLM or external API errors (HTTP 429/5xx) retry with exponential backoff (up to 3 attempts) before transitioning `AnalysisJob` to `FAILED`. | Zero orphaned half-written `AnalysisResult` rows |
| **NFR-REL-02** | **Graceful Degradation**: If optional enrichment (Semantic Scholar, CrossRef, or SymPy plot rendering) fails, core section parsing and plain-language explanations must still complete and be flagged with partial-status notices. | Core US-1 comprehension completes independently of optional enrichments |
| **NFR-REL-03** | **Transactional Integrity**: Folder moves, folder deletions, paper deduplication, and Project unlinking execute inside ACID database transactions (`AsyncSession`). | 0 broken foreign keys or silent paper losses |
| **NFR-REL-04** | **Optimistic Concurrency on Notes**: `PaperNote` updates check `revision` numbers to prevent silent overwrites during concurrent editing sessions. | 100% conflict detection on stale revisions |

### 6.4 Usability & Accessibility

| ID | Requirement | Target Metric / Standard |
| :--- | :--- | :--- |
| **NFR-USA-01** | **Accessibility**: Core UI flows (Login, Onboarding, Paper Bank Tree, Paper Reader, Structured Note Editor) shall comply with WCAG 2.1 Level AA (semantic landmarks, ARIA tree roles, keyboard navigation, >= 4.5:1 contrast). | WCAG 2.1 AA audit pass |
| **NFR-USA-02** | **Fast Onboarding**: First-time users shall complete the background onboarding questionnaire in <= 2 minutes (max 4 concise screens) with sensible defaults if skipped. | Median completion <= 90 s |
| **NFR-USA-03** | **Responsive Layout & Math Clarity**: Desktop-first (>= 1024 px) split-pane reader collapsing cleanly on tablet viewports (>= 768 px); all LaTeX equations and note math formulas render crisply via KaTeX without horizontal layout breakage. | 0 overlapping panes at >= 768 px |

### 6.5 Maintainability, Extensibility & Observability

| ID | Requirement | Target Metric / Standard |
| :--- | :--- | :--- |
| **NFR-MNT-01** | **Modular OOP & Provider Abstraction**: Business logic shall remain decoupled from specific LLM vendors (`ILLMProvider` supporting cloud multimodal APIs such as `google-genai`/OpenAI/Anthropic as well as local Ollama/vLLM backends with configurable `LLM_THINKING_MODE`), embedding models (`IEmbeddingProvider`), Docling parser adapters, and storage backends (`IFileStorageService`) via dependency injection. | Switching between cloud APIs, local Ollama models, or `mock` mode requires configuration changes only |
| **NFR-MNT-02** | **Telemetry & Structured Logging**: Backend logs emit structured JSON with request/job correlation IDs; `AgentRun` records model name, thinking mode, input/output tokens, latency, retries, and error logs per LLM execution. | 100% of LLM calls traced in `AgentRun` |
| **NFR-MNT-03** | **Automated Test Coverage**: Backend domain services, repositories, tenant isolation guards, and pipeline stages shall maintain >= 80% automated unit/integration test coverage via `pytest`. | >= 80% coverage on `backend/app/services` & `repositories` |

### 6.6 AI Quality, Grounding & Governance

| ID | Requirement | Target Metric / Standard |
| :--- | :--- | :--- |
| **NFR-AI-01** | **Source Grounding**: All 4–5 sections of the Comprehension Document must be grounded strictly in Docling's parsed Markdown, cropped `Figure` inputs, and `PaperChunk` text; `ValidationAgent` flags ungrounded claims. | Explicit grounding citation/confidence per run |
| **NFR-AI-02** | **Distinction of Fact vs. Inference**: UI and exported comprehension documents must clearly separate author-stated findings/limitations from AI-inferred research gaps or hypotheses. | Visual badge separation in Paper Reader |
| **NFR-AI-03** | **Data Privacy in LLM Calls**: Cloud provider integrations must be configured with zero-data-retention / opt-out-of-training flags where supported; local Ollama execution guarantees 100% on-premise data privacy. | Zero external training reuse of private user PDFs |
| **NFR-AI-04** | **4–5 Section Structural Determinism**: 100% of persisted `AnalysisResult.comprehension_document` outputs must pass native structured schema enforcement (`response_schema`) + `ValidationAgent` verification guaranteeing `4 <= section_count <= 5`, balanced narrative readability, and calibration to the active `UserBackgroundProfile`. | 0 persisted documents with < 4 or > 5 sections |

### 6.7 Privacy & Data Portability

| ID | Requirement | Target Metric / Standard |
| :--- | :--- | :--- |
| **NFR-COMP-01** | **Full Data Portability & Right to Erasure**: Users shall export their bibliographic library (BibTeX/RIS) and structured notes (Markdown/PDF), and delete their account with full cascade erasure of DB records, stored PDFs, cropped figures, generated visualizations, and Redis tokens. | Complete erasure verified across DB + Storage + Redis |

---

## 7. Requirements Traceability Matrix (RTM)

| User Story | Summary | Functional Requirements | Core Data Entities | Primary API Endpoints | Verification Method |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **US-1 *(Flagship)*** | Upload research paper, parse via Docling (text + figures), analyze with Multimodal LLM (thinking on/off), and synthesize a comprehensive document strictly distilled into 4–5 sections | `FR-ING-01` .. `FR-ING-07`, `FR-COMP-01` .. `FR-COMP-04` | `PAPER`, `PAPER_SECTION`, `PAPER_CHUNK`, `EQUATION`, `FIGURE`, `CITATION`, `ANALYSIS_JOB`, `ANALYSIS_RESULT`, `AGENT_RUN` | `POST /papers/upload`, `POST /papers/import`, `GET /papers/{id}/sections`, `GET /jobs/{id}/events`, `GET /results/{id}`, `GET /results/{id}/export` | Integration & E2E tests asserting Docling figure filtering, `4 <= section_count <= 5` across short & 25+ section papers, thinking on/off mode, conditional OCR, SHA-256 dedup, and `.md`/PDF export |
| **US-2** | Structure papers into Topic → Year folders; clicking Year (e.g., 2026) displays matching papers | `FR-BANK-01`, `FR-BANK-03`, `FR-BANK-04`, `FR-BANK-05`, `FR-BANK-06` | `BANK_FOLDER`, `PAPER` | `GET/POST /bank/folders`, `PATCH/DELETE /bank/folders/{id}`, `GET /bank/folders/{id}/papers`, `PATCH /papers/{id}/move` | Integration & UI E2E tests (`Computer Vision -> 2026` filter accuracy, safe delete) |
| **US-3** | Secure login + onboarding questions to adapt system output to user background | `FR-AUTH-01` .. `FR-AUTH-06`, `FR-PROF-01` .. `FR-PROF-03` | `USER`, `USER_BACKGROUND_PROFILE`, `REFRESH_TOKEN`, `OAUTH_ACCOUNT`, `ANALYSIS_RESULT` | `/auth/*`, `/profile/onboarding`, `/profile/background`, `POST /results/{id}/regenerate` | Security audit (JWT/refresh rotation, lockout, IDOR tests) & E2E profile adaptation diff check |
| **US-4** | Zotero-style Research Projects: create projects and add research papers without duplication | `FR-PROJ-01` .. `FR-PROJ-05` | `RESEARCH_PROJECT`, `PROJECT_COLLECTION`, `PROJECT_PAPER`, `TAG`, `PROJECT_PAPER_TAG` | `/projects/*`, `/projects/{id}/collections`, `/projects/{id}/papers`, `/projects/{id}/export`, `/tags` | Integration & E2E tests (many-to-many linking, 0 duplicate PDFs, valid `.bib`/`.ris` export) |
| **US-5** | Collected paper bank folders created strictly by user with zero system involvement | `FR-BANK-01`, `FR-BANK-02`, `FR-BANK-03`, `FR-BANK-05` | `BANK_FOLDER`, `PAPER` | `POST /bank/folders`, `POST /papers/upload` | Negative & invariant tests confirming no auto-created folders or AI auto-filing |
| **US-6** | Attach structured template notes to a research paper | `FR-NOTE-01` .. `FR-NOTE-06` | `NOTE_TEMPLATE`, `PAPER_NOTE`, `PAPER_SECTION`, `RESEARCH_PROJECT` | `/note-templates/*`, `/papers/{id}/notes`, `/notes/{id}`, `/notes/{id}/export` | Unit, integration & E2E tests (7-section template, custom builder versioning, KaTeX, auto-save conflict, MD/PDF export) |

---

## 8. Open Decisions & Separately Planned Scope

1. **Deployment & Infrastructure Architecture *(Planned Separately)***: Selection of hosting environment (self-hosted Docker vs. cloud-managed services), horizontal worker autoscaling, managed PostgreSQL/`pgvector` and Redis topologies, S3-compatible object storage provider, monitoring/alerting stack, and availability SLAs.
2. **Collaboration & Sharing *(Future Release)***: Shared Research Projects, multi-user annotations, and RBAC (`Owner`, `Editor`, `Viewer`).
3. **Browser Extension / Reference Manager Sync *(Future Release)***: One-click browser PDF clipper and bidirectional Zotero API sync.
4. **Local vs. Cloud Multimodal Model Sizing & Thinking Budget Tuning *(Benchmarking Decision)***: Benchmarking local memory-efficient Ollama models (`qwen3.5:9b`, `gemma4:e4b`, `gemma4:12b`, `gemma4:26b` MoE) vs. cloud Gemini API (`google-genai`) across figure density, thinking budget (`OFF` vs. `LOW`/`MEDIUM`), and end-to-end latency.
