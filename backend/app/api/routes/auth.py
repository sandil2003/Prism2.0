import uuid
import secrets
from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import Optional

from app.api.dependencies import get_db_session
from app.database.models.models import User
from app.schemas.schemas import UserCreate, UserLogin, UserResponse, AuthResponse
from app.core.security import hash_password, verify_password
from app.core.logging import logger

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db_session)
):
    """Create a new user account."""
    clean_email = user_in.email.strip().lower()
    
    # Check if user with this email already exists
    stmt = select(User).where(User.email == clean_email)
    result = await db.execute(stmt)
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists. Please sign in instead."
        )

    # Hash the password
    hashed = hash_password(user_in.password)

    # Create new User entity
    new_user = User(
        id=str(uuid.uuid4()),
        email=clean_email,
        name=user_in.name.strip(),
        hashed_password=hashed,
        affiliation=user_in.affiliation.strip() if user_in.affiliation else None,
        primary_field=user_in.primary_field.strip() if user_in.primary_field else None,
        newsletter_subscribed=user_in.newsletter_subscribed if user_in.newsletter_subscribed is not None else True
    )

    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    logger.info(f"New user registered: {new_user.email} (ID: {new_user.id})")

    # Generate session access token
    access_token = secrets.token_urlsafe(32)

    return AuthResponse(
        user=UserResponse(
            id=new_user.id,
            name=new_user.name,
            email=new_user.email,
            affiliation=new_user.affiliation,
            primary_field=new_user.primary_field,
            newsletter_subscribed=new_user.newsletter_subscribed,
            created_at=new_user.created_at
        ),
        access_token=access_token,
        token_type="bearer"
    )


@router.post("/login", response_model=AuthResponse)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db_session)
):
    """Authenticate user with email and password."""
    clean_email = credentials.email.strip().lower()

    stmt = select(User).where(User.email == clean_email)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if not user or not user.hashed_password or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    logger.info(f"User logged in: {user.email}")
    access_token = secrets.token_urlsafe(32)

    return AuthResponse(
        user=UserResponse(
            id=user.id,
            name=user.name,
            email=user.email,
            affiliation=user.affiliation,
            primary_field=user.primary_field,
            newsletter_subscribed=user.newsletter_subscribed,
            created_at=user.created_at
        ),
        access_token=access_token,
        token_type="bearer"
    )
