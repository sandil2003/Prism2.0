import {
  PlatformCapability,
  ResearchCharacteristic,
  SegmentTransform,
  WorkflowStep,
} from "./types";

export const DEFAULT_TRANSFORM: SegmentTransform = {
  translateX: 0,
  translateY: 0,
  scale: 1,
  opacity: 1,
  brightness: 1,
  glowIntensity: 0,
  glowColor: "rgba(255, 255, 255, 0)",
};

export const RESEARCH_CHARACTERISTICS: readonly ResearchCharacteristic[] = [
  {
    id: "discovery",
    stageIndex: 0,
    facetGroupId: "rubyApex",
    badge: "DOCUMENT PARSING",
    title: "Extract Every Paper Cleanly",
    subtitle: "Docling + Multimodal Ingestion",
    description:
      "Upload PDFs or import arXiv/DOI links. Docling parses structured sections, tables, equations, and up to 10 key figures into one clean knowledge base.",
    keyFeatures: [
      "PDF, arXiv & DOI ingestion with SHA-256 deduplication",
      "Manual Topic → Year folders in your Paper Bank",
      "Clean figure & equation extraction passed to multimodal LLMs",
    ],
    accentColor: "from-[#F05A28] to-[#D94B1C]",
    accentHex: "#F05A28",
    anchorPoint: { x: 300, y: 160 },
    targetRoute: "/bank",
    routeLabel: "Open Paper Bank",
  },
  {
    id: "comprehension",
    stageIndex: 1,
    facetGroupId: "westGold",
    badge: "4–5 SECTION READER",
    title: "Personalized Comprehension",
    subtitle: "Calibrated to Your Background",
    description:
      "Every paper distills into a crisp 4–5 section comprehension document matched to your academic level, math comfort, and reading style.",
    keyFeatures: [
      "Profile-calibrated depth with smart hash caching",
      "Jumpable 4–5 section structure with key takeaways",
      "One-click Markdown and PDF document export",
    ],
    accentColor: "from-[#F5BE2E] to-[#D97706]",
    accentHex: "#F5BE2E",
    anchorPoint: { x: 190, y: 270 },
    targetRoute: "/summary",
    routeLabel: "Open Comprehension Reader",
  },
  {
    id: "intuition",
    stageIndex: 2,
    facetGroupId: "centralEmeraldRibbon",
    badge: "MATHEMATICAL INTUITION",
    title: "Decode Core Equations",
    subtitle: "Step-by-Step Formal Logic",
    description:
      "Turn dense loss formulations and derivations into clear explanations with variable breakdowns and live KaTeX rendering.",
    keyFeatures: [
      "Symbol and parameter role indexing",
      "Conceptual intuition paired with exact equations",
      "Interactive scaling and sensitivity walkthroughs",
    ],
    accentColor: "from-[#2585F4] to-[#1D4ED8]",
    accentHex: "#2585F4",
    anchorPoint: { x: 260, y: 360 },
    targetRoute: "/intuition",
    routeLabel: "View Math Intuition",
  },
  {
    id: "citations",
    stageIndex: 3,
    facetGroupId: "southeastCyanGraph",
    badge: "CITATION LINEAGE",
    title: "Trace Connected Literature",
    subtitle: "Context & Lineage Mapping",
    description:
      "Inspect why foundational papers are cited within each section, explore citation networks, and open source DOIs directly.",
    keyFeatures: [
      "In-paper citation context extraction",
      "Interactive citation lineage graph",
      "Ordered reference index with direct DOI links",
    ],
    accentColor: "from-[#7B3FF2] to-[#5B21B6]",
    accentHex: "#7B3FF2",
    anchorPoint: { x: 430, y: 370 },
    targetRoute: "/citation-map",
    routeLabel: "Open Citation Map",
  },
  {
    id: "projects",
    stageIndex: 4,
    facetGroupId: "outerFrame",
    badge: "PROJECTS & NOTES",
    title: "Organize, Annotate & Cite",
    subtitle: "Zotero-Style Reference Workspace",
    description:
      "Link bank papers across projects without duplicating files, capture Markdown notes, and export BibTeX or RIS bibliographies.",
    keyFeatures: [
      "Structured Markdown + KaTeX notes drawer",
      "Collections, reading statuses & color-coded tags",
      "Instant BibTeX and RIS citation exports",
    ],
    accentColor: "from-[#171717] to-[#646873]",
    accentHex: "#171717",
    anchorPoint: { x: 300, y: 444 },
    targetRoute: "/projects",
    routeLabel: "Explore Research Projects",
  },
] as const;

export const PLATFORM_CAPABILITIES: readonly PlatformCapability[] = [
  {
    id: "library",
    title: "Manual Paper Bank",
    subtitle: "Strict User-Created Hierarchy",
    description:
      "Import PDFs or arXiv/DOI links into your deduplicated Paper Bank, organized strictly in your own Topic → Year folders.",
    icon: "folder_open",
    badge: "PAPER BANK",
    route: "/bank",
    previewMetric: "Topic → Year",
    highlights: [
      "Zero AI auto-sorting—you own every folder",
      "Automatic SHA-256 duplicate prevention",
      "Safe folder deletion with paper impact preview",
    ],
  },
  {
    id: "summary",
    title: "4–5 Section Comprehension",
    subtitle: "Profile-Calibrated Synthesis",
    description:
      "Distill complex papers into 4–5 focused sections with executive takeaways, extracted figures, and plain-English terminology.",
    icon: "auto_awesome",
    badge: "FLAGSHIP READER",
    route: "/summary",
    previewMetric: "4–5 Sections",
    highlights: [
      "Adapted to your academic level and math comfort",
      "Sticky section outline and inline figure cards",
      "Export cleanly to Markdown or PDF",
    ],
  },
  {
    id: "intuition",
    title: "Mathematical Intuition",
    subtitle: "Equation & Symbol Breakdown",
    description:
      "Inspect key formulas with native KaTeX rendering, variable definitions, and conceptual reasoning behind every term.",
    icon: "calculate",
    badge: "EQUATION ENGINE",
    route: "/intuition",
    previewMetric: "KaTeX Native",
    highlights: [
      "Symbol-by-symbol definitions and impact",
      "Interactive parameter exploration",
      "Connected back to paper methodology",
    ],
  },
  {
    id: "citation-map",
    title: "Citation Lineage",
    subtitle: "Context & Reference Graph",
    description:
      "Explore extracted references alongside the exact sentences where they appear in the paper, in list or graph mode.",
    icon: "account_tree",
    badge: "LINEAGE GRAPH",
    route: "/citation-map",
    previewMetric: "Graph + List",
    highlights: [
      "In-paper citation context snippets",
      "Interactive topological network view",
      "Direct links to DOI and paper sources",
    ],
  },
  {
    id: "projects",
    title: "Research Projects & Notes",
    subtitle: "Reference Manager + Structured Notes",
    description:
      "Group linked papers into sub-collections, attach structured template notes, track reading status, and export BibTeX or RIS.",
    icon: "workspaces",
    badge: "WORKSPACES",
    route: "/projects",
    previewMetric: "BibTeX & RIS",
    highlights: [
      "Reference linking without copying PDFs",
      "Debounced auto-save Markdown notes drawer",
      "One-click BibTeX and RIS export",
    ],
  },
];

export const WORKFLOW_STEPS: readonly WorkflowStep[] = [
  {
    stepNumber: 1,
    title: "Ingest",
    role: "PDF / arXiv / DOI",
    description:
      "Upload PDFs or import preprints with automatic SHA-256 deduplication and manual folder placement.",
    icon: "upload_file",
    inputArtifact: "PDF / arXiv",
    outputArtifact: "Bank Paper",
  },
  {
    stepNumber: 2,
    title: "Parse",
    role: "Docling Pipeline",
    description:
      "Extract structured text, equations, tables, and key figures cleanly into visual and text streams.",
    icon: "document_scanner",
    inputArtifact: "Pages",
    outputArtifact: "Structured Doc",
  },
  {
    stepNumber: 3,
    title: "Synthesize",
    role: "Multimodal LLM",
    description:
      "Generate a 4–5 section comprehension doc tuned to your background profile with selectable thinking depth.",
    icon: "auto_awesome",
    inputArtifact: "Profile + Doc",
    outputArtifact: "5-Section Guide",
  },
  {
    stepNumber: 4,
    title: "Inspect",
    role: "Math & Citations",
    description:
      "Explore KaTeX equations, citation lineage contexts, and open research gaps alongside extracted figures.",
    icon: "calculate",
    inputArtifact: "Formulas",
    outputArtifact: "Deep Intuition",
  },
  {
    stepNumber: 5,
    title: "Organize",
    role: "Notes & Export",
    description:
      "Write structured Markdown notes, track reading status in Research Projects, and export BibTeX or RIS.",
    icon: "workspaces",
    inputArtifact: "Insights",
    outputArtifact: "Notes + Citations",
  },
];
