import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.database.models.models import (
    Paper, PaperSection, Equation, Citation, AnalysisJob, AnalysisResult
)
from app.core.logging import logger

CANONICAL_PAPER_ID = "paper_attention_2017"

async def seed_initial_data(db: AsyncSession):
    """Seed canonical paper if no papers exist in the database."""
    stmt = select(Paper).limit(1)
    res = await db.execute(stmt)
    existing = res.scalar_one_or_none()
    if existing:
        return

    logger.info("Seeding canonical research paper into database: Attention Is All You Need...")

    # 1. Create Paper
    paper = Paper(
        id=CANONICAL_PAPER_ID,
        title="Attention Is All You Need",
        authors=[
            "Ashish Vaswani", "Noam Shazeer", "Niki Parmar", "Jakob Uszkoreit",
            "Llion Jones", "Aidan N. Gomez", "Łukasz Kaiser", "Illia Polosukhin"
        ],
        abstract=(
            "The dominant sequence transduction models are based on complex recurrent or convolutional "
            "neural networks that include an encoder and a decoder. The best performing models also connect "
            "the encoder and decoder through an attention mechanism. We propose a new simple network "
            "architecture, the Transformer, based solely on attention mechanisms, dispensing with recurrence "
            "and convolutions entirely. Experiments on two machine translation tasks show these models to "
            "be superior in quality while being more parallelizable and requiring significantly less time to train. "
            "Our model achieves 28.4 BLEU on the WMT 2014 English-to-German translation task, improving over the "
            "existing best results by over 2 BLEU."
        ),
        file_path="storage/attention_is_all_you_need.pdf",
        file_size_bytes=2215241,
        page_count=15,
        doi="10.48550/arXiv.1706.03762",
        publication_year=2017,
        venue="NeurIPS 2017",
        created_at=datetime.datetime.utcnow() - datetime.timedelta(days=2)
    )
    db.add(paper)
    await db.flush()

    # 2. Create Sections
    sections_data = [
        ("1", "Introduction", 1, "Recurrent neural networks, long short-term memory and gated recurrent neural networks in particular, have been firmly established as state of the art approaches in sequence modeling and transduction problems..."),
        ("2", "Background", 1, "The goal of reducing sequential computation also forms the foundation of the Extended Neural GPU, ByteNet and ConvS2S, all of which use convolutional neural networks as basic building blocks..."),
        ("3", "Model Architecture", 1, "Most competitive neural sequence transduction models have an encoder-decoder structure. The Transformer follows this overall architecture using stacked self-attention and point-wise, fully connected layers for both the encoder and decoder..."),
        ("4", "Why Self-Attention", 1, "In this section we compare various aspects of self-attention layers to the recurrent and convolutional layers commonly used for mapping one variable-length sequence of symbol representations to another..."),
        ("5", "Training & Results", 1, "On the WMT 2014 English-to-German translation task, the big transformer model outperforms the best previously reported models by more than 2.0 BLEU, establishing a new state-of-the-art BLEU score of 28.4...")
    ]
    for s_num, s_title, s_lvl, s_content in sections_data:
        sec = PaperSection(
            paper_id=paper.id,
            section_number=s_num,
            title=s_title,
            level=s_lvl,
            raw_content=s_content
        )
        db.add(sec)

    # 3. Create Equations
    equations_data = [
        {
            "equation_number": "Eq. 1",
            "raw_text": "Attention(Q, K, V) = softmax(Q * K^T / sqrt(d_k)) * V",
            "latex": r"\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V",
            "page_number": 4,
            "surrounding_context": "We compute the attention function on a set of queries simultaneously, packed together into a matrix Q."
        },
        {
            "equation_number": "Eq. 2",
            "raw_text": "MultiHead(Q, K, V) = Concat(head_1, ..., head_h) * W^O",
            "latex": r"\text{MultiHead}(Q, K, V) = \text{Concat}(\text{head}_1, \dots, \text{head}_h)W^O",
            "page_number": 5,
            "surrounding_context": "Multi-head attention allows the model to jointly attend to information from different representation subspaces at different positions."
        },
        {
            "equation_number": "Eq. 3",
            "raw_text": "FFN(x) = max(0, xW1 + b1)W2 + b2",
            "latex": r"\text{FFN}(x) = \max(0, xW_1 + b_1)W_2 + b_2",
            "page_number": 5,
            "surrounding_context": "Each of the layers in our encoder and decoder contains a fully connected feed-forward network, applied to each position separately and identically."
        },
        {
            "equation_number": "Eq. 4",
            "raw_text": "PE(pos, 2i) = sin(pos / 10000^(2i/d_model))",
            "latex": r"PE_{(pos, 2i)} = \sin\left(\frac{pos}{10000^{2i/d_{\text{model}}}}\right)",
            "page_number": 6,
            "surrounding_context": "Since our model contains no recurrence and no convolution, in order for the model to make use of the order of the sequence, we must inject information about relative or absolute positions."
        }
    ]
    for eq in equations_data:
        db.add(Equation(
            paper_id=paper.id,
            equation_number=eq["equation_number"],
            raw_text=eq["raw_text"],
            latex=eq["latex"],
            page_number=eq["page_number"],
            surrounding_context=eq["surrounding_context"]
        ))

    # 4. Create Citations
    citations_data = [
        {
            "citation_key": "[1]",
            "title": "Sequence to Sequence Learning with Neural Networks",
            "authors": ["Ilya Sutskever", "Oriol Vinyals", "Quoc V. Le"],
            "year": 2014,
            "venue": "NeurIPS",
            "doi": "10.48550/arXiv.1409.3215",
            "url": "https://arxiv.org/abs/1409.3215",
            "raw_reference": "I. Sutskever, O. Vinyals, and Q. V. Le. Sequence to sequence learning with neural networks. In Advances in Neural Information Processing Systems, pages 3104–3112, 2014.",
            "citation_context": "Used in Section 1 in relation to: 'Pioneered the recurrent encoder-decoder sequence transduction paradigm upon which modern neural translation is grounded.'"
        },
        {
            "citation_key": "[2]",
            "title": "Neural Machine Translation by Jointly Learning to Align and Translate",
            "authors": ["Dzmitry Bahdanau", "Kyunghyun Cho", "Yoshua Bengio"],
            "year": 2015,
            "venue": "ICLR",
            "doi": "10.48550/arXiv.1409.0473",
            "url": "https://arxiv.org/abs/1409.0473",
            "raw_reference": "D. Bahdanau, K. Cho, and Y. Bengio. Neural machine translation by jointly learning to align and translate. In International Conference on Learning Representations (ICLR), 2015.",
            "citation_context": "Used in Section 1 in relation to: 'Attention mechanisms have become an integral part of compelling sequence modeling, allowing modeling of dependencies without regard to distance in the input or output sequences.'"
        },
        {
            "citation_key": "[3]",
            "title": "Long Short-Term Memory",
            "authors": ["Sepp Hochreiter", "Jürgen Schmidhuber"],
            "year": 1997,
            "venue": "Neural Computation",
            "doi": "10.1162/neco.1997.9.8.1735",
            "url": "https://doi.org/10.1162/neco.1997.9.8.1735",
            "raw_reference": "S. Hochreiter and J. Schmidhuber. Long short-term memory. Neural Computation, 9(8):1735–1780, 1997.",
            "citation_context": "Used in Section 1 in relation to: 'Recurrent neural networks, long short-term memory (LSTM) and gated recurrent neural networks in particular, have been firmly established as state of the art in sequence modeling.'"
        },
        {
            "citation_key": "[4]",
            "title": "Convolutional Sequence to Sequence Learning",
            "authors": ["Jonas Gehring", "Michael Auli", "David Grangier", "Denis Yarats", "Yann N. Dauphin"],
            "year": 2017,
            "venue": "ICML",
            "doi": "10.48550/arXiv.1705.03122",
            "url": "https://arxiv.org/abs/1705.03122",
            "raw_reference": "J. Gehring, M. Auli, D. Grangier, D. Yarats, and Y. N. Dauphin. Convolutional sequence to sequence learning. In International Conference on Machine Learning (ICML), pages 1243–1252, 2017.",
            "citation_context": "Used in Section 2 in relation to: 'ConvS2S reduces sequential computation using convolutional building blocks, yet computation for relating two arbitrary positions still grows with distance.'"
        },
        {
            "citation_key": "[5]",
            "title": "Layer Normalization",
            "authors": ["Jimmy Lei Ba", "Jamie Ryan Kiros", "Geoffrey E. Hinton"],
            "year": 2016,
            "venue": "arXiv preprint",
            "doi": "10.48550/arXiv.1607.06450",
            "url": "https://arxiv.org/abs/1607.06450",
            "raw_reference": "J. L. Ba, J. R. Kiros, and G. E. Hinton. Layer normalization. arXiv preprint arXiv:1607.06450, 2016.",
            "citation_context": "Used in Section 3.1 in relation to: 'We employ a residual connection around each of the two sub-layers, followed by layer normalization (LayerNorm(x + Sublayer(x))).'"
        },
        {
            "citation_key": "[6]",
            "title": "Adam: A Method for Stochastic Optimization",
            "authors": ["Diederik P. Kingma", "Jimmy Ba"],
            "year": 2015,
            "venue": "ICLR",
            "doi": "10.48550/arXiv.1412.6980",
            "url": "https://arxiv.org/abs/1412.6980",
            "raw_reference": "D. P. Kingma and J. Ba. Adam: A method for stochastic optimization. In International Conference on Learning Representations (ICLR), 2015.",
            "citation_context": "Used in Section 5.3 in relation to: 'We used the Adam optimizer with beta_1 = 0.9, beta_2 = 0.98 and epsilon = 10^-9.'"
        },
        {
            "citation_key": "[7]",
            "title": "Neural Machine Translation of Rare Words with Subword Units",
            "authors": ["Rico Sennrich", "Barry Haddow", "Alexandra Birch"],
            "year": 2016,
            "venue": "ACL",
            "doi": "10.18653/v1/P16-1162",
            "url": "https://aclanthology.org/P16-1162/",
            "raw_reference": "R. Sennrich, B. Haddow, and A. Birch. Neural machine translation of rare words with subword units. In Proceedings of the 54th Annual Meeting of the Association for Computational Linguistics (ACL), 2016.",
            "citation_context": "Used in Section 5.1 in relation to: 'We used byte-pair encoding with a shared source-target vocabulary of about 37000 tokens for English-to-German translation.'"
        },
        {
            "citation_key": "[8]",
            "title": "Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer",
            "authors": ["Noam Shazeer", "Azalia Mirhoseini", "Krzysztof Maziarz", "Andy Davis", "Quoc V. Le", "Geoffrey E. Hinton", "Jeff Dean"],
            "year": 2017,
            "venue": "ICLR",
            "doi": "10.48550/arXiv.1701.06538",
            "url": "https://arxiv.org/abs/1701.06538",
            "raw_reference": "N. Shazeer, A. Mirhoseini, K. Maziarz, A. Davis, Q. V. Le, G. E. Hinton, and J. Dean. Outrageously large neural networks: The sparsely-gated mixture-of-experts layer. In ICLR, 2017.",
            "citation_context": "Used in Section 3.3 in relation to: 'Position-wise feed-forward networks consist of two linear transformations with a ReLU activation in between, comparable to a kernel size 1 convolution.'"
        }
    ]
    for cit in citations_data:
        db.add(Citation(
            paper_id=paper.id,
            citation_key=cit["citation_key"],
            title=cit["title"],
            authors=cit["authors"],
            year=cit["year"],
            venue=cit["venue"],
            doi=cit["doi"],
            url=cit["url"],
            raw_reference=cit["raw_reference"],
            citation_context=cit["citation_context"]
        ))

    # 5. Create AnalysisJob
    job = AnalysisJob(
        paper_id=paper.id,
        status="COMPLETED",
        current_step="Analysis completed!",
        progress_percentage=100.0,
        started_at=datetime.datetime.utcnow() - datetime.timedelta(days=2),
        completed_at=datetime.datetime.utcnow() - datetime.timedelta(days=2) + datetime.timedelta(minutes=1)
    )
    db.add(job)

    # 6. Create AnalysisResult
    section_overview_dict = {
        "paper_title": "Attention Is All You Need",
        "high_level_summary": (
            "This landmark paper introduces the Transformer, a deep learning architecture that relies entirely on "
            "self-attention mechanisms rather than recurrent or convolutional neural networks. It enables complete "
            "parallelization of sequence processing, significantly reduces training times, and achieves state-of-the-art "
            "translation quality, serving as the architectural foundation for modern large language models."
        ),
        "sections": [
            {
                "section_number": "1",
                "title": "Paper Overview & Problem Statement",
                "what_section_is_about": "Identifies the core bottleneck in sequential neural networks (RNNs, LSTMs) and introduces the attention-only Transformer framework.",
                "main_concepts": ["Sequential Computation Bottleneck", "Encoder-Decoder Framework", "Self-Attention Mechanism"],
                "important_ideas": [
                    "Recurrence forces sequential computation time steps (t_1 -> t_2 -> t_n), making parallelization across GPU cores impossible.",
                    "Long-range dependencies decay exponentially across long sequence distances in RNNs.",
                    "Self-attention allows direct O(1) connection between any two positions regardless of distance."
                ],
                "why_section_matters": "It explains why existing NLP architectures hit a scaling wall and motivates the paradigm shift to parallel attention.",
                "key_takeaway": "Dispensing with recurrence eliminates the sequential bottleneck, enabling massive parallelization during training.",
                "important_terminology": [
                    {"term": "Sequence Transduction", "simple_explanation": "Converting an input sequence (like English words) into an output sequence (like German words)."},
                    {"term": "Recurrence", "simple_explanation": "Processing items one-by-one where each step depends on the memory of the previous step."}
                ],
                "subsections": []
            },
            {
                "section_number": "2",
                "title": "Main Research Problem",
                "what_section_is_about": "Formulates the mathematical challenge of connecting distant input and output tokens efficiently without recurrent hidden states.",
                "main_concepts": ["Path Length Complexity", "Parallel Operations", "Maximum Signal Distance"],
                "important_ideas": [
                    "In CNNs (ByteNet/ConvS2S), relating two distant tokens requires O(n) or O(log n) layers.",
                    "Self-attention connects all pairs of tokens in constant O(1) sequential operations."
                ],
                "why_section_matters": "Shorter computational paths mean gradients backpropagate without vanishing, making training much more stable.",
                "key_takeaway": "Self-attention provides the shortest possible theoretical path length between any pair of tokens in a sequence.",
                "important_terminology": [
                    {"term": "Path Length", "simple_explanation": "The number of forward and backward steps a signal must travel between input and output."}
                ],
                "subsections": []
            },
            {
                "section_number": "3",
                "title": "Methodology & Architecture",
                "what_section_is_about": "Details the 6-layer encoder and 6-layer decoder design using Scaled Dot-Product and Multi-Head Attention.",
                "main_concepts": ["Scaled Dot-Product Attention", "Multi-Head Attention", "Positional Encodings", "Residual Connections"],
                "important_ideas": [
                    "Scaled Dot-Product: Computes attention weights by multiplying Queries with transposed Keys, dividing by sqrt(d_k), and applying softmax.",
                    "Multi-Head: Projects Q, K, V into 8 parallel subspaces (d_k = 64), allowing the model to simultaneously attend to syntax, semantics, and context.",
                    "Positional Encoding: Adds sinusoidal frequency vectors to token embeddings so the network knows word order."
                ],
                "why_section_matters": "Provides the complete structural blueprint replicated by GPT, BERT, Claude, and Llama.",
                "key_takeaway": "Splitting attention into multiple heads enables the model to capture multiple relational perspectives at once.",
                "important_terminology": [
                    {"term": "Query, Key, Value", "simple_explanation": "Analogy to search engines: Query is what you search for, Key is article title tags, Value is article content."}
                ],
                "subsections": []
            },
            {
                "section_number": "4",
                "title": "Key Findings & Empirical Results",
                "what_section_is_about": "Demonstrates dramatic improvements in translation quality (BLEU) and training efficiency on WMT datasets.",
                "main_concepts": ["BLEU Metric", "FLOPs Training Efficiency", "WMT Benchmarks"],
                "important_ideas": [
                    "Achieved 28.4 BLEU on English-to-German, beating the best existing ensembles by 2.0 BLEU.",
                    "Achieved 41.8 BLEU on English-to-French after only 3.5 days of training on 8 P100 GPUs.",
                    "Required a fraction of the training cost of preceding state-of-the-art architectures."
                ],
                "why_section_matters": "Proved that self-attention alone is not just theoretically cleaner, but empirically far superior in accuracy and speed.",
                "key_takeaway": "The Transformer sets a new state of the art while cutting training compute by orders of magnitude.",
                "important_terminology": [
                    {"term": "BLEU Score", "simple_explanation": "A standard numerical benchmark (0 to 100) measuring how closely machine translation matches human translators."}
                ],
                "subsections": []
            },
            {
                "section_number": "5",
                "title": "Contributions, Limitations & Key Takeaways",
                "what_section_is_about": "Summarizes the fundamental scientific innovations and identifies open limitations.",
                "main_concepts": ["Novelty Synthesis", "Quadratic Complexity Limitation", "Universal Sequence Modeling"],
                "important_ideas": [
                    "Contributions: Entirely eliminated recurrence; introduced multi-head scaled attention; established sinusoidal positional representations.",
                    "Limitations: Self-attention scales quadratically O(n^2) with sequence length, making very long documents memory-intensive.",
                    "Takeaways: Highly parallelizable architectures train faster on modern hardware and scale more effectively with data."
                ],
                "why_section_matters": "Establishes the historical impact and sets the stage for future long-context research.",
                "key_takeaway": "Attention Is All You Need proved that attention is a universal computation primitive capable of replacing recurrence.",
                "important_terminology": [
                    {"term": "Quadratic Complexity", "simple_explanation": "Doubling sequence length quadruples the memory and computation required."}
                ],
                "subsections": []
            }
        ]
    }

    math_visuals_dict = {
        "overall_mathematical_intuition": (
            "The mathematical engine of the Transformer replaces step-by-step state propagation with matrix inner products. "
            "By computing dot products between Query and Key vectors, the model measures semantic alignment like an associative memory. "
            "Dividing by the square root of the dimension (sqrt(d_k)) prevents saturation of the softmax gradients in high dimensions."
        ),
        "equations": [
            {
                "equation_id": "eq_attention",
                "equation_number": "Eq. 1",
                "latex": r"\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V",
                "meaning": "Calculates a weighted combination of Value vectors, where weights are determined by the normalized dot-product compatibility between Query and Key vectors.",
                "variables": [
                    {"symbol": "Q", "meaning": "Query matrix (n x d_k)", "role_or_impact": "Represents what the current tokens are searching for in other tokens"},
                    {"symbol": "K", "meaning": "Key matrix (m x d_k)", "role_or_impact": "Represents the indexing features that Queries compare against"},
                    {"symbol": "V", "meaning": "Value matrix (m x d_v)", "role_or_impact": "The actual semantic information aggregated to form the output representation"},
                    {"symbol": "d_k", "meaning": "Dimension of Key/Query vectors (typically 64)", "role_or_impact": "Determines vector size; square root used to scale dot-products to prevent gradient vanishing"}
                ],
                "what_it_calculates": "Computes the full cross-token attention context representation for all tokens simultaneously in parallel matrix multiplications.",
                "why_used": "Enables direct token-to-token information routing in a single layer without requiring information to travel through sequential time steps.",
                "mathematical_intuition": "Like a soft database lookup: the query asks 'who is relevant to me?', the keys answer 'here is how much I match', and softmax normalizes the matches into probabilities summing to 1.0.",
                "parameter_effects": "Larger d_k would cause dot products to grow large in magnitude, pushing softmax into regions with extremely small gradients. Dividing by sqrt(d_k) stabilizes the variance of the dot product to 1.",
                "methodology_connection": "Used in every self-attention layer of the 6-layer encoder and decoder."
            },
            {
                "equation_id": "eq_multihead",
                "equation_number": "Eq. 2",
                "latex": r"\text{MultiHead}(Q, K, V) = \text{Concat}(\text{head}_1, \dots, \text{head}_h)W^O",
                "meaning": "Projects Queries, Keys, and Values into h different lower-dimensional subspaces, computes attention in each independently, and concatenates the outputs.",
                "variables": [
                    {"symbol": "h", "meaning": "Number of parallel attention heads (h = 8)", "role_or_impact": "Allows simultaneous focus on syntactic, positional, and semantic relationships"},
                    {"symbol": "head_i", "meaning": "Individual attention head i", "role_or_impact": "Attention(Q * W_i^Q, K * W_i^K, V * W_i^V)"},
                    {"symbol": "W^O", "meaning": "Output projection weight matrix", "role_or_impact": "Blends multi-head outputs back into the model dimension d_model"}
                ],
                "what_it_calculates": "Combines diverse relational perspectives across representation subspaces into a unified vector.",
                "why_used": "Single-head attention averages across all positions, diluting specific grammatical or contextual links. Multiple heads allow attending to different things at once.",
                "mathematical_intuition": "One head can track verb-object agreement, another pronoun antecedent, and another nearby punctuation.",
                "parameter_effects": "With h=8 and d_model=512, each head operates at d_k = 64, so total compute is identical to single-head attention at full dimension.",
                "methodology_connection": "Forms the primary attention block across all encoder and decoder stacks."
            }
        ],
        "visualizations": [
            {
                "id": "vis_attention_matrix",
                "type": "conceptual",
                "title": "Self-Attention Weight Distribution",
                "description": "Interactive matrix visualization showing how Query and Key dot-products translate into normalized softmax weights across sentence tokens.",
                "is_conceptual": True,
                "nodes_and_edges": {
                    "tokens": ["The", "animal", "didn't", "cross", "the", "street", "because", "it", "was", "too", "tired"],
                    "focus_token": "it",
                    "top_weights": {"animal": 0.62, "street": 0.11, "tired": 0.18, "The": 0.04, "because": 0.05}
                }
            },
            {
                "id": "vis_scaling_function",
                "type": "function",
                "title": "Softmax Gradient Saturation & Scaling Effect",
                "expression": "1 / (1 + exp(-x))",
                "x_range": [-8.0, 8.0],
                "x_label": "Dot Product Magnitude (QK^T)",
                "y_label": "Softmax Activation Derivative",
                "description": "Demonstrates why dividing by sqrt(d_k) is necessary: unscaled high dot products push softmax into saturated flat regions where gradients approach zero.",
                "is_conceptual": False
            }
        ]
    }

    related_research_dict = {
        "related_works": [
            {
                "title": "Sequence to Sequence Learning with Neural Networks",
                "authors": ["Ilya Sutskever", "Oriol Vinyals", "Quoc V. Le"],
                "year": 2014,
                "research_problem": "Mapping variable-length sequences to variable-length sequences using multi-layered LSTMs.",
                "main_contribution": "Introduced the foundational encoder-decoder architecture that translates inputs into fixed thought vectors.",
                "relationship_to_current_paper": "The Transformer retains the high-level encoder-decoder concept but discards recurrent layers completely.",
                "how_current_paper_differs": "Replaces sequential recurrent state transitions with non-sequential self-attention, enabling parallel training.",
                "is_explicitly_mentioned": True
            },
            {
                "title": "Neural Machine Translation by Jointly Learning to Align and Translate",
                "authors": ["Dzmitry Bahdanau", "Kyunghyun Cho", "Yoshua Bengio"],
                "year": 2015,
                "research_problem": "Bottleneck of compressing entire source sentences into a single fixed-length vector in Seq2Seq.",
                "main_contribution": "Introduced additive attention to dynamically weigh encoder states during decoding.",
                "relationship_to_current_paper": "Inspires the attention formulation used by the Transformer.",
                "how_current_paper_differs": "Bahdanau used attention only between encoder and decoder on top of RNNs; the Transformer uses self-attention inside both encoder and decoder without any RNN.",
                "is_explicitly_mentioned": True
            },
            {
                "title": "Convolutional Sequence to Sequence Learning (ConvS2S)",
                "authors": ["Jonas Gehring", "Michael Auli", "David Grangier", "Denis Yarats", "Yann N. Dauphin"],
                "year": 2017,
                "research_problem": "Parallelizing sequence modeling using convolutional neural networks instead of RNNs.",
                "main_contribution": "Showed hierarchical convolutions can parallelize training and achieve competitive translation quality.",
                "relationship_to_current_paper": "Direct competitor at the time of publication aimed at achieving parallelism.",
                "how_current_paper_differs": "ConvS2S requires O(n/k) layers to relate tokens separated by distance n; the Transformer relates them in O(1) constant operations.",
                "is_explicitly_mentioned": True
            }
        ],
        "author_stated_gaps": [
            {
                "gap_type": "Author-Stated Gaps",
                "category": "Computational",
                "title": "Quadratic O(n^2) Computational & Memory Complexity",
                "description": "Computing all-to-all attention dot products requires O(n^2) time and memory, limiting the model's application to very long documents or high-resolution inputs.",
                "reasoning": "Explicitly acknowledged in Section 4: self-attention is restricted when sequence length n is large, requiring restricted attention patterns."
            },
            {
                "gap_type": "Author-Stated Gaps",
                "category": "Generalizability",
                "title": "Extension to Non-Text Modalities (Images, Audio, Video)",
                "description": "The authors state that investigating attention mechanisms on large inputs like images, audio, and video where sequence lengths are huge is an open area.",
                "reasoning": "Explicitly highlighted in the Conclusion as future research directions planned by the authors."
            }
        ],
        "prism_inferred_gaps": [
            {
                "gap_type": "Prism-Inferred Gaps",
                "category": "Methodology",
                "title": "Lack of Inherent Positional Inductive Bias",
                "description": "Because self-attention is permutation-invariant, positional encodings must be manually added to embeddings. Sinusoidal encodings do not easily extrapolate to sequences longer than those seen during training.",
                "reasoning": "Inferred by Prism: The paper only evaluates fixed-length sequences (lengths up to 1024) and does not analyze out-of-distribution context length extrapolation."
            },
            {
                "gap_type": "Prism-Inferred Gaps",
                "category": "Evaluation",
                "title": "Autoregressive Inference KV-Cache Memory Footprint",
                "description": "During generation, keys and values must be cached across all layers for every token generated, creating a substantial GPU VRAM bottleneck during serving.",
                "reasoning": "Inferred by Prism: The paper focuses on training FLOPs and translation BLEU, omitting memory bandwidth and throughput profiling during deployment."
            }
        ],
        "future_directions": [
            {
                "title": "Linear & Sparse Attention Architectures for Extreme Context Windows",
                "description": "Investigate kernelized or sparse attention mechanisms (such as FlashAttention, Linear Attention, or state space models) that reduce attention complexity from O(n^2) to O(n).",
                "potential_impact": "Enables transformers to ingest millions of tokens, whole codebases, or high-resolution multimodal data without GPU memory exhaustion.",
                "target_gap": "Quadratic O(n^2) Computational & Memory Complexity",
                "connection_to_paper": "Directly motivated by Section 4 path length and complexity analysis where authors discuss restricted attention when n exceeds d.",
                "proposed_research_question": "Can kernel-based or block-sparse approximations maintain the BLEU accuracy of full self-attention while reducing memory footprint to O(n)?",
                "suggested_approach": "Benchmark block-sparse attention patterns and low-rank decompositions on sequence lengths from 4k to 128k tokens against the baseline WMT model.",
                "potential_contribution": "Dramatically lowers inference latency and hardware barriers for long-document understanding.",
                "supporting_evidence": "Subsequent foundational papers (Dao et al. FlashAttention 2022, Beltagy et al. Longformer 2020) confirmed this gap and resolved hardware-level memory IO.",
                "confidence_level": "Directly suggested by the authors",
                "source_type": "author_stated"
            },
            {
                "title": "Relative & Rotary Positional Embeddings (RoPE) for Length Generalization",
                "description": "Replace absolute sinusoidal positional encodings with relative angle rotations in complex vector space to enable seamless extrapolation to arbitrary sequence lengths.",
                "potential_impact": "Allows models trained on shorter text lengths to generalize zero-shot to significantly longer contexts without performance collapse.",
                "target_gap": "Lack of Inherent Positional Inductive Bias",
                "connection_to_paper": "Motivated by Section 3.5 where the authors selected sinusoidal encodings under the hypothesis that it would allow extrapolation, which later proved brittle.",
                "proposed_research_question": "Does encoding relative token distance as inner product rotations preserve attention fidelity better than additive positional vectors?",
                "suggested_approach": "Implement complex rotary transformations on Query and Key vectors and evaluate perplexity on sequences 2x-4x longer than training cutoff.",
                "potential_contribution": "Standardizes positional encoding across all contemporary LLM architectures (Llama, Mistral, Gemma).",
                "supporting_evidence": "Su et al. (2021) 'RoFormer: Enhanced Transformer with Rotary Position Embedding' validated that relative rotations eliminate absolute coordinate artifacts.",
                "confidence_level": "Strongly supported by later literature",
                "source_type": "inferred"
            },
            {
                "title": "Quantized KV-Cache and Grouped-Query Attention (GQA) for Edge Deployment",
                "description": "Reduce the memory bandwidth demanded by autoregressive decoder generation by sharing Key and Value heads across multiple Query heads.",
                "potential_impact": "Reduces inference VRAM by 4x-8x, allowing massive models to run smoothly on edge devices and consumer GPUs.",
                "target_gap": "Autoregressive Inference KV-Cache Memory Footprint",
                "connection_to_paper": "Directly builds on the Multi-Head Attention parameterization in Section 3.2 where h=8 heads independently duplicate keys and values.",
                "proposed_research_question": "Can grouped-query attention maintain translation quality while reducing KV-cache cache size by 75%?",
                "suggested_approach": "Group 8 query heads into 2 key-value pairs, fine-tune on WMT benchmarks, and measure tokens-per-second throughput on single consumer GPUs.",
                "potential_contribution": "Makes interactive LLM deployment economically viable and energy-efficient.",
                "supporting_evidence": "Ainslie et al. (2023) 'GQA: Training Generalized Multi-Query Transformer Models' demonstrated near-identical performance with massive memory savings.",
                "confidence_level": "AI-generated research hypothesis",
                "source_type": "external_literature"
            }
        ]
    }

    result = AnalysisResult(
        paper_id=paper.id,
        section_overview=section_overview_dict,
        math_visuals=math_visuals_dict,
        related_research=related_research_dict,
        validation_status={"passed": True, "confidence": 0.98, "issues": []}
    )
    db.add(result)
    await db.commit()
    logger.info(f"Successfully seeded canonical paper '{paper.title}' (ID: {paper.id}) into database!")


async def seed_note_templates(db: AsyncSession) -> None:
    """Seed the 4 built-in read-only structured note templates if not already present."""
    from app.database.models.note_models import NoteTemplate
    from app.services.note_service import SYSTEM_NOTE_PRESETS

    for preset in SYSTEM_NOTE_PRESETS:
        existing = (
            await db.execute(select(NoteTemplate).where(NoteTemplate.id == preset["id"]))
        ).scalar_one_or_none()
        if not existing:
            db.add(
                NoteTemplate(
                    id=preset["id"],
                    user_id=None,
                    name=preset["name"],
                    description=preset["description"],
                    is_system_preset=True,
                    is_default=preset["is_default"],
                    version=1,
                    fields_schema=preset["fields_schema"],
                )
            )
    await db.commit()
