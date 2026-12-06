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
    badge: "First Light · Paper Bank",
    title: "Every paper enters cleanly",
    subtitle: "PDF, arXiv & DOI curation",
    description:
      "Drop in a dense PDF or paste an arXiv link. Prism unfolds its sections, tables, equations, and figures into your own Topic and Year folders without losing a single detail.",
    keyFeatures: [
      "PDF, arXiv & DOI import with automatic duplicate protection",
      "Your own Topic and Year hierarchy—never AI-scrambled",
      "High-clarity figure and equation extraction ready for reading",
    ],
    accentColor: "from-[#E03B68] to-[#931338]",
    accentHex: "#BF1E4B",
    anchorPoint: { x: 300, y: 160 },
    targetRoute: "/bank",
    routeLabel: "Explore Paper Bank",
  },
  {
    id: "comprehension",
    stageIndex: 1,
    facetGroupId: "westGold",
    badge: "Warm Clarity · Reader",
    title: "Reading shaped around you",
    subtitle: "Calibrated 4–5 section narrative",
    description:
      "Each paper refracts into a warm, readable 4–5 section guide tailored to your academic level, math comfort, and reading style—complete with inline figures and plain-English terms.",
    keyFeatures: [
      "Profile-calibrated depth cached so switching stays instant",
      "Sticky section outline with executive takeaways at a glance",
      "One-click Markdown and PDF export for offline reading",
    ],
    accentColor: "from-[#F6BE32] to-[#B26707]",
    accentHex: "#D89617",
    anchorPoint: { x: 190, y: 270 },
    targetRoute: "/summary",
    routeLabel: "Open Comprehension Reader",
  },
  {
    id: "intuition",
    stageIndex: 2,
    facetGroupId: "centralEmeraldRibbon",
    badge: "Pure Structure · Math Intuition",
    title: "See inside the equations",
    subtitle: "Symbol meaning & living models",
    description:
      "Turn intimidating loss functions and derivations into natural intuition. Explore symbol-by-symbol roles, KaTeX formatting, and interactive attention and scaling experiments.",
    keyFeatures: [
      "Every symbol defined alongside its conceptual role",
      "Native KaTeX typesetting with plain-English intuition",
      "Interactive attention matrix and softmax scaling controls",
    ],
    accentColor: "from-[#3DD68C] to-[#0F7E4A]",
    accentHex: "#1EB36E",
    anchorPoint: { x: 260, y: 360 },
    targetRoute: "/intuition",
    routeLabel: "Explore Math Intuition",
  },
  {
    id: "citations",
    stageIndex: 3,
    facetGroupId: "southeastCyanGraph",
    badge: "Connected Thought · Lineage",
    title: "Trace how ideas connect",
    subtitle: "Context-rich citation constellation",
    description:
      "Discover why foundational papers are cited inside each passage, explore an interactive lineage constellation, and jump straight to source DOIs.",
    keyFeatures: [
      "Exact in-paper context snippets beside every reference",
      "Interactive constellation and structured reference list",
      "Direct DOI and external source links for deeper reading",
    ],
    accentColor: "from-[#38B6D8] to-[#14667D]",
    accentHex: "#248FAD",
    anchorPoint: { x: 430, y: 370 },
    targetRoute: "/citation-map",
    routeLabel: "Open Citation Map",
  },
  {
    id: "projects",
    stageIndex: 4,
    facetGroupId: "outerFrame",
    badge: "Living Archive · Projects & Notes",
    title: "Curate notes and citations",
    subtitle: "Reference-based research workspace",
    description:
      "Weave papers across literature reviews and thesis chapters without duplicating files. Capture auto-saved Markdown and KaTeX notes, and export BibTeX or RIS anytime.",
    keyFeatures: [
      "Structured Markdown + KaTeX notes drawer per paper",
      "Collections, reading statuses, and custom color tags",
      "Instant BibTeX and RIS bibliography exports",
    ],
    accentColor: "from-[#414D63] to-[#161B26]",
    accentHex: "#1E2634",
    anchorPoint: { x: 300, y: 444 },
    targetRoute: "/projects",
    routeLabel: "Open Research Projects",
  },
] as const;

export const PLATFORM_CAPABILITIES: readonly PlatformCapability[] = [
  {
    id: "summary",
    title: "4–5 Section Comprehension",
    subtitle: "Gold Facet · Personalized Synthesis",
    description:
      "Distill complex papers into 4–5 readable editorial sections with executive takeaways, extracted figures, and clear definitions tuned to your background.",
    icon: "auto_awesome",
    badge: "Reader",
    route: "/summary",
    previewMetric: "4–5 Sections",
    highlights: [
      "Adapted to your academic level and math comfort",
      "Sticky section outline and inline figure cards",
      "Clean Markdown and PDF export",
    ],
  },
  {
    id: "library",
    title: "Manual Paper Bank",
    subtitle: "Ruby Facet · Your Own Hierarchy",
    description:
      "Import PDFs or arXiv/DOI links into your deduplicated Paper Bank, organized strictly inside the Topic and Year folders you create.",
    icon: "folder_open",
    badge: "Paper Bank",
    route: "/bank",
    previewMetric: "Topic & Year",
    highlights: [
      "Zero AI auto-sorting—you own every folder",
      "Automatic SHA-256 duplicate prevention",
      "Safe folder deletion with impact preview",
    ],
  },
  {
    id: "intuition",
    title: "Mathematical Intuition",
    subtitle: "Emerald Facet · Equation Breakdown",
    description:
      "Inspect key formulas with native KaTeX rendering, variable definitions, and conceptual reasoning behind every parameter.",
    icon: "calculate",
    badge: "Equations",
    route: "/intuition",
    previewMetric: "KaTeX Native",
    highlights: [
      "Symbol-by-symbol definitions and impact",
      "Interactive attention and scaling models",
      "Linked directly to paper methodology",
    ],
  },
  {
    id: "citation-map",
    title: "Citation Lineage",
    subtitle: "Cerulean Facet · Reference Constellation",
    description:
      "Explore extracted references alongside the exact sentences where they appear in the paper, in list or interactive constellation view.",
    icon: "account_tree",
    badge: "Lineage",
    route: "/citation-map",
    previewMetric: "Constellation",
    highlights: [
      "In-paper citation context snippets",
      "Interactive topological network view",
      "Direct links to DOI and paper sources",
    ],
  },
  {
    id: "projects",
    title: "Research Projects & Notes",
    subtitle: "Spectrum · Reference Manager & Notes",
    description:
      "Group linked papers into sub-collections, write structured template notes, track reading status, and export BibTeX or RIS.",
    icon: "workspaces",
    badge: "Projects",
    route: "/projects",
    previewMetric: "BibTeX & RIS",
    highlights: [
      "Reference linking without copying PDFs",
      "Auto-saved Markdown + KaTeX notes drawer",
      "One-click BibTeX and RIS export",
    ],
  },
];

export const WORKFLOW_STEPS: readonly WorkflowStep[] = [
  {
    stepNumber: 1,
    title: "Gather",
    role: "PDF, arXiv, or DOI",
    description:
      "Bring any paper into your manual Paper Bank with automatic duplicate detection and clean folder placement.",
    icon: "upload_file",
    inputArtifact: "PDF / arXiv",
    outputArtifact: "Bank Paper",
  },
  {
    stepNumber: 2,
    title: "Unfold",
    role: "Structured Extraction",
    description:
      "Sections, equations, tables, and key figures are parsed cleanly so visual and mathematical context stay intact.",
    icon: "document_scanner",
    inputArtifact: "Pages",
    outputArtifact: "Structured Doc",
  },
  {
    stepNumber: 3,
    title: "Refract",
    role: "Tailored Synthesis",
    description:
      "Prism writes a 4–5 section comprehension narrative calibrated to your academic level and math preference.",
    icon: "auto_awesome",
    inputArtifact: "Profile + Doc",
    outputArtifact: "5-Section Guide",
  },
  {
    stepNumber: 4,
    title: "Illuminate",
    role: "Math & Lineage",
    description:
      "Step through KaTeX derivations, interactive scaling models, citation contexts, and future research gaps.",
    icon: "calculate",
    inputArtifact: "Formulas",
    outputArtifact: "Deep Intuition",
  },
  {
    stepNumber: 5,
    title: "Compose",
    role: "Projects & Export",
    description:
      "Capture structured Markdown notes, organize literature collections, and export clean BibTeX or RIS citations.",
    icon: "workspaces",
    inputArtifact: "Insights",
    outputArtifact: "Notes + Citations",
  },
];
