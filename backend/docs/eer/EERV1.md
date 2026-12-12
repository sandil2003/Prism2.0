# Prism 2.0 — EER Diagram EERV1

- **Version**: `EERV1`
- **Previous Version**: `Baseline 24-table schema`
- **Feature / Change**: Persistent User-Scoped `AgentRun` Telemetry for Token Usage & RPM Panel
- **Date**: `2026-12-12`
- **Affected Files**: `backend/app/database/models/models.py`, `backend/app/main.py`, `backend/app/repositories/paper_repository.py`

## Color Legend

| Color / Style | Meaning | Version |
| :--- | :--- | :--- |
| Neutral Slate (`#F8FAFC`) | Unchanged baseline entities | Baseline |
| Emerald Green (`#D1FAE5`) | Entities added or modified in Token Usage & RPM feature | EERV1 |

## Schema Delta Summary (EERV1)

| Change Type | Entity / Table | Column / Relationship | Details |
| :--- | :--- | :--- | :--- |
| `MODIFIED TABLE` | `agent_runs` | `user_id` (`VARCHAR`, FK → `users.id`) | `ADDED`: nullable indexed FK (`ON DELETE CASCADE`) + `User.agent_runs` relationship so token & RPM history persists across paper deletion |
| `MODIFIED TABLE` | `agent_runs` | `paper_id` (`VARCHAR`, FK → `papers.id`) | `MODIFIED`: FK delete rule changed from `CASCADE` to `SET NULL` and indexed so deleting a paper detaches rather than destroys telemetry |
| `MODIFIED TABLE` | `agent_runs` | `job_id` (`VARCHAR`, FK → `analysis_jobs.id`) | `MODIFIED`: FK delete rule changed from `CASCADE` to `SET NULL` so deleting a paper/job detaches rather than destroys telemetry |

## EER Diagram

```mermaid
erDiagram
    classDef baseline fill:#F8FAFC,stroke:#64748B,stroke-width:1px,color:#0F172A
    classDef v1_change fill:#D1FAE5,stroke:#059669,stroke-width:2.5px,color:#064E3B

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
        string user_id FK
        string academic_level
        string domain_familiarity
        string math_comfort_level
        string preferred_explanation_style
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
        json embedding
    }

    EQUATIONS {
        string id PK
        string paper_id FK
        string section_id FK
        string equation_number
        text raw_text
        text latex
        int page_number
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
        text raw_reference
    }

    RELATED_PAPERS {
        string id PK
        string paper_id FK
        string title
        json authors
        int year
        int citation_count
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
    USERS ||--o{ BANK_FOLDERS : "owns"
    USERS ||--o{ PAPERS : "uploads"
    USERS ||--o{ AGENT_RUNS : "[EERV1] consumes"
    USERS ||--o{ RESEARCH_PROJECTS : "curates"
    USERS ||--o{ TAGS : "defines"
    USERS ||--o{ NOTE_TEMPLATES : "customizes"
    USERS ||--o{ PAPER_NOTES : "authors"

    BANK_FOLDERS ||--o{ BANK_FOLDERS : "contains"
    BANK_FOLDERS ||--o{ PAPERS : "organizes"

    PAPERS ||--o{ PAPER_SECTIONS : "splits_into"
    PAPER_SECTIONS ||--o{ PAPER_SECTIONS : "nests"
    PAPERS ||--o{ PAPER_CHUNKS : "chunks"
    PAPER_SECTIONS ||--o{ PAPER_CHUNKS : "scopes"
    PAPERS ||--o{ EQUATIONS : "extracts"
    PAPER_SECTIONS ||--o{ EQUATIONS : "contains"
    PAPERS ||--o{ FIGURES : "crops"
    PAPERS ||--o{ CITATIONS : "cites"
    PAPERS ||--o{ RELATED_PAPERS : "relates_to"
    PAPERS ||--o{ ANALYSIS_JOBS : "runs"
    PAPERS ||--o{ ANALYSIS_RESULTS : "produces"
    PAPERS ||--o{ AGENT_RUNS : "[EERV1] attributes_optional"
    PAPERS ||--o{ VISUALIZATIONS : "renders"
    PAPERS ||--o{ PROJECT_PAPERS : "referenced_by"
    PAPERS ||--o{ PAPER_NOTES : "annotated_by"

    ANALYSIS_JOBS ||--o{ AGENT_RUNS : "[EERV1] tracks_optional"
    EQUATIONS ||--o{ VISUALIZATIONS : "visualized_by"

    RESEARCH_PROJECTS ||--o{ PROJECT_COLLECTIONS : "organizes"
    PROJECT_COLLECTIONS ||--o{ PROJECT_COLLECTIONS : "nests"
    RESEARCH_PROJECTS ||--o{ PROJECT_PAPERS : "contains"
    PROJECT_COLLECTIONS ||--o{ PROJECT_PAPERS : "groups"
    PROJECT_PAPERS ||--o{ PROJECT_PAPER_TAGS : "tagged_with"
    TAGS ||--o{ PROJECT_PAPER_TAGS : "applied_to"

    NOTE_TEMPLATES ||--o{ PAPER_NOTES : "schemas"
    PAPER_SECTIONS ||--o{ PAPER_NOTES : "anchors"
    RESEARCH_PROJECTS ||--o{ PAPER_NOTES : "scopes"

    class USERS baseline
    class USER_BACKGROUND_PROFILES baseline
    class REFRESH_TOKENS baseline
    class OAUTH_ACCOUNTS baseline
    class ONE_TIME_TOKENS baseline
    class BANK_FOLDERS baseline
    class PAPERS baseline
    class PAPER_SECTIONS baseline
    class PAPER_CHUNKS baseline
    class EQUATIONS baseline
    class FIGURES baseline
    class CITATIONS baseline
    class RELATED_PAPERS baseline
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
