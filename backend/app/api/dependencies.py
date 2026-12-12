from typing import AsyncGenerator, Optional
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import ICacheService, get_cache_service
from app.core.encryption import ISecretCipher, build_secret_cipher
from app.core.security import TokenManager
from app.database.models.models import User
from app.database.session import AsyncSessionLocal
from app.repositories.analysis_result_repository import (
    IAnalysisResultRepository,
    SqlAlchemyAnalysisResultRepository,
)
from app.repositories.api_key_repository import IUserApiKeyRepository, SqlAlchemyUserApiKeyRepository
from app.repositories.bank_repository import IBankRepository, SqlAlchemyBankRepository
from app.repositories.citation_repository import ICitationRepository, SqlAlchemyCitationRepository
from app.repositories.job_repository import IJobRepository, SqlAlchemyJobRepository
from app.repositories.note_repository import INoteRepository, SqlAlchemyNoteRepository
from app.repositories.paper_repository import IPaperRepository, SqlAlchemyPaperRepository
from app.repositories.project_repository import IProjectRepository, SqlAlchemyProjectRepository
from app.repositories.usage_repository import IUsageRepository, SqlAlchemyUsageRepository
from app.repositories.user_repository import IUserRepository, SqlAlchemyUserRepository
from app.services.api_key_service import (
    DefaultProviderKeyValidator,
    IProviderKeyValidator,
    IUserApiKeyService,
    UserApiKeyService,
)
from app.services.auth_service import AuthService, IAuthService, IOAuthProvider, StubOAuthProvider
from app.services.bank_service import BankService, IBankService
from app.services.note_service import INoteService, NoteService
from app.services.paper_service import IPaperService, PaperService
from app.services.profile_service import IProfileService, ProfileService
from app.services.project_service import IProjectService, ProjectService
from app.services.results_service import AnalysisResultsService, IAnalysisResultsService
from app.services.storage.file_storage_service import IFileStorageService, build_file_storage_service
from app.services.usage_service import IUsageService, UsageService
from app.workers.dispatcher import IJobDispatcher, build_job_dispatcher

_bearer_scheme = HTTPBearer(auto_error=False)
_token_manager = TokenManager()


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provide an asynchronous database session with auto commit/rollback."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def get_cache() -> ICacheService:
    return get_cache_service()


def get_file_storage_service() -> IFileStorageService:
    return build_file_storage_service()


def get_job_dispatcher() -> IJobDispatcher:
    return build_job_dispatcher()


def get_oauth_provider() -> IOAuthProvider:
    return StubOAuthProvider()


def get_secret_cipher() -> ISecretCipher:
    return build_secret_cipher()


def get_provider_key_validator() -> IProviderKeyValidator:
    return DefaultProviderKeyValidator()


def get_user_repository(db: AsyncSession = Depends(get_db_session)) -> IUserRepository:
    return SqlAlchemyUserRepository(db)


def get_bank_repository(db: AsyncSession = Depends(get_db_session)) -> IBankRepository:
    return SqlAlchemyBankRepository(db)


def get_paper_repository(db: AsyncSession = Depends(get_db_session)) -> IPaperRepository:
    return SqlAlchemyPaperRepository(db)


def get_job_repository(db: AsyncSession = Depends(get_db_session)) -> IJobRepository:
    return SqlAlchemyJobRepository(db)


def get_citation_repository(db: AsyncSession = Depends(get_db_session)) -> ICitationRepository:
    return SqlAlchemyCitationRepository(db)


def get_analysis_result_repository(db: AsyncSession = Depends(get_db_session)) -> IAnalysisResultRepository:
    return SqlAlchemyAnalysisResultRepository(db)


def get_project_repository(db: AsyncSession = Depends(get_db_session)) -> IProjectRepository:
    return SqlAlchemyProjectRepository(db)


def get_note_repository(db: AsyncSession = Depends(get_db_session)) -> INoteRepository:
    return SqlAlchemyNoteRepository(db)


def get_usage_repository(db: AsyncSession = Depends(get_db_session)) -> IUsageRepository:
    return SqlAlchemyUsageRepository(db)


def get_api_key_repository(db: AsyncSession = Depends(get_db_session)) -> IUserApiKeyRepository:
    return SqlAlchemyUserApiKeyRepository(db)


def get_auth_service(
    user_repo: IUserRepository = Depends(get_user_repository),
    cache: ICacheService = Depends(get_cache),
) -> IAuthService:
    return AuthService(user_repo=user_repo, cache=cache)


def get_profile_service(
    user_repo: IUserRepository = Depends(get_user_repository),
) -> IProfileService:
    return ProfileService(user_repo=user_repo)


def get_bank_service(
    bank_repo: IBankRepository = Depends(get_bank_repository),
    storage: IFileStorageService = Depends(get_file_storage_service),
) -> IBankService:
    return BankService(bank_repo=bank_repo, storage=storage)


def get_paper_service(
    paper_repo: IPaperRepository = Depends(get_paper_repository),
    job_repo: IJobRepository = Depends(get_job_repository),
    citation_repo: ICitationRepository = Depends(get_citation_repository),
    storage_service: IFileStorageService = Depends(get_file_storage_service),
    bank_repo: IBankRepository = Depends(get_bank_repository),
) -> IPaperService:
    return PaperService(
        paper_repo=paper_repo,
        job_repo=job_repo,
        citation_repo=citation_repo,
        storage_service=storage_service,
        bank_repo=bank_repo,
    )


def get_results_service(
    results_repo: IAnalysisResultRepository = Depends(get_analysis_result_repository),
    paper_repo: IPaperRepository = Depends(get_paper_repository),
    job_repo: IJobRepository = Depends(get_job_repository),
    storage_service: IFileStorageService = Depends(get_file_storage_service),
    cache: ICacheService = Depends(get_cache),
) -> IAnalysisResultsService:
    return AnalysisResultsService(
        results_repo=results_repo,
        paper_repo=paper_repo,
        job_repo=job_repo,
        storage_service=storage_service,
        cache=cache,
    )


def get_project_service(
    project_repo: IProjectRepository = Depends(get_project_repository),
    paper_repo: IPaperRepository = Depends(get_paper_repository),
) -> IProjectService:
    return ProjectService(project_repo=project_repo, paper_repo=paper_repo)


def get_note_service(
    note_repo: INoteRepository = Depends(get_note_repository),
    paper_repo: IPaperRepository = Depends(get_paper_repository),
    project_repo: IProjectRepository = Depends(get_project_repository),
) -> INoteService:
    return NoteService(note_repo=note_repo, paper_repo=paper_repo, project_repo=project_repo)


def get_usage_service(
    usage_repo: IUsageRepository = Depends(get_usage_repository),
    cache: ICacheService = Depends(get_cache),
) -> IUsageService:
    return UsageService(usage_repo=usage_repo, cache=cache)


def get_api_key_service(
    api_key_repo: IUserApiKeyRepository = Depends(get_api_key_repository),
    cipher: ISecretCipher = Depends(get_secret_cipher),
    validator: IProviderKeyValidator = Depends(get_provider_key_validator),
) -> IUserApiKeyService:
    return UserApiKeyService(repo=api_key_repo, cipher=cipher, validator=validator)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    user_repo: IUserRepository = Depends(get_user_repository),
    cache: ICacheService = Depends(get_cache),
) -> User:
    """Validate Bearer JWT access token, check Redis JTI revocation, and return User."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")

    try:
        payload = _token_manager.decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired access token.")

    jti = payload.get("jti")
    if jti and await cache.get(f"auth:revoked_jti:{jti}"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has been revoked.")

    user = await user_repo.get_by_id(str(payload["sub"]))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found.")
    return user
