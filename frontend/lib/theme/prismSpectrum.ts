/**
 * OOP Prism Spectrum Theme Registry
 * Encapsulates the four authentic refractive facets of the Prism emblem
 * (Ruby, Gold, Emerald, Cerulean) plus the Obsidian architectural frame.
 */

export type PrismFacetId = "ruby" | "gold" | "emerald" | "cerulean" | "obsidian";

export interface PrismFacetPalette {
  readonly id: PrismFacetId;
  readonly label: string;
  readonly deep: string;
  readonly base: string;
  readonly bright: string;
  readonly softWash: string;
  readonly borderTint: string;
  readonly textOnSoft: string;
  readonly gradient: string;
}

export interface IPrismSpectrumRegistry {
  getFacet(id: PrismFacetId): PrismFacetPalette;
  getFacetByIndex(index: number): PrismFacetPalette;
  getFacetForRoute(pathname: string): PrismFacetPalette;
  getAllPrimaryFacets(): readonly PrismFacetPalette[];
  getSpectrumGradient(angleDeg?: number): string;
}

const FACET_PALETTES: Readonly<Record<PrismFacetId, PrismFacetPalette>> = {
  ruby: {
    id: "ruby",
    label: "Ruby Apex",
    deep: "#931338",
    base: "#BF1E4B",
    bright: "#E03B68",
    softWash: "#FDF1F5",
    borderTint: "#F3C4D3",
    textOnSoft: "#931338",
    gradient: "linear-gradient(135deg, #E03B68 0%, #BF1E4B 52%, #931338 100%)",
  },
  gold: {
    id: "gold",
    label: "Gold Refraction",
    deep: "#B26707",
    base: "#D89617",
    bright: "#F6BE32",
    softWash: "#FEF9E7",
    borderTint: "#F6DF98",
    textOnSoft: "#925305",
    gradient: "linear-gradient(135deg, #FFE875 0%, #F6BE32 50%, #D89617 100%)",
  },
  emerald: {
    id: "emerald",
    label: "Emerald Ribbon",
    deep: "#0F7E4A",
    base: "#1EB36E",
    bright: "#3DD68C",
    softWash: "#EDFBF3",
    borderTint: "#B6EBD0",
    textOnSoft: "#0A5C36",
    gradient: "linear-gradient(135deg, #48DB94 0%, #1EB36E 55%, #0F7E4A 100%)",
  },
  cerulean: {
    id: "cerulean",
    label: "Cerulean Stream",
    deep: "#14667D",
    base: "#248FAD",
    bright: "#38B6D8",
    softWash: "#ECF8FC",
    borderTint: "#B6E2EF",
    textOnSoft: "#14667D",
    gradient: "linear-gradient(135deg, #46C8EB 0%, #248FAD 55%, #14667D 100%)",
  },
  obsidian: {
    id: "obsidian",
    label: "Obsidian Frame",
    deep: "#161B26",
    base: "#2A3547",
    bright: "#414D63",
    softWash: "#F4F3EF",
    borderTint: "#DDD9CE",
    textOnSoft: "#161B26",
    gradient: "linear-gradient(135deg, #414D63 0%, #2A3547 50%, #161B26 100%)",
  },
};

const SEQUENTIAL_CYCLE: readonly PrismFacetId[] = [
  "ruby",
  "gold",
  "emerald",
  "cerulean",
  "obsidian",
];

const ROUTE_FACET_MAP: ReadonlyArray<readonly [string, PrismFacetId]> = [
  ["/bank", "ruby"],
  ["/future-work", "ruby"],
  ["/summary", "gold"],
  ["/intuition", "emerald"],
  ["/citation-map", "cerulean"],
  ["/projects", "cerulean"],
  ["/settings", "obsidian"],
  ["/dashboard", "obsidian"],
];

export class PrismSpectrumRegistry implements IPrismSpectrumRegistry {
  private readonly palettes: Readonly<Record<PrismFacetId, PrismFacetPalette>>;
  private readonly cycleOrder: readonly PrismFacetId[];
  private readonly routeMappings: ReadonlyArray<readonly [string, PrismFacetId]>;

  constructor(
    palettes: Readonly<Record<PrismFacetId, PrismFacetPalette>> = FACET_PALETTES,
    cycleOrder: readonly PrismFacetId[] = SEQUENTIAL_CYCLE,
    routeMappings: ReadonlyArray<readonly [string, PrismFacetId]> = ROUTE_FACET_MAP
  ) {
    this.palettes = palettes;
    this.cycleOrder = cycleOrder;
    this.routeMappings = routeMappings;
  }

  public getFacet(id: PrismFacetId): PrismFacetPalette {
    return this.palettes[id] ?? this.palettes.obsidian;
  }

  public getFacetByIndex(index: number): PrismFacetPalette {
    const normalizedIndex = Math.abs(Math.floor(index)) % this.cycleOrder.length;
    const facetId = this.cycleOrder[normalizedIndex] ?? "ruby";
    return this.getFacet(facetId);
  }

  public getFacetForRoute(pathname: string): PrismFacetPalette {
    if (pathname.startsWith("/papers/")) {
      if (pathname.endsWith("/summary")) return this.getFacet("gold");
      if (pathname.endsWith("/intuition")) return this.getFacet("emerald");
      if (pathname.endsWith("/citations")) return this.getFacet("cerulean");
      if (pathname.endsWith("/future")) return this.getFacet("ruby");
    }
    for (const [prefix, facetId] of this.routeMappings) {
      if (pathname === prefix || pathname.startsWith(`${prefix}/`)) {
        return this.getFacet(facetId);
      }
    }
    return this.getFacet("obsidian");
  }

  public getAllPrimaryFacets(): readonly PrismFacetPalette[] {
    return [
      this.palettes.ruby,
      this.palettes.gold,
      this.palettes.emerald,
      this.palettes.cerulean,
    ];
  }

  public getSpectrumGradient(angleDeg = 90): string {
    return `linear-gradient(${angleDeg}deg, #E03B68 0%, #F6BE32 34%, #2CC47D 67%, #38B6D8 100%)`;
  }
}

export const prismSpectrum: IPrismSpectrumRegistry = new PrismSpectrumRegistry();
