# Prism 2.0 — AI Agents & Connected Tools Architecture

This document maps Prism 2.0's two-phase multi-agent paper analysis architecture, async job dispatch, connected parsing/research/rendering tools, deterministic validation rules, and tier-routed LLM provider pool.

## Architecture Diagram

```mermaid
flowchart TD
    subgraph INGEST["Ingestion & Dispatch Plane"]
        API_UP["POST /api/v1/papers/upload"]
        API_IMP["POST /api/v1/papers/import"]
        API_REGEN["POST /api/v1/results/{id}/regenerate"]
        API_SSE["GET /api/v1/jobs/{id}/events (SSE)"]

        EXT_ARXIV["arXiv API & PDF Fetcher (export.arxiv.org / arxiv.org/pdf)"]
        EXT_DOI["Crossref DOI Resolver (api.crossref.org)"]

        DISP["IJobDispatcher"]
        DISP_DEV["InProcessJobDispatcher (Local Dev / Tests)"]
        DISP_PROD["QStashJobDispatcher (Upstash QStash HTTP Callbacks)"]
        WORKER["PipelineWorker -> PaperAnalysisPipeline"]

        API_IMP --> EXT_ARXIV
        API_IMP --> EXT_DOI
        API_UP --> DISP
        API_IMP --> DISP
        API_REGEN --> DISP
        DISP --> DISP_DEV
        DISP --> DISP_PROD
        DISP_DEV --> WORKER
        DISP_PROD --> WORKER
    end

    subgraph PHASE1["Phase 1: Critical Path (Blocks AnalysisJob Completion)"]
        ST_PARSE["DoclingParsingStage"]
        PARSER["IDocumentParser: DoclingDocumentParser (TableFormer / Formulas / Conditional OCR) or PyMuPDFDocumentParser (fitz)"]
        EXTRACTORS["MarkdownStructureExtractor + RegexEquationExtractor + RegexCitationExtractor"]
        STORAGE["IFileStorageService (LocalDiskFileStorageService / S3FileStorageService)"]

        ST_FIG["FigureFilterStage"]
        FIG_TOOL["FigureFilterService (Pillow LANCZOS <= MAX_FIGURE_EDGE_PX, >= 150px, WebP/JPEG, top MAX_LLM_FIGURES)"]

        ST_AGENT["MultiAgentAnalysisStage"]
        ORCH_P1["OrchestratorAgent.run_phase1_comprehension"]
        PROFILE["UserBackgroundProfile -> BackgroundProfileVO (profile_hash + prompt directives)"]
        COMP_AGENT["ComprehensionAgent (BaseAgent, ModelTier.PRIMARY)"]
        VAL_AGENT["ValidationAgent (Deterministic Python, Zero LLM Calls)"]
        VAL_RULES["5 IComprehensionValidationRule Strategies: SectionStructureRule, FigureReferenceRule, SourcePageBoundsRule, LatexDelimiterRule, SourceGroundingRule"]

        ST_PERSIST["PersistenceStage"]
        DB_P1["PostgreSQL: AnalysisResult (paper_id + profile_hash), Figure, AgentRun, AnalysisJob COMPLETED"]
        CACHE_PUB["ICacheService (RedisCacheService Pub/Sub or InMemoryCacheService)"]

        WORKER --> ST_PARSE
        ST_PARSE --> PARSER
        ST_PARSE --> STORAGE
        PARSER --> EXTRACTORS
        ST_PARSE --> ST_FIG
        ST_FIG --> FIG_TOOL
        FIG_TOOL --> STORAGE
        ST_FIG --> ST_AGENT
        ST_AGENT --> ORCH_P1
        ORCH_P1 --> PROFILE
        ORCH_P1 --> COMP_AGENT
        COMP_AGENT --> VAL_AGENT
        VAL_AGENT --> VAL_RULES
        VAL_AGENT -->|"1x Retry with Feedback (not passed or confidence < 0.6)"| COMP_AGENT
        ORCH_P1 --> ST_PERSIST
        ST_PERSIST --> DB_P1
        ST_PERSIST --> CACHE_PUB
        CACHE_PUB --> API_SSE
    end

    subgraph INDEXING["Phase 2A: Parallel Vector Indexing (Isolated DB Session)"]
        ST_CHUNK["ChunkingStage -> SectionAwareSmartChunker"]
        ST_EMBED["EmbeddingStage -> EmbeddingService"]
        EMB_PROV["EmbeddingProvider (OpenAI / HuggingFace / Mock)"]
        PGVECTOR["PostgreSQL pgvector (PaperChunk)"]

        ST_PARSE -->|"Spawned after Parsing"| ST_CHUNK
        ST_CHUNK --> ST_EMBED
        ST_EMBED --> EMB_PROV
        ST_EMBED --> PGVECTOR
    end

    subgraph PHASE2["Phase 2B: Async Background Enrichment (Isolated DB Session)"]
        ORCH_P2["OrchestratorAgent.run_phase2_enrichment"]
        CTX_SEL["InMemorySectionContextSelector (top-k 'math' & 'related_works' excerpts)"]

        MATH_AGENT["MathVisualAgent (BaseAgent, ModelTier.FAST, thinking_mode=off)"]
        REL_AGENT["RelatedWorksGapsAgent (BaseAgent, ModelTier.FAST, thinking_mode=off)"]
        RESEARCH_TOOL["ResearchProvider (Semantic Scholar Graph API: api.semanticscholar.org)"]

        VAL_SEC["ValidationAgent.validate_secondary_outputs (Deterministic Checks)"]
        ST_VIS["VisualizationRenderingStage"]
        GRAPH_GEN["GraphGenerator -> VisualizationRendererFactory"]
        RENDERERS["FunctionPlotRenderer, ProbabilityDistributionRenderer, ConceptualDiagramRenderer (NumPy + Matplotlib Agg -> PNG + SVG)"]
        DB_P2["PostgreSQL: Visualization + Update AnalysisResult (math_visuals, related_research)"]

        ST_PERSIST -->|"Spawned after Phase 1 Delivery"| ORCH_P2
        ORCH_P2 --> CTX_SEL
        CTX_SEL -->|"asyncio.gather"| MATH_AGENT
        CTX_SEL -->|"asyncio.gather"| REL_AGENT
        REL_AGENT --> RESEARCH_TOOL
        MATH_AGENT --> VAL_SEC
        REL_AGENT --> VAL_SEC
        VAL_SEC --> ST_VIS
        ST_VIS --> GRAPH_GEN
        GRAPH_GEN --> RENDERERS
        ST_VIS --> STORAGE
        ST_VIS --> DB_P2
        DB_P2 -->|"ENRICHMENT_COMPLETED"| CACHE_PUB
    end

    subgraph LLM_LAYER["Shared Tier-Aware LLM Provider Layer"]
        LLM_FAC["LLMProviderFactory -> LLMProviderPool (ModelTier.PRIMARY vs ModelTier.FAST)"]
        BASE_LLM["BaseLLMProvider"]
        GEMINI["GeminiMultimodalProvider (google-genai SDK, Multimodal Images, ThinkingConfig, response_json_schema, optional AI_GATEWAY_BASE_URL)"]
        OLLAMA["OllamaMultimodalProvider (Local Ollama HTTP)"]
        LANGCHAIN["LangChainLLMProvider (OpenAI / Anthropic)"]
        MOCK_LLM["MockLLMProvider (Tests & Fallback)"]

        COMP_AGENT -->|"PRIMARY Tier"| LLM_FAC
        MATH_AGENT -->|"FAST Tier"| LLM_FAC
        REL_AGENT -->|"FAST Tier"| LLM_FAC
        LLM_FAC --> BASE_LLM
        BASE_LLM --> GEMINI
        BASE_LLM --> OLLAMA
        BASE_LLM --> LANGCHAIN
        BASE_LLM --> MOCK_LLM
    end
```

## Agent & Connected Tools Reference

| Agent | Model Tier | Connected Tools & Services | Structured Output Schema | Source File |
| :--- | :--- | :--- | :--- | :--- |
| `OrchestratorAgent` | Coordinates Phase 1 & 2 | `InMemorySectionContextSelector`, `ValidationAgent`, `AgentRun` telemetry batching | Orchestration dicts (`comprehension_document`, `math_visuals`, `related_research`) | `backend/app/agents/orchestrator/orchestrator_agent.py` |
| `ComprehensionAgent` | `ModelTier.PRIMARY` | `LLMProviderFactory`, `BackgroundProfileVO`, `FigureFilterService` (`ImagePayload[]`), capped `ParsedDocument` Markdown (`MAX_PROMPT_CHARS`) | `ComprehensionDocument` (strictly 4–5 sections) | `backend/app/agents/comprehension/comprehension_agent.py` |
| `ValidationAgent` | None (0 LLM calls) | 5 `IComprehensionValidationRule` strategies (`SectionStructureRule`, `FigureReferenceRule`, `SourcePageBoundsRule`, `LatexDelimiterRule`, `SourceGroundingRule`) | `ValidationResult` | `backend/app/agents/validator/validation_agent.py` |
| `MathVisualAgent` | `ModelTier.FAST` | `LLMProviderFactory`, `InMemorySectionContextSelector` (`topic="math"`), `RegexEquationExtractor` / Docling formulas, downstream `GraphGenerator` + `VisualizationRendererFactory` | `MathVisualOutput` (`EquationAnalysis[]`, `VisualizationSpec[]`) | `backend/app/agents/mathematics/math_agent.py` |
| `RelatedWorksGapsAgent` | `ModelTier.FAST` | `LLMProviderFactory`, `InMemorySectionContextSelector` (`topic="related_works"`), `ResearchProvider` (Semantic Scholar API), `RegexCitationExtractor` | `RelatedWorksGapsOutput` (related works, author-stated gaps, Prism-inferred gaps, future directions) | `backend/app/agents/related_works/related_works_agent.py` |
