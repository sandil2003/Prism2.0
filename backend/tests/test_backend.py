import pytest
from app.services.document_parser.pdf_parser import PDFParser, ParsedDocument, ParsedSection
from app.services.chunking.smart_chunker import SmartChunker
from app.services.visualization.graph_generator import GraphGenerator
from app.schemas.schemas import VisualizationSpec, SectionOverviewOutput
from app.providers.llm.mock_provider import MockLLMProvider

def test_pdf_parser_structure():
    doc = ParsedDocument(
        title="Test Paper",
        authors=["Author A"],
        abstract="Test Abstract",
        page_count=2,
        sections=[
            ParsedSection("1", "Introduction", 1, 1, "This is the introduction text."),
            ParsedSection("2", "Methodology", 1, 1, "This is the methodology section with equations.")
        ],
        raw_text="Test paper raw text...",
        equations=[{"equation_number": "Eq. 1", "latex": r"y = x^2"}],
        citations=[{"citation_key": "[1]", "title": "Cited Work 1"}]
    )
    assert doc.title == "Test Paper"
    assert len(doc.sections) == 2
    assert len(doc.equations) == 1

def test_smart_chunker():
    doc = ParsedDocument(
        title="Chunking Test",
        authors=[],
        abstract="",
        page_count=1,
        sections=[
            ParsedSection("1", "Section 1", 1, 1, "Paragraph 1\n\nParagraph 2\n\nParagraph 3")
        ],
        raw_text="...",
        equations=[],
        citations=[]
    )
    chunks = SmartChunker.chunk_document(doc, target_chunk_words=100)
    assert len(chunks) > 0
    assert "Section 1" in chunks[0].section_title

def test_graph_generator_rendering():
    spec = VisualizationSpec(
        id="vis_test",
        type="function",
        title="Sigmoid Curve Test",
        expression="1 / (1 + exp(-x))",
        x_range=[-5.0, 5.0],
        x_label="x",
        y_label="f(x)",
        description="Testing spec graph generation",
        is_conceptual=False
    )
    file_path, svg_str = GraphGenerator.render_visualization(spec)
    assert file_path is not None
    assert "<svg" in svg_str

@pytest.mark.asyncio
async def test_mock_llm_provider_structured():
    provider = MockLLMProvider()
    result = await provider.generate_structured("Analyze section", SectionOverviewOutput)
    assert result.paper_title is not None
    assert len(result.sections) > 0
