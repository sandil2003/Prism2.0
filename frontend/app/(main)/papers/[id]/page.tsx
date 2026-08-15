import Link from "next/link";

export default function PaperDetails() {
  return (
    <div className="max-w-3xl mx-auto px-gutter py-xl">
      <header className="mb-xl">
        <div className="flex gap-sm mb-md text-xs font-label-md text-secondary uppercase tracking-wider">
          <span className="border border-outline-variant rounded px-2 py-1 bg-surface-container">CS.CL</span>
          <span className="border border-outline-variant rounded px-2 py-1 bg-surface-container">NeurIPS 2017</span>
          <span className="border border-outline-variant rounded px-2 py-1 flex items-center gap-xs bg-surface-container">
            <span className="material-symbols-outlined text-xs">calendar_today</span> Jun 2017
          </span>
        </div>

        <h1 className="text-display text-primary mb-md">Attention Is All You Need</h1>
        
        <p className="text-body-md text-secondary mb-lg">
          Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit, Llion Jones, Aidan N. Gomez, Łukasz Kaiser, Illia Polosukhin
        </p>

        <div className="flex gap-md border-b border-outline-variant pb-md">
          <button className="flex items-center gap-xs text-secondary hover:text-primary transition-colors text-label-md">
            <span className="material-symbols-outlined text-sm">bookmark</span> Save
          </button>
          <button className="flex items-center gap-xs text-secondary hover:text-primary transition-colors text-label-md">
            <span className="material-symbols-outlined text-sm">share</span> Share
          </button>
          <button className="flex items-center gap-xs text-secondary hover:text-primary transition-colors text-label-md">
            <span className="material-symbols-outlined text-sm">download</span> PDF
          </button>
        </div>
      </header>

      <article className="prose max-w-none text-body-lg text-on-surface-variant space-y-xl">
        <section>
          <h2 className="text-headline-lg text-primary mb-md">Abstract</h2>
          <p className="mb-md leading-relaxed">
            The dominant sequence transduction models are based on complex recurrent or convolutional neural networks that include an encoder and a decoder. The best performing models also connect the encoder and decoder through an attention mechanism. We propose a new simple network architecture, the Transformer, based solely on attention mechanisms, dispensing with recurrence and convolutions entirely. Experiments on two machine translation tasks show these models to be superior in quality while being more parallelizable and requiring significantly less time to train.
          </p>
        </section>

        <section>
          <h2 className="text-headline-lg text-primary mb-md">1. Introduction</h2>
          <p className="mb-md leading-relaxed">
            Recurrent neural networks, long short-term memory and gated recurrent neural networks in particular, have been firmly established as state of the art approaches in sequence modeling and transduction problems such as language modeling and machine translation. Numerous efforts have since continued to push the boundaries of recurrent language models and encoder-decoder architectures.
          </p>
          <p className="mb-md leading-relaxed">
            Recurrent models typically factor computation along the symbol positions of the input and output sequences. Aligning the positions to steps in computation time, they generate a sequence of hidden states h_t, as a function of the previous hidden state h_(t-1) and the input for position t. This inherently sequential nature precludes parallelization...
          </p>
        </section>
      </article>
    </div>
  );
}
