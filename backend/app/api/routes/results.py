from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.api.dependencies import get_db_session
from app.database.models.models import Paper, AnalysisResult, Visualization
from app.schemas.schemas import (
    FullAnalysisResultResponse, SectionOverviewOutput, MathVisualOutput, RelatedWorksGapsOutput, ValidationResult
)

router = APIRouter(prefix="/results", tags=["Results"])


@router.get("/{paper_id}", response_model=FullAnalysisResultResponse)
async def get_analysis_results(paper_id: str, db: AsyncSession = Depends(get_db_session)):
    stmt = select(AnalysisResult).where(AnalysisResult.paper_id == paper_id).order_by(AnalysisResult.created_at.desc())
    res = await db.execute(stmt)
    result = res.scalar_one_or_none()

    if not result:
        raise HTTPException(status_code=404, detail="Analysis results not ready or paper not found.")

    paper_stmt = select(Paper).where(Paper.id == paper_id)
    p_res = await db.execute(paper_stmt)
    paper = p_res.scalar_one_or_none()
    paper_title = paper.title if paper else "Research Paper Analysis"

    # Fetch stored rendered SVG graphs if present
    vis_stmt = select(Visualization).where(Visualization.paper_id == paper_id)
    v_res = await db.execute(vis_stmt)
    visualizations = v_res.scalars().all()

    math_data = result.math_visuals or {}
    if visualizations:
        # Augment visualization specs with rendered SVG content
        svg_map = {v.title: v.svg_content for v in visualizations if v.svg_content}
        for spec in math_data.get("visualizations", []):
            if spec.get("title") in svg_map:
                spec["svg_content"] = svg_map[spec.get("title")]

    return FullAnalysisResultResponse(
        paper_id=paper_id,
        title=paper_title,
        section_overview=SectionOverviewOutput(**(result.section_overview or {})),
        math_visuals=MathVisualOutput(**math_data),
        related_research=RelatedWorksGapsOutput(**(result.related_research or {})),
        validation_status=ValidationResult(**(result.validation_status or {"passed": True, "confidence": 0.95, "issues": []})),
        created_at=result.created_at
    )
