"""Authentication API endpoints supporting JWT, httpOnly cookies, password resets, and profile management."""
import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, EmailStr

from ..auth.dependencies import get_current_user, get_auth_service
from ..auth.models import User, UserCreate, Token, UserResponse
from ..auth.service import AuthService
from ..core.settings import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None


def _set_auth_cookie(response: Response, token_str: str) -> None:
    """Attach httpOnly JWT cookie with safe defaults."""
    is_prod = getattr(settings, "app_env", "development") == "production"
    response.set_cookie(
        key="access_token",
        value=token_str,
        httponly=True,
        secure=is_prod,
        samesite="lax",
        max_age=86400,  # 24 hours
        path="/",
    )


@router.post("/register", response_model=UserResponse)
async def register(
    request: UserCreate,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
):
    """Register a new user account and set auth cookie."""
    try:
        user = auth_service.create_user(
            email=request.email,
            password=request.password,
            full_name=request.full_name,
        )
        token = auth_service.create_token(user)
        _set_auth_cookie(response, token.access_token)

        return UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=user.role.value if hasattr(user.role, "value") else str(user.role),
            is_active=user.is_active,
            created_at=user.created_at,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Registration error: %s", e, exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to register user")


@router.post("/login", response_model=Token)
async def login(
    request: LoginRequest,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
):
    """Authenticate with email and password to receive token and set httpOnly cookie."""
    user = auth_service.authenticate(request.email, request.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = auth_service.create_token(user)
    _set_auth_cookie(response, token.access_token)
    return token


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Retrieve current authenticated user profile."""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role),
        is_active=current_user.is_active,
        created_at=current_user.created_at,
    )


@router.put("/profile", response_model=UserResponse)
async def update_profile(
    request: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
):
    """Update current user profile name or email."""
    try:
        updated = auth_service.update_user_profile(
            user_id=current_user.id,
            full_name=request.full_name,
            email=request.email,
        )
        return UserResponse(
            id=updated.id,
            email=updated.email,
            full_name=updated.full_name,
            role=updated.role.value if hasattr(updated.role, "value") else str(updated.role),
            is_active=updated.is_active,
            created_at=updated.created_at,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error("Profile update error: %s", e, exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to update profile")


@router.post("/change-password")
async def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
):
    """Change the authenticated user's password."""
    success = auth_service.change_password(
        user_id=current_user.id,
        current_password=request.current_password,
        new_password=request.new_password,
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    return {"success": True, "message": "Password updated successfully"}


@router.post("/forgot-password")
async def forgot_password(
    request: ForgotPasswordRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    """Generate signed reset token and dispatch instructions while preserving anti-enumeration response."""
    _ = auth_service.create_password_reset_token_for_user(request.email)
    return {
        "success": True,
        "message": "If an account with that email exists, reset instructions have been dispatched.",
    }


@router.post("/reset-password")
async def reset_password(
    request: ResetPasswordRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    """Validate single-use reset token and update password."""
    success = auth_service.reset_password_with_token(
        token=request.token,
        new_password=request.new_password,
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid, expired, or already-used password reset token. Please request a new link.",
        )
    return {"success": True, "message": "Password has been successfully reset. You may now sign in with your new password."}


@router.post("/logout")
async def logout(response: Response, current_user: User = Depends(get_current_user)):
    """Logout current session and clear auth cookie."""
    response.delete_cookie(key="access_token", path="/")
    return {"success": True, "message": "Successfully logged out"}
