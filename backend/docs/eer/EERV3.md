# Prism 2.0 — EER Diagram EERV3

- **Version**: `EERV3`
- **Previous Version**: `EERV2.md`
- **Feature / Change**: Full ORM Schema Reconciliation — Sync missing ORM columns (`user_background_profiles`, `paper_chunks`, `equations`, `citations`, `related_papers`), `user_background_profiles.user_id` unique key (`FK,UK`), exact optional (`|o--o{`) relationship cardinalities, and composite constraint/cascade reference across all 25 SQLAlchemy tables.
- **Date**: `2026-12-13`
- **Affected Files**: `backend/app/database/models/models.py`, `backend/app/database/models/auth_models.py`, `backend/app/database/models/bank_models.py`, `backend/app/database/models/project_models.py`, `backend/app/database/models/note_models.py`, `backend/app/main.py`, `backend/AGENTS.md`

## Color Legend

| Color / Style | Meaning | Version |
| :--- | :--- | :--- |
| Neutral Slate (`#F8FAFC`) | Unchanged baseline entities | Baseline |
| Emerald Green (`#D1FAE5`) | Entities added or modified in Token Usage & RPM feature | EERV1 |
| Cerulean Blue (`#DBEAFE`) | Entities added or modified in User API Keys (BYOK) feature | EERV2 |
| Amber Gold (`#FEF3C7`) | Entities updated in Full ORM Schema Reconciliation | EERV3 |

## Schema Delta Summary (EERV3)

| Change Type | Entity / Table | Column / Relationship | Details |
| :--- | :--- | :--- | :--- |
| `MODIFIED TABLE` | `user_background_profiles` | `user_id` (`FK,UK`), `affiliation`, `primary_field` | Synced `affiliation` and `primary_field` nullable columns from `auth_models.py` and marked `user_id` as `FK,UK` (`unique=True`, 1:1 with `users`) |
| `MODIFIED TABLE` | `paper_chunks` | `start_char_idx`, `end_char_idx`, `metadata_info` | Synced character offset indices (`int`, default `0`) and chunk metadata JSON column (`json`, default `{}`) from `models.py` |
| `MODIFIED TABLE` | `equations` | `surrounding_context` | Synced nullable `text` column `surrounding_context` from `models.py` |
| `MODIFIED TABLE` | `citations` | `citation_context` | Synced nullable `text` column `citation_context` (in-paper citing sentence) from `models.py` and additive migration in `main.py` |
| `MODIFIED TABLE` | `related_papers` | `abstract`, `venue`, `url` | Synced bibliographic metadata columns (`abstract`, `venue`, `url`) from `models.py` |
| `REFINED CARDINALITIES` | Multiple optional FKs | `\|o--o{` on nullable parent FKs | Distinguished mandatory parent FKs (`\|\|--o{`) from nullable/optional FKs (`\|o--o{`) such as `bank_folders.parent_id`, `papers.folder_id`, `note_templates.user_id`, `paper_notes.(template_id, section_id, project_id)`, `visualizations.equation_id`, and `agent_runs.(user_id, paper_id, job_id)` |

## EER Diagram

```mermaid
erDiagram
    classDef baseline fill:#F8FAFC,stroke:#64748B,stroke-width:1px,color:#0F172A
    classDef v1_change fill:#D1FAE5,stroke:#059669,stroke-width:2.5px,color:#064E3B
    classDef v2_change fill:#DBEAFE,stroke:#2563EB,stroke-width:2.5px,color:#1E3A8A
    classDef v3_change fill:#FEF3C7,stroke:#D97706,stroke-width:2.5px,color:#78350F

    USERS {
        string id PK
        string email UK
        string name
        string hashed_password
        string affiliation
        string primary_field
        boolean newsletter_subscribed
        boolean email_verified
        int failed_login_attempts
        datetime locked_until
        datetime created_at
    }

    USER_BACKGROUND_PROFILES {
        string id PK
        string user_id FK,UK "EERV3: MODIFIED (unique 1:1 FK)"
        string academic_level
        string domain_familiarity
        string math_comfort_level
        string preferred_explanation_style
        string affiliation "EERV3: ADDED"
        string primary_field "EERV3: ADDED"
        string profile_hash
        boolean onboarding_completed
        datetime updated_at
    }

    REFRESH_TOKENS {
        string id PK
        string user_id FK
        string token_hash UK
        string family_id
        datetime expires_at
        boolean revoked
        datetime created_at
    }

    OAUTH_ACCOUNTS {
        string id PK
        string user_id FK
        string provider
        string provider_user_id
        datetime created_at
    }

    ONE_TIME_TOKENS {
        string id PK
        string user_id FK
        string purpose
        string token_hash UK
        datetime expires_at
        boolean used
        datetime created_at
    }

    USER_API_KEYS {
        string id PK "EERV2: ADDED"
        string user_id FK "EERV2: ADDED"
        string provider "EERV2: ADDED"
        string encrypted_api_key "EERV2: ADDED"
        string key_hint "EERV2: ADDED"
        string model_name "EERV2: ADDED"
        string fast_model_name "EERV2: ADDED"
        boolean is_active "EERV2: ADDED"
        string validation_status "EERV2: ADDED"
        datetime last_validated_at "EERV2: ADDED"
        datetime created_at "EERV2: ADDED"
        datetime updated_at "EERV2: ADDED"
    }

    BANK_FOLDERS {
        string id PK
        string user_id FK
        string parent_id FK
        string folder_type
        string name
        string normalized_name
        datetime created_at
    }

    PAPERS {
        string id PK
        string user_id FK
        string folder_id FK
        string title
        json authors
        text abstract
        string file_path
        string content_sha256
        int file_size_bytes
        int page_count
        string doi
        int publication_year
        string venue
        string source_type
        string source_url
        boolean ocr_applied
        datetime created_at
    }

    PAPER_SECTIONS {
        string id PK
        string paper_id FK
        string parent_section_id FK
        string section_number
        string title
        int level
        int order_index
        int start_page
        int end_page
        text raw_content
    }

    PAPER_CHUNKS {
        string id PK
        string paper_id FK
        string section_id FK
        int chunk_index
        text content
        int token_count
        int start_char_idx "EERV3: ADDED"
        int end_char_idx "EERV3: ADDED"
        json embedding
        json metadata_info "EERV3: ADDED"
    }

    EQUATIONS {
        string id PK
        string paper_id FK
        string section_id FK
        string equation_number
        text raw_text
        text latex
        int page_number
        text surrounding_context "EERV3: ADDED"
    }

    FIGURES {
        string id PK
        string paper_id FK
        string figure_number
        text caption
        string image_path
        int width_px
        int height_px
        boolean sent_to_llm
        int page_number
        string figure_type
    }

    CITATIONS {
        string id PK
        string paper_id FK
        string citation_key
        string title
        json authors
        int year
        string venue
        string doi
        string url
        text citation_context "EERV3: ADDED"
        text raw_reference
    }

    RELATED_PAPERS {
        string id PK
        string paper_id FK
        string title
        json authors
        int year
        text abstract "EERV3: ADDED"
        string venue "EERV3: ADDED"
        int citation_count
        string url "EERV3: ADDED"
        string relationship_type
    }

    ANALYSIS_JOBS {
        string id PK
        string paper_id FK
        string status
        string current_step
        float progress_percentage
        text error_message
        datetime started_at
        datetime completed_at
    }

    ANALYSIS_RESULTS {
        string id PK
        string paper_id FK
        string profile_hash
        json profile_snapshot
        int section_count
        string thinking_mode
        string model_used
        json comprehension_document
        json section_overview
        json math_visuals
        json related_research
        json validation_status
        datetime created_at
    }

    AGENT_RUNS {
        string id PK
        string user_id FK "EERV1: ADDED"
        string job_id FK "EERV1: MODIFIED (SET NULL)"
        string paper_id FK "EERV1: MODIFIED (SET NULL)"
        string agent_name
        string model_name
        string thinking_mode
        int input_tokens
        int output_tokens
        float latency_seconds
        string status
        text error_log
        int retry_count
        datetime created_at
    }

    VISUALIZATIONS {
        string id PK
        string paper_id FK
        string equation_id FK
        string title
        string vis_type
        boolean is_conceptual
        json spec
        string image_url
        text svg_content
        datetime created_at
    }

    RESEARCH_PROJECTS {
        string id PK
        string user_id FK
        string title
        text description
        text research_question
        boolean is_archived
        datetime created_at
        datetime updated_at
    }

    PROJECT_COLLECTIONS {
        string id PK
        string project_id FK
        string parent_collection_id FK
        string name
        int sort_order
    }

    PROJECT_PAPERS {
        string id PK
        string project_id FK
        string paper_id FK
        string collection_id FK
        string reading_status
        string priority
        datetime added_at
    }

    TAGS {
        string id PK
        string user_id FK
        string name
        string normalized_name
        string color
    }

    PROJECT_PAPER_TAGS {
        string project_paper_id PK,FK
        string tag_id PK,FK
    }

    NOTE_TEMPLATES {
        string id PK
        string user_id FK
        string name
        text description
        boolean is_system_preset
        boolean is_default
        int version
        json fields_schema
        datetime created_at
        datetime updated_at
    }

    PAPER_NOTES {
        string id PK
        string user_id FK
        string paper_id FK
        string template_id FK
        string section_id FK
        string project_id FK
        string title
        int template_version
        json template_snapshot
        json content_json
        text rendered_markdown
        int revision
        datetime created_at
        datetime updated_at
    }

    USERS ||--o| USER_BACKGROUND_PROFILES : "has"
    USERS ||--o{ REFRESH_TOKENS : "issues"
    USERS ||--o{ OAUTH_ACCOUNTS : "links"
    USERS ||--o{ ONE_TIME_TOKENS : "requests"
    USERS ||--o{ USER_API_KEYS : "[EERV2] configures"
    USERS ||--o{ BANK_FOLDERS : "owns"
    USERS |o--o{ PAPERS : "uploads"
    USERS |o--o{ AGENT_RUNS : "[EERV1] consumes"
    USERS ||--o{ RESEARCH_PROJECTS : "curates"
    USERS ||--o{ TAGS : "defines"
    USERS |o--o{ NOTE_TEMPLATES : "customizes"
    USERS ||--o{ PAPER_NOTES : "authors"

    BANK_FOLDERS |o--o{ BANK_FOLDERS : "contains"
    BANK_FOLDERS |o--o{ PAPERS : "organizes"

    PAPERS ||--o{ PAPER_SECTIONS : "splits_into"
    PAPER_SECTIONS |o--o{ PAPER_SECTIONS : "nests"
    PAPERS ||--o{ PAPER_CHUNKS : "chunks"
    PAPER_SECTIONS |o--o{ PAPER_CHUNKS : "scopes"
    PAPERS ||--o{ EQUATIONS : "extracts"
    PAPER_SECTIONS |o--o{ EQUATIONS : "contains"
    PAPERS ||--o{ FIGURES : "crops"
    PAPERS ||--o{ CITATIONS : "cites"
    PAPERS ||--o{ RELATED_PAPERS : "relates_to"
    PAPERS ||--o{ ANALYSIS_JOBS : "runs"
    PAPERS ||--o{ ANALYSIS_RESULTS : "produces"
    PAPERS |o--o{ AGENT_RUNS : "[EERV1] attributes_optional"
    PAPERS ||--o{ VISUALIZATIONS : "renders"
    PAPERS ||--o{ PROJECT_PAPERS : "referenced_by"
    PAPERS ||--o{ PAPER_NOTES : "annotated_by"

    ANALYSIS_JOBS |o--o{ AGENT_RUNS : "[EERV1] tracks_optional"
    EQUATIONS |o--o{ VISUALIZATIONS : "visualized_by"

    RESEARCH_PROJECTS ||--o{ PROJECT_COLLECTIONS : "organizes"
    PROJECT_COLLECTIONS |o--o{ PROJECT_COLLECTIONS : "nests"
    RESEARCH_PROJECTS ||--o{ PROJECT_PAPERS : "contains"
    PROJECT_COLLECTIONS |o--o{ PROJECT_PAPERS : "groups"
    PROJECT_PAPERS ||--o{ PROJECT_PAPER_TAGS : "tagged_with"
    TAGS ||--o{ PROJECT_PAPER_TAGS : "applied_to"

    NOTE_TEMPLATES |o--o{ PAPER_NOTES : "schemas"
    PAPER_SECTIONS |o--o{ PAPER_NOTES : "anchors"
    RESEARCH_PROJECTS |o--o{ PAPER_NOTES : "scopes"

    class USERS baseline
    class USER_BACKGROUND_PROFILES v3_change
    class REFRESH_TOKENS baseline
    class OAUTH_ACCOUNTS baseline
    class ONE_TIME_TOKENS baseline
    class USER_API_KEYS v2_change
    class BANK_FOLDERS baseline
    class PAPERS baseline
    class PAPER_SECTIONS baseline
    class PAPER_CHUNKS v3_change
    class EQUATIONS v3_change
    class FIGURES baseline
    class CITATIONS v3_change
    class RELATED_PAPERS v3_change
    class ANALYSIS_JOBS baseline
    class ANALYSIS_RESULTS baseline
    class AGENT_RUNS v1_change
    class VISUALIZATIONS baseline
    class RESEARCH_PROJECTS baseline
    class PROJECT_COLLECTIONS baseline
    class PROJECT_PAPERS baseline
    class TAGS baseline
    class PROJECT_PAPER_TAGS baseline
    class NOTE_TEMPLATES baseline
    class PAPER_NOTES baseline
```

## Domain Grouping (25 Tables across 5 Bounded Contexts)

| Domain Context | ORM Module | Tables | Count |
| :--- | :--- | :--- | :---: |
| **Identity, Auth & BYOK Keys** | `models.py`, `auth_models.py` | `users`, `user_background_profiles`, `refresh_tokens`, `oauth_accounts`, `one_time_tokens`, `user_api_keys` | 6 |
| **Paper Bank Hierarchy** | `bank_models.py`, `models.py` | `bank_folders`, `papers` | 2 |
| **Parsed Document & AI Pipeline** | `models.py` | `paper_sections`, `paper_chunks`, `equations`, `figures`, `citations`, `related_papers`, `analysis_jobs`, `analysis_results`, `agent_runs`, `visualizations` | 10 |
| **Research Projects & Tagging** | `project_models.py` | `research_projects`, `project_collections`, `project_papers`, `tags`, `project_paper_tags` | 5 |
| **Structured Notes & Templates** | `note_models.py` | `note_templates`, `paper_notes` | 2 |

## Constraints, Indexes & Referential Integrity Rules

### Composite Unique Constraints & Key Indexes

| Table | Constraint / Index | Columns | Purpose |
| :--- | :--- | :--- | :--- |
| `users` | `ix_users_email` (Unique) | `(email)` | Globally unique login email |
| `user_background_profiles` | Unique FK + `ix_user_background_profiles_profile_hash` | `(user_id)`, `(profile_hash)` | Strict 1:1 user calibration profile + fast cache key lookup |
| `refresh_tokens` | `ix_refresh_tokens_token_hash` (Unique), `ix_refresh_tokens_family_id` | `(token_hash)`, `(family_id)` | Rotating refresh token family reuse detection |
| `oauth_accounts` | `uq_oauth_provider_uid` | `(provider, provider_user_id)` | Prevents duplicate OAuth identity links |
| `one_time_tokens` | `ix_one_time_tokens_token_hash` (Unique) | `(token_hash)` | Single-use email verification & password reset tokens |
| `user_api_keys` | `uq_user_api_key_provider` | `(user_id, provider)` | One encrypted BYOK config per provider per user |
| `bank_folders` | `uq_bank_folder_sibling` | `(user_id, parent_id, normalized_name)` | Prevents duplicate sibling folder names in `TOPIC -> YEAR` tree |
| `papers` | `ix_papers_user_id`, `ix_papers_folder_id`, `ix_papers_content_sha256` | `(user_id)`, `(folder_id)`, `(content_sha256)` | Tenant isolation, folder listing, and per-user SHA-256 deduplication |
| `analysis_results` | `ix_analysis_results_paper_id`, `ix_analysis_results_profile_hash` | `(paper_id)`, `(profile_hash)` | Profile-keyed analysis cache (`4–8` section paper-faithful summaries) |
| `agent_runs` | `ix_agent_runs_user_id`, `ix_agent_runs_paper_id` | `(user_id)`, `(paper_id)` | Persistent user-scoped token usage & rolling RPM telemetry |
| `project_papers` | `uq_project_paper` | `(project_id, paper_id)` | Single-source-of-truth paper link (no duplicate paper links per project) |
| `tags` | `uq_user_tag_name` | `(user_id, normalized_name)` | Case-insensitive unique tags per user |
| `project_paper_tags` | Composite Primary Key | `(project_paper_id, tag_id)` | Pure associative entity for M:N tagging |

### Extended ER (EER) Modeling Notes
- **Recursive Hierarchies (Self-Referential FKs)**:
  - `bank_folders.parent_id -> bank_folders.id` (`ON DELETE CASCADE`): Enforces the strictly user-managed two-level `TOPIC -> YEAR` hierarchy. Deleting a folder sets `papers.folder_id = NULL` (`ON DELETE SET NULL`) so papers safely return to Unfiled.
  - `paper_sections.parent_section_id -> paper_sections.id`: Captures major sections (`level=1`) and nested subsections (`level=2`).
  - `project_collections.parent_collection_id -> project_collections.id` (`ON DELETE CASCADE`): Supports arbitrarily nested Zotero-style sub-collections; deleting a collection detaches `project_papers.collection_id` (`ON DELETE SET NULL`).
- **Disjoint Specialization / Discriminators**:
  - `bank_folders.folder_type` discriminates `TOPIC` (root, `parent_id IS NULL`) vs. `YEAR` (child, `parent_id IS NOT NULL`).
  - `note_templates.is_system_preset` discriminates global built-in templates (`user_id IS NULL`) vs. user-owned custom templates (`user_id IS NOT NULL`).
  - `visualizations.vis_type` discriminates `function`, `probability_distribution`, `data_flow`, and `conceptual` rendered visual diagrams.
- **Telemetry Preservation (`ON DELETE SET NULL`)**:
  - `agent_runs.paper_id` and `agent_runs.job_id` use `ON DELETE SET NULL` while `agent_runs.user_id` uses `ON DELETE CASCADE`, preserving historical token usage and RPM metrics for `PlannerAgent` and `ComprehensionAgent` runs even after a paper is deleted.
