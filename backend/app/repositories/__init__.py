from app.repositories.base_repository import IRepository, SqlAlchemyBaseRepository
from app.repositories.paper_repository import IPaperRepository, SqlAlchemyPaperRepository
from app.repositories.job_repository import IJobRepository, SqlAlchemyJobRepository
from app.repositories.citation_repository import ICitationRepository, SqlAlchemyCitationRepository
from app.repositories.analysis_result_repository import (
    IAnalysisResultRepository,
    SqlAlchemyAnalysisResultRepository,
)

__all__ = [
    "IRepository",
    "SqlAlchemyBaseRepository",
    "IPaperRepository",
    "SqlAlchemyPaperRepository",
    "IJobRepository",
    "SqlAlchemyJobRepository",
    "ICitationRepository",
    "SqlAlchemyCitationRepository",
    "IAnalysisResultRepository",
    "SqlAlchemyAnalysisResultRepository",
]
