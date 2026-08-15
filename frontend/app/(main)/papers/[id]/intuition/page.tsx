"use client";

import { useState } from "react";
import Link from "next/link";

export default function IntuitionPage() {
  const [activeVar, setActiveVar] = useState<string | null>(null);

  const getVarClass = (id: string) => {
    return `math-variable px-1 rounded cursor-pointer transition-all border-b-2 ${
      activeVar === id 
        ? "text-primary border-primary bg-surface-container-low" 
        : "border-transparent hover:text-white hover:bg-primary-container"
    }`;
  };

  const getDescClass = (id: string) => {
    return `p-md border rounded-lg bg-surface transition-all ${
      activeVar === id 
        ? "border-primary shadow-sm" 
        : "border-outline-variant hover:border-primary-container"
    }`;
  };

  return (
    <div className="max-w-container-max mx-auto px-gutter py-xl">
      <header className="mb-xxl max-w-3xl">
        <div className="flex items-center gap-sm mb-sm text-secondary font-label-md uppercase tracking-widest text-xs">
          <span>Vaswani et al. (2017)</span>
          <span className="w-1 h-1 rounded-full bg-outline-variant"></span>
          <span>Attention Is All You Need</span>
        </div>
        <h1 className="font-display text-display text-primary mb-md">Mathematical Intuition</h1>
        <p className="text-body-lg text-on-surface-variant leading-relaxed">
          Breaking down the core logic behind the Transformer's defining innovation: the Scaled Dot-Product Attention mechanism. This section bridges the gap between the mathematical notation and its conceptual purpose in sequence processing.
        </p>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-gutter">
        {/* Main Canvas */}
        <div className="lg:col-span-8 flex flex-col gap-xl">
          <section className="bg-surface-container-lowest border border-outline-variant rounded-xl p-lg md:p-xl shadow-sm">
            <h2 className="text-headline-md text-primary mb-lg flex items-center gap-sm">
              <span className="material-symbols-outlined text-primary-container">functions</span>
              Equation Deep Dive
            </h2>
            <div className="font-code text-center text-lg md:text-xl py-xl bg-surface rounded-lg border border-outline-variant mb-lg overflow-x-auto whitespace-nowrap">
              Attention(
              <span className={getVarClass("query-desc")} onMouseEnter={() => setActiveVar("query-desc")} onMouseLeave={() => setActiveVar(null)}>Q</span>,{" "}
              <span className={getVarClass("key-desc")} onMouseEnter={() => setActiveVar("key-desc")} onMouseLeave={() => setActiveVar(null)}>K</span>,{" "}
              <span className={getVarClass("value-desc")} onMouseEnter={() => setActiveVar("value-desc")} onMouseLeave={() => setActiveVar(null)}>V</span>
              ) = softmax({" "}
              <span className="inline-block relative align-middle">
                <span className={`block border-b border-outline-variant pb-1 ${getVarClass("qk-desc")}`} onMouseEnter={() => setActiveVar("qk-desc")} onMouseLeave={() => setActiveVar(null)}>QK<sup>T</sup></span>
                <span className={`block pt-1 ${getVarClass("scale-desc")}`} onMouseEnter={() => setActiveVar("scale-desc")} onMouseLeave={() => setActiveVar(null)}>√d<sub>k</sub></span>
              </span>
              {" "} ){" "}
              <span className={getVarClass("value-desc")} onMouseEnter={() => setActiveVar("value-desc")} onMouseLeave={() => setActiveVar(null)}>V</span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-md">
              <div className={getDescClass("query-desc")}>
                <h3 className="text-label-md text-primary mb-xs">Q (Queries)</h3>
                <p className="text-body-md text-on-surface-variant text-sm">What the current token is looking for in other tokens.</p>
              </div>
              <div className={getDescClass("key-desc")}>
                <h3 className="text-label-md text-primary mb-xs">K (Keys)</h3>
                <p className="text-body-md text-on-surface-variant text-sm">What a token contains, used to match against queries.</p>
              </div>
              <div className={getDescClass("value-desc")}>
                <h3 className="text-label-md text-primary mb-xs">V (Values)</h3>
                <p className="text-body-md text-on-surface-variant text-sm">The actual content/meaning of the token to be aggregated.</p>
              </div>
              <div className={getDescClass("scale-desc")}>
                <h3 className="text-label-md text-primary mb-xs">√d<sub>k</sub> (Scaling Factor)</h3>
                <p className="text-body-md text-on-surface-variant text-sm">Prevents the dot products from growing too large, stabilizing gradients.</p>
              </div>
            </div>
          </section>

          <section className="bg-surface-container-lowest border border-outline-variant rounded-xl p-lg md:p-xl shadow-sm">
            <h2 className="text-headline-md text-primary mb-md">Core Concept: The Cocktail Party Problem</h2>
            <div className="prose max-w-none text-body-md text-on-surface-variant">
              <p className="mb-md">Imagine you are at a crowded cocktail party. You are trying to listen to a specific conversation (your <strong>Query</strong>). There are many people talking simultaneously, each emitting different sounds or topics (the <strong>Keys</strong>).</p>
              <div className="pl-md border-l-2 border-primary-container my-lg py-sm bg-surface rounded-r-lg">
                <p className="mb-0 italic text-secondary">The Dot Product (QK<sup>T</sup>) is your brain determining how well a person's topic (Key) matches what you want to hear (Query). The higher the match, the more attention you pay.</p>
              </div>
              <p>Once you determine who is worth listening to, you absorb their actual words (the <strong>Values</strong>), weighting them by how relevant they were to your initial query. Softmax ensures that your total attention across the room sums to 100%.</p>
            </div>
          </section>

          <section className="bg-surface-container-lowest border border-outline-variant rounded-xl p-lg md:p-xl shadow-sm">
            <h2 className="text-headline-md text-primary mb-lg">Visual Logic: Weight Distribution</h2>
            <div className="aspect-video w-full rounded-lg bg-surface border border-outline-variant flex items-center justify-center relative overflow-hidden">
              <div className="absolute inset-0 opacity-20 bg-[radial-gradient(ellipse_at_center,_var(--color-primary-fixed)_0%,_transparent_70%)]"></div>
              <div className="text-center relative z-10 p-lg">
                <span className="material-symbols-outlined text-4xl text-secondary mb-sm">scatter_plot</span>
                <p className="text-label-md text-secondary uppercase tracking-wider text-xs">Attention Weight Matrix Visualization</p>
                <p className="text-body-md text-on-surface-variant mt-sm text-sm max-w-md mx-auto">Darker squares indicate higher dot-product similarity between Token i (Query) and Token j (Key).</p>
              </div>
            </div>
          </section>
        </div>

        {/* Sidebar */}
        <aside className="lg:col-span-4 flex flex-col gap-lg">
          <div className="bg-surface-container-lowest border border-outline-variant rounded-xl p-lg shadow-sm sticky top-24">
            <h3 className="text-headline-md text-primary mb-md border-b border-outline-variant pb-sm">Key Takeaways</h3>
            <ul className="flex flex-col gap-md">
              <li className="flex gap-sm">
                <span className="material-symbols-outlined text-primary-container mt-1 shrink-0 text-sm">check_circle</span>
                <div>
                  <h4 className="text-label-md text-on-surface mb-xs">Parallelization</h4>
                  <p className="text-body-md text-on-surface-variant text-sm">Unlike RNNs, the matrix multiplication (QK^T) computes attention for all tokens simultaneously.</p>
                </div>
              </li>
              <li className="flex gap-sm">
                <span className="material-symbols-outlined text-primary-container mt-1 shrink-0 text-sm">check_circle</span>
                <div>
                  <h4 className="text-label-md text-on-surface mb-xs">Global Context</h4>
                  <p className="text-body-md text-on-surface-variant text-sm">O(1) path length between any two sequence positions, solving long-range dependency issues.</p>
                </div>
              </li>
              <li className="flex gap-sm">
                <span className="material-symbols-outlined text-primary-container mt-1 shrink-0 text-sm">check_circle</span>
                <div>
                  <h4 className="text-label-md text-on-surface mb-xs">Computational Complexity</h4>
                  <p className="text-body-md text-on-surface-variant text-sm">O(n² · d) complexity per layer, making it expensive for very long sequences (n) but highly efficient for typical sentence lengths.</p>
                </div>
              </li>
            </ul>
          </div>

          <div className="p-md rounded-lg border-l-4 border-primary-container bg-surface-container-low">
            <p className="text-label-sm text-secondary uppercase mb-xs">Primary Reference</p>
            <p className="text-body-md text-on-surface text-sm">Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., ... & Polosukhin, I. (2017). Attention is all you need. <em>Advances in neural information processing systems</em>, 30.</p>
          </div>
        </aside>
      </div>
    </div>
  );
}
