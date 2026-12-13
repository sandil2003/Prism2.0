export interface UserRegistrationData {
  name: string;
  email: string;
  password: string;
  affiliation?: string;
  primary_field?: string;
  newsletter_subscribed?: boolean;
  turnstile_token?: string;
}

export interface UserLoginData {
  email: string;
  password: string;
  turnstile_token?: string;
}

export interface UserOut {
  id: string;
  name?: string | null;
  email: string;
  affiliation?: string | null;
  primary_field?: string | null;
  newsletter_subscribed: boolean;
  email_verified?: boolean;
  onboarding_completed?: boolean;
  created_at: string;
}

export interface AuthMeResponse extends UserOut {
  profile?: BackgroundProfile | null;
}

export interface AuthResponse {
  user: UserOut;
  access_token: string;
  refresh_token?: string | null;
  token_type: string;
}

export interface OnboardingPayload {
  academic_level: string;
  domain_familiarity: string;
  math_comfort_level: string;
  preferred_explanation_style: string;
  affiliation?: string | null;
  primary_field?: string | null;
}

export interface BackgroundProfile extends OnboardingPayload {
  user_id: string;
  profile_hash: string;
  onboarding_completed: boolean;
  updated_at: string;
}

export interface FolderResponse {
  id: string;
  user_id: string;
  parent_id?: string | null;
  folder_type: "TOPIC" | "YEAR";
  name: string;
  paper_count: number;
  created_at: string;
}

export interface TopicFolderTreeItem {
  id: string;
  name: string;
  folder_type: "TOPIC";
  paper_count: number;
  years: FolderResponse[];
  created_at: string;
}

export interface FolderTreeResponse {
  topics: TopicFolderTreeItem[];
  unfiled_count: number;
}

export interface FolderDeleteImpact {
  folder_id: string;
  deleted: boolean;
  papers_affected: number;
  project_links_affected: number;
  notes_affected: number;
  message: string;
}

export interface Paper {
  id: string;
  title: string;
  authors: string[];
  abstract?: string | null;
  file_size_bytes: number;
  page_count: number;
  publication_year?: number | null;
  doi?: string | null;
  venue?: string | null;
  folder_id?: string | null;
  source_type?: string;
  ocr_applied?: boolean;
  status?: string;
  progress_percentage?: number;
  created_at: string;
}

export interface PaperSectionItem {
  id: string;
  section_number?: string | null;
  title: string;
  level: number;
  order_index: number;
  start_page: number;
  end_page: number;
  raw_content: string;
}

export interface FigureItem {
  id: string;
  figure_number?: string | null;
  caption?: string | null;
  image_path?: string | null;
  width_px: number;
  height_px: number;
  sent_to_llm: boolean;
  page_number: number;
  figure_type: string;
}

export interface CitationItem {
  id: string;
  paper_id: string;
  citation_key?: string | null;
  title: string;
  authors: string[];
  year?: number | null;
  venue?: string | null;
  doi?: string | null;
  url?: string | null;
  raw_reference?: string | null;
  citation_context?: string | null;
}

export interface TerminologyItem {
  term: string;
  simple_explanation: string;
}

export interface ComprehensionSection {
  order: number;
  title: string;
  summary: string;
  key_points: string[];
  figure_ids: string[];
  terminology: TerminologyItem[];
  source_pages: number[];
}

export interface ComprehensionDocument {
  paper_title: string;
  executive_takeaway: string;
  sections: ComprehensionSection[];
}

export interface SectionAnalysis {
  section_number?: string | null;
  title: string;
  what_section_is_about: string;
  main_concepts: string[];
  important_ideas: string[];
  why_section_matters: string;
  key_takeaway: string;
  important_terminology: TerminologyItem[];
  subsections?: SectionAnalysis[];
}

export interface SectionOverviewOutput {
  paper_title: string;
  high_level_summary: string;
  sections: SectionAnalysis[];
}

export interface VariableDefinition {
  symbol: string;
  meaning: string;
  role_or_impact: string;
}

export interface EquationAnalysis {
  equation_id?: string | null;
  equation_number?: string | null;
  latex: string;
  meaning: string;
  variables: VariableDefinition[];
  what_it_calculates: string;
  why_used: string;
  mathematical_intuition: string;
  parameter_effects: string;
  methodology_connection: string;
}

export interface VisualizationSpec {
  id?: string | null;
  type: string;
  title: string;
  expression?: string | null;
  x_range?: number[] | null;
  x_label?: string | null;
  y_label?: string | null;
  description: string;
  is_conceptual: boolean;
  nodes_and_edges?: Record<string, unknown> | null;
  svg_content?: string | null;
}

export interface MathVisualOutput {
  equations: EquationAnalysis[];
  visualizations: VisualizationSpec[];
  overall_mathematical_intuition: string;
}

export interface RelatedWorkItem {
  title: string;
  authors: string[];
  year?: number | null;
  research_problem: string;
  main_contribution: string;
  relationship_to_current_paper: string;
  how_current_paper_differs: string;
  is_explicitly_mentioned: boolean;
}

export interface ResearchGap {
  gap_type: string;
  category: string;
  title: string;
  description: string;
  reasoning: string;
}

export interface FutureDirection {
  title: string;
  description: string;
  potential_impact: string;
  target_gap: string;
  connection_to_paper?: string | null;
  proposed_research_question?: string | null;
  suggested_approach?: string | null;
  potential_contribution?: string | null;
  supporting_evidence?: string | null;
  confidence_level?: string | null;
  source_type?: string | null;
}

export interface RelatedWorksGapsOutput {
  related_works: RelatedWorkItem[];
  author_stated_gaps: ResearchGap[];
  prism_inferred_gaps: ResearchGap[];
  future_directions: FutureDirection[];
}

export interface FullAnalysisResult {
  paper_id: string;
  title: string;
  comprehension_document?: ComprehensionDocument | null;
  section_count: number;
  profile_hash?: string | null;
  profile_mismatch: boolean;
  thinking_mode: string;
  model_used?: string | null;
  figures: FigureItem[];
  section_overview: SectionOverviewOutput;
  math_visuals: MathVisualOutput;
  related_research: RelatedWorksGapsOutput;
  validation_status: {
    passed: boolean;
    confidence: number;
    issues: string[];
    suggested_corrections?: string[];
  };
  created_at: string;
}

export interface AnalysisJob {
  id: string;
  paper_id: string;
  status: string;
  current_step: string;
  progress_percentage: number;
  error_message?: string | null;
  started_at: string;
  completed_at?: string | null;
}

export interface RegenerationResponse {
  status: "CACHED" | "QUEUED";
  paper_id: string;
  profile_hash: string;
  job_id?: string | null;
  job?: AnalysisJob | null;
  result?: FullAnalysisResult | null;
}
export interface DuplicatePaperDetail {
  message: string;
  existing_paper_id: string;
  existing_title: string;
  folder_id?: string | null;
}

export type ReadingStatus = "TO_READ" | "READING" | "READ" | "KEY_REF";
export type PriorityLevel = "LOW" | "MEDIUM" | "HIGH";

export interface ResearchProject {
  id: string;
  user_id: string;
  title: string;
  description?: string | null;
  research_question?: string | null;
  is_archived: boolean;
  paper_count: number;
  created_at: string;
  updated_at: string;
}

export interface ProjectCollection {
  id: string;
  project_id: string;
  parent_collection_id?: string | null;
  name: string;
  sort_order: number;
}

export interface Tag {
  id: string;
  name: string;
  color: string;
}

export interface ProjectPaper {
  id: string;
  project_id: string;
  paper_id: string;
  collection_id?: string | null;
  reading_status: ReadingStatus;
  priority: PriorityLevel;
  paper_title: string;
  paper_authors: string[];
  publication_year?: number | null;
  venue?: string | null;
  doi?: string | null;
  tags: Tag[];
  added_at: string;
}

export type TemplateFieldType = "markdown" | "bullet_list" | "rating" | "key_value";

export interface TemplateField {
  field_id: string;
  label: string;
  helper_prompt: string;
  field_type: TemplateFieldType;
  required: boolean;
}

export interface NoteTemplate {
  id: string;
  user_id?: string | null;
  name: string;
  description?: string | null;
  is_system_preset: boolean;
  is_default: boolean;
  version: number;
  fields_schema: TemplateField[];
  created_at: string;
}

export interface PaperNote {
  id: string;
  user_id: string;
  paper_id: string;
  template_id?: string | null;
  section_id?: string | null;
  project_id?: string | null;
  title: string;
  template_version: number;
  template_snapshot: TemplateField[];
  content_json: Record<string, unknown>;
  rendered_markdown: string;
  revision: number;
  created_at: string;
  updated_at: string;
}

export type UsageWindow = "15m" | "1h" | "24h" | "7d" | "all";

export interface RpmBucket {
  minute_utc: string;
  requests: number;
  tokens: number;
}

export interface AgentUsageBreakdown {
  agent_name: string;
  model_name: string;
  request_count: number;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  avg_latency_seconds: number;
}

export interface RecentAgentRun {
  id: string;
  paper_id?: string | null;
  paper_title?: string | null;
  agent_name: string;
  model_name: string;
  thinking_mode: string;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  latency_seconds: number;
  status: string;
  retry_count: number;
  created_at: string;
}

export interface UsageSummary {
  window: UsageWindow;
  paper_id?: string | null;
  current_rpm: number;
  peak_rpm: number;
  average_rpm: number;
  total_requests: number;
  failed_requests: number;
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  avg_latency_seconds: number;
  daily_analyses_used: number;
  daily_analyses_limit: number;
  rpm_timeline: RpmBucket[];
  breakdown_by_agent: AgentUsageBreakdown[];
  recent_runs: RecentAgentRun[];
  generated_at: string;
}

export type LLMProviderType = "gemini" | "openai" | "anthropic";

export interface ProviderOption {
  provider: LLMProviderType;
  display_name: string;
  default_model: string;
  default_fast_model: string;
  recommended_models: string[];
}

export interface UserApiKeyItem {
  id: string;
  provider: LLMProviderType;
  key_hint: string;
  model_name?: string | null;
  fast_model_name?: string | null;
  is_active: boolean;
  validation_status: "unverified" | "valid" | "invalid";
  last_validated_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface UserApiKeysSummary {
  active_mode: "byok" | "system";
  active_provider?: LLMProviderType | null;
  active_model?: string | null;
  system_default_provider: string;
  system_default_model: string;
  keys: UserApiKeyItem[];
  supported_providers: ProviderOption[];
}

export interface UserApiKeyUpsertPayload {
  provider: LLMProviderType;
  api_key?: string | null;
  model_name?: string | null;
  fast_model_name?: string | null;
  set_active?: boolean;
}

export interface UserApiKeyTestPayload {
  provider: LLMProviderType;
  api_key?: string | null;
  model_name?: string | null;
}

export interface UserApiKeyTestResponse {
  provider: LLMProviderType;
  model: string;
  valid: boolean;
  message: string;
  latency_ms: number;
}
