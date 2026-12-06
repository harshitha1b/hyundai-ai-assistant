from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.auth import UserRegisterRequest, UserUpdateRequest


def get_user_by_email(db: Session, email: str) -> User | None:
    """Fetch a user by normalized email address."""
    stmt = select(User).where(User.email == email.strip().lower())
    return db.scalar(stmt)


def get_user_by_id(db: Session, user_id: int) -> User | None:
    """Fetch a user by primary key."""
    stmt = select(User).where(User.id == user_id)
    return db.scalar(stmt)


def register_user(db: Session, payload: UserRegisterRequest) -> User:
    """Create a new user after checking email uniqueness."""
    existing = get_user_by_email(db, payload.email)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    user = User(
        name=payload.name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    """Validate email and password and return the authenticated user."""
    user = get_user_by_email(db, email)
    if user is None or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def update_user_profile(db: Session, user: User, payload: UserUpdateRequest) -> User:
    """Update profile name and/or password for the current user."""
    if payload.name is not None:
        user.name = payload.name

    if payload.new_password is not None:
        if not payload.current_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is required to set a new password.",
            )
        if not verify_password(payload.current_password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect.",
            )
        user.hashed_password = hash_password(payload.new_password)

    db.add(user)
    db.commit()
    db.refresh(user)
    return user
