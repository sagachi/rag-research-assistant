from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password, create_access_token
from app.core.dependencies import get_current_user
from app.core.config import settings
from app.core.limiter import limiter
from app.models.database import get_db, User
from app.models.schemas import UserCreate, UserResponse, LoginRequest

router = APIRouter(prefix="/auth", tags=["auth"])

COOKIE_NAME = "access_token"

IS_PRODUCTION = settings.ENVIRONMENT == "production"
COOKIE_SECURE = IS_PRODUCTION
COOKIE_SAMESITE = "none" if IS_PRODUCTION else "lax"

# A pre-computed bcrypt hash of a random string (not a real password).
# We run verify_password against this when no user is found, so a
# login attempt for a nonexistent email takes the same amount of time
# as one for a real email.
DUMMY_HASH = "$2b$12$CwTycUXWue0Thq9StjUM0uJ8k5Nv0dQoQ7z0AjZAJVJZOF4v.Vhb2"


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.AUTH_REGISTER_RATE_LIMIT)
def register(request: Request, user_in: UserCreate, db: Session = Depends(get_db)):
    """
    Creates a new user account
    """
    existing = db.query(User).filter(User.email == user_in.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists"
        )

    user = User(
        email=user_in.email,
        hashed_password=hash_password(user_in.password)
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return user


@router.post("/login", response_model=UserResponse)
@limiter.limit(settings.AUTH_LOGIN_RATE_LIMIT)
def login(request: Request, credentials: LoginRequest, response: Response, db: Session = Depends(get_db)):
    """
    Verifies email/password, then sets a signed JWT as an httpOnly
    cookie on the response. The browser will automatically send this
    cookie back on every subsequent request to the backend.
    """
    user = db.query(User).filter(User.email == credentials.email).first()

    # Always run verify_password, even when no user was found.
    hashed_password = user.hashed_password if user else DUMMY_HASH
    password_valid = verify_password(credentials.password, hashed_password)

    if not user or not password_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )

    token = create_access_token(data={"sub": str(user.id)})

    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        samesite=COOKIE_SAMESITE,
        secure=COOKIE_SECURE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/"
    )

    return user


@router.post("/logout")
def logout(response: Response):
    """Clears the auth cookie. Frontend should redirect to /login after calling this."""
    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
        samesite=COOKIE_SAMESITE,
        secure=COOKIE_SECURE,
    )
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Returns the currently logged-in user. Used by the frontend on page load to check auth state."""
    return current_user
