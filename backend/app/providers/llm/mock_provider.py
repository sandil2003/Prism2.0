from typing import List, Optional, Type, TypeVar
from pydantic import BaseModel

from app.domain.value_objects import ImagePayload, TokenUsage
from app.providers.llm.base import BaseLLMProvider, StructuredResponse
from app.schemas.schemas import (
    ComprehensionDocument,
    ComprehensionSection,
    EquationAnalysis,
    ExecutionPlan,
    FutureDirection,
    MathVisualOutput,
    PlannedSection,
    RelatedWorkItem,
    RelatedWorksGapsOutput,
    ResearchGap,
    SectionAnalysis,
    SectionOverviewOutput,
    TerminologyItem,
    UnifiedAnalysisOutput,
    ValidationResult,
    VariableDefinition,
    VisualizationSpec,
)

T = TypeVar("T", bound=BaseModel)


class MockLLMProvider(BaseLLMProvider):
    """Deterministic Mock LLM Provider returning synthetic responses for testing/offline dev."""

    model_name = "mock-multimodal"

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.2,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> str:
        return f"Mock response (thinking={thinking_mode}) for prompt: {prompt[:100]}..."

    async def generate_structured(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> T:
        model_name = response_model.__name__

        if model_name == "ExecutionPlan":
            profile_tail = (system_prompt or "").split("Target Reader Profile:")[-1].lower()
            is_phd = "academic level=phd" in profile_tail or "familiarity=expert" in profile_tail or "comfort=expert" in profile_tail
            strategy = (
                "Deliver formal architectural synthesis and mathematical rigor calibrated for expert researchers."
                if is_phd
                else "Use intuitive analogies and define foundational deep-learning concepts for undergraduate learners."
            )
            web_queries = (
                []
                if is_phd
                else ["Vanishing gradient problem", "Residual neural network"]
            )
            return ExecutionPlan(
                pedagogical_strategy=strategy,
                planned_sections=[
                    PlannedSection(
                        order=1,
                        title="Research Problem & Degradation Motivation",
                        objective="Explain why deeper plain networks suffer higher training error.",
                        source_section_hints=["Introduction"],
                    ),
                    PlannedSection(
                        order=2,
                        title="Residual Learning Architecture",
                        objective="Walk through identity shortcuts and projection shortcuts.",
                        source_section_hints=["Deep Residual Learning"],
                    ),
                    PlannedSection(
                        order=3,
                        title="Mathematical Intuition Behind Residual Optimization",
                        objective="Clarify why optimizing F(x) = H(x) - x is easier than H(x).",
                        source_section_hints=["Deep Residual Learning"],
                    ),
                    PlannedSection(
                        order=4,
                        title="Empirical Results on ImageNet & COCO",
                        objective="Summarize key benchmark gains and computational complexity.",
                        source_section_hints=["Experiments"],
                    ),
                    PlannedSection(
                        order=5,
                        title="Limitations & Future Directions",
                        objective="Highlight extreme-depth behavior and follow-up block designs.",
                        source_section_hints=["Experiments", "Conclusion"],
                    ),
                ],
                academic_search_queries=["deep residual learning image recognition", "highway networks skip connections"],
                web_concept_queries=web_queries,
                focus_section_titles=["Introduction", "Deep Residual Learning", "Experiments"],
                key_equations_to_explain=["Eq. 1"],
                math_depth_guidance=(
                    "Present formal residual mapping notation and gradient flow bounds."
                    if is_phd
                    else "Explain every variable intuitively with concrete visual analogies."
                ),
                gap_analysis_focus=["Extreme depth overfitting", "Memory overhead of skip activations"],
            )  # type: ignore

        if model_name == "UnifiedAnalysisOutput":
            comp_doc = await self.generate_structured(
                prompt=prompt,
                response_model=ComprehensionDocument,
                system_prompt=system_prompt,
                temperature=temperature,
                images=images,
                thinking_mode=thinking_mode,
            )
            math_out = await self.generate_structured(
                prompt=prompt,
                response_model=MathVisualOutput,
                system_prompt=system_prompt,
                temperature=temperature,
                images=images,
                thinking_mode=thinking_mode,
            )
            related_out = await self.generate_structured(
                prompt=prompt,
                response_model=RelatedWorksGapsOutput,
                system_prompt=system_prompt,
                temperature=temperature,
                images=images,
                thinking_mode=thinking_mode,
            )
            return UnifiedAnalysisOutput(
                comprehension_document=comp_doc,
                math_visuals=math_out,
                related_research=related_out,
            )  # type: ignore

        if model_name == "ComprehensionDocument":
            profile_tail = (system_prompt or "").split("Target Reader Profile:")[-1].lower()
            is_phd = "academic level=phd" in profile_tail or "familiarity=expert" in profile_tail or "comfort=expert" in profile_tail
            fig_ids = [img.figure_id for img in (images or [])[:2]]
            tone = (
                "Formal architectural synthesis calibrated for specialist researchers."
                if is_phd
                else "Intuitive, analogy-driven walkthrough calibrated for learners new to the topic."
            )
            return ComprehensionDocument(
                paper_title="Deep Residual Learning for Image Recognition",
                executive_takeaway=(
                    f"{tone} Residual shortcuts solve deep network optimization degradation by learning "
                    "delta corrections F(x) = H(x) - x instead of raw unreferenced mappings."
                ),
                sections=[
                    ComprehensionSection(
                        order=1,
                        title="Big Picture & Research Problem",
                        summary=(
                            "Adding more layers to standard deep neural networks unexpectedly increases training "
                            "error (the degradation problem), even without overfitting."
                        ),
                        key_points=[
                            "Addresses why deeper plain networks perform worse than shallower ones.",
                            "Motivation: enable ultra-deep representations (100+ layers) that optimize reliably.",
                        ],
                        figure_ids=fig_ids[:1],
                        terminology=[
                            TerminologyItem(
                                term="Degradation Problem",
                                simple_explanation="Training accuracy drops as more layers are stacked, caused by optimization difficulty rather than overfitting.",
                            )
                        ],
                        source_pages=[1, 2],
                    ),
                    ComprehensionSection(
                        order=2,
                        title="Core Methodology & How It Works",
                        summary=(
                            "Each building block adds a parameter-free identity shortcut connection that bypasses "
                            "two or three convolutional layers, forcing the block to learn only the residual delta."
                        ),
                        key_points=[
                            "Replaces direct mapping H(x) with F(x) + x.",
                            "Zero extra parameters or computational overhead for identity shortcuts.",
                        ],
                        figure_ids=fig_ids,
                        terminology=[
                            TerminologyItem(
                                term="Identity Shortcut",
                                simple_explanation="A direct skip connection passing the unmodified input forward and adding it to the block's output.",
                            )
                        ],
                        source_pages=[3, 4],
                    ),
                    ComprehensionSection(
                        order=3,
                        title="Mathematical & Technical Intuition",
                        summary=(
                            "When an identity mapping is optimal, driving stacked nonlinear weights toward zero "
                            "is far easier for SGD than learning an identity matrix from scratch."
                        ),
                        key_points=[
                            "Core formulation: y = F(x, {W_i}) + x.",
                            "Projection shortcuts W_s*x handle dimension changes across downsampling stages.",
                        ],
                        figure_ids=[],
                        terminology=[
                            TerminologyItem(
                                term="Residual Mapping F(x)",
                                simple_explanation="The difference between the desired output and the input signal.",
                            )
                        ],
                        source_pages=[3, 5],
                    ),
                    ComprehensionSection(
                        order=4,
                        title="Key Findings, Evidence & Related Context",
                        summary=(
                            "On ImageNet, a 152-layer ResNet achieves 3.57% top-5 error while remaining less "
                            "computationally expensive than 16-layer VGG."
                        ),
                        key_points=[
                            "Outperforms plain counterparts and Highway Networks across ImageNet and CIFAR-10.",
                            "Won 1st place on ImageNet detection, localization, COCO detection, and segmentation.",
                        ],
                        figure_ids=fig_ids[1:],
                        terminology=[],
                        source_pages=[6, 7, 8],
                    ),
                    ComprehensionSection(
                        order=5,
                        title="Limitations, Key Takeaways & Future Directions",
                        summary=(
                            "Extreme depths (>1000 layers) still show mild generalization gaps on small datasets "
                            "and motivate improved pre-activation block designs."
                        ),
                        key_points=[
                            "Author-stated limitation: 1202-layer CIFAR-10 model overfits slightly despite low training error.",
                            "Key takeaway: skip connections became the universal backbone of modern deep architectures.",
                        ],
                        figure_ids=[],
                        terminology=[],
                        source_pages=[8, 9],
                    ),
                ],
            )  # type: ignore

        if model_name == "SectionOverviewOutput":
            return SectionOverviewOutput(
                paper_title="Deep Residual Learning for Image Recognition",
                high_level_summary="This paper introduces Residual Networks (ResNets) to train extremely deep neural networks by reformulating layers as learning residual functions with reference to layer inputs.",
                sections=[
                    SectionAnalysis(
                        section_number="1",
                        title="Introduction",
                        what_section_is_about="Discusses the degradation problem in deep networks where accuracy saturates and degrades as network depth increases.",
                        main_concepts=["Deep Networks", "Degradation Problem", "Residual Learning Framework"],
                        important_ideas=[
                            "Deeper networks are harder to optimize due to vanishing/exploding gradients.",
                            "Instead of fitting an underlying mapping H(x), we let stacked layers fit residual mapping F(x) = H(x) - x.",
                        ],
                        why_section_matters="It establishes the core bottleneck preventing deep architectures from scaling.",
                        key_takeaway="Shortcut connections allow signals to flow directly, resolving degradation without added parameters.",
                        important_terminology=[
                            TerminologyItem(term="Degradation Problem", simple_explanation="The unexpected drop in training accuracy when adding more layers to a neural network."),
                            TerminologyItem(term="Shortcut Connection", simple_explanation="A bypass lane that adds the input of a layer directly to its output."),
                        ],
                        subsections=[],
                    ),
                    SectionAnalysis(
                        section_number="3",
                        title="Deep Residual Learning",
                        what_section_is_about="Formulates the mathematical definition of residual blocks and shortcut connections.",
                        main_concepts=["Residual Block", "Identity Mapping", "Projection Shortcuts"],
                        important_ideas=[
                            "F(x, {Wi}) + x can be realized by feedforward networks with identity shortcuts.",
                            "No extra parameter is added, making training efficient.",
                        ],
                        why_section_matters="Gives the explicit structural formulation used in modern deep learning.",
                        key_takeaway="Optimization becomes significantly easier when layers optimize residuals.",
                        important_terminology=[
                            TerminologyItem(term="Identity Mapping", simple_explanation="Passing data through unchanged, like multiplying by 1.")
                        ],
                        subsections=[],
                    ),
                ],
            )  # type: ignore

        if model_name == "MathVisualOutput":
            return MathVisualOutput(
                overall_mathematical_intuition="Residual blocks shift the optimization objective from learning a direct transformation to learning the residual difference, keeping identity transformations naturally accessible.",
                equations=[
                    EquationAnalysis(
                        equation_id="eq_1",
                        equation_number="Eq. 1",
                        latex=r"y = \mathcal{F}(x, \{W_i\}) + x",
                        meaning="The output y is computed as the residual function F plus the identity shortcut input x.",
                        variables=[
                            VariableDefinition(symbol="x", meaning="Input vector to the residual block", role_or_impact="Preserves original signal without attenuation"),
                            VariableDefinition(symbol="y", meaning="Output vector of the residual block", role_or_impact="Combines residual features with original input"),
                            VariableDefinition(symbol="F", meaning="Residual mapping to be learned", role_or_impact="Learns only the delta change"),
                        ],
                        what_it_calculates="Calculates the activated output of a residual block with identity shortcut.",
                        why_used="Ensures gradient backpropagation flows directly to earlier layers without diminishing.",
                        mathematical_intuition="If the optimal transformation is an identity function, the network can simply push the weights of F towards zero.",
                        parameter_effects="As weights in W_i approach 0, y approaches x, preserving layer representations effortlessly.",
                        methodology_connection="Used in every residual block across the 152-layer architecture.",
                    )
                ],
                visualizations=[
                    VisualizationSpec(
                        id="vis_1",
                        type="function",
                        title="Sigmoid Activation vs Identity Flow",
                        expression="1 / (1 + exp(-x))",
                        x_range=[-6.0, 6.0],
                        x_label="Input Signal x",
                        y_label="Activation Output",
                        description="Shows how traditional activation saturates while identity shortcuts preserve magnitude.",
                        is_conceptual=False,
                    ),
                    VisualizationSpec(
                        id="vis_2",
                        type="conceptual",
                        title="Residual Learning Block Flow",
                        description="Conceptual data flow diagram showing input x splitting into F(x) path and identity shortcut before addition.",
                        is_conceptual=True,
                        nodes_and_edges={
                            "nodes": ["Input (x)", "Weight Layer 1", "ReLU", "Weight Layer 2", "Addition (+)", "Output (y)"],
                            "edges": [
                                ["Input (x)", "Weight Layer 1"],
                                ["Weight Layer 1", "ReLU"],
                                ["ReLU", "Weight Layer 2"],
                                ["Weight Layer 2", "Addition (+)"],
                                ["Input (x)", "Addition (+)"],
                                ["Addition (+)", "Output (y)"],
                            ],
                        },
                    ),
                ],
            )  # type: ignore

        if model_name == "RelatedWorksGapsOutput":
            return RelatedWorksGapsOutput(
                related_works=[
                    RelatedWorkItem(
                        title="Very Deep Convolutional Networks for Large-Scale Image Recognition (VGG)",
                        authors=["Karen Simonyan", "Andrew Zisserman"],
                        year=2014,
                        research_problem="Increasing network depth with small (3x3) convolution filters.",
                        main_contribution="Showed depth is critical for visual representations (16-19 layers).",
                        relationship_to_current_paper="ResNet builds directly on VGG architectural principles.",
                        how_current_paper_differs="ResNet overcomes the 20-layer optimization barrier using shortcuts, scaling up to 152 layers.",
                        is_explicitly_mentioned=True,
                    ),
                ],
                author_stated_gaps=[
                    ResearchGap(
                        gap_type="Author-Stated Gaps",
                        category="Limitations",
                        title="Extremely Deep Degradation Beyond 1000 Layers",
                        description="When scaling ResNet to 1202 layers on CIFAR-10, the network experienced mild overfitting despite no degradation during optimization.",
                        reasoning="Explicitly identified in Section 5.2 by the authors when testing upper depth limits.",
                    )
                ],
                prism_inferred_gaps=[
                    ResearchGap(
                        gap_type="Prism-Inferred Gaps",
                        category="Computational",
                        title="High Memory Bandwidth Footprint for Identity Feature Maps",
                        description="Storing feature map activations across 152 layers for backpropagation demands substantial GPU VRAM during training.",
                        reasoning="Inferred by Prism: The paper does not analyze VRAM memory optimization during backpropagation through long identity paths.",
                    )
                ],
                future_directions=[
                    FutureDirection(
                        title="Pre-Activation Residual Blocks",
                        description="Exploring moving Batch Normalization and ReLU before convolution layers to improve gradient flow.",
                        potential_impact="Reduces regularization requirements and enables smooth training of >1000 layer networks.",
                        target_gap="Extremely Deep Degradation Beyond 1000 Layers",
                    )
                ],
            )  # type: ignore

        if model_name == "ValidationResult":
            return ValidationResult(passed=True, confidence=0.96, issues=[], suggested_corrections=[])  # type: ignore

        return response_model()

    async def generate_structured_with_usage(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> StructuredResponse[T]:
        data = await self.generate_structured(
            prompt=prompt,
            response_model=response_model,
            system_prompt=system_prompt,
            temperature=temperature,
            images=images,
            thinking_mode=thinking_mode,
        )
        think_tokens = {"off": 0, "low": 128, "medium": 384, "high": 768}.get(thinking_mode.lower(), 0)
        input_tokens = max(1, len((system_prompt or "").split()) + len(prompt.split())) + len(images or []) * 258
        output_tokens = max(1, len(data.model_dump_json().split()))
        usage = TokenUsage(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            thinking_tokens=think_tokens,
            is_estimated=False,
        )
        return StructuredResponse(data=data, usage=usage, model_name=self.model_name)
