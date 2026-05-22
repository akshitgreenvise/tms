from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.branding import find_client_logo_url
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_password,
    verify_refresh_token,
)
from app.models.membership import Membership
from app.models.rbac import Role
from app.models.user import User
from app.modules.auth.schemas import BrandingOut, LoginRequest, RefreshRequest, TokenResponse, UserOut

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account disabled")
    return TokenResponse(
        access_token=create_access_token(user.email),
        refresh_token=create_refresh_token(user.email),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    try:
        payload = verify_refresh_token(body.refresh_token)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    email = payload.get("sub")
    result = await db.execute(select(User).where(User.email == email, User.is_active.is_(True)))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return TokenResponse(
        access_token=create_access_token(user.email),
        refresh_token=create_refresh_token(user.email),
    )


@router.get("/branding", response_model=BrandingOut)
async def branding(email: str, db: AsyncSession = Depends(get_db)) -> BrandingOut:
    normalized_email = email.strip().lower()
    if not normalized_email:
        return BrandingOut()

    result = await db.execute(
        select(User)
        .where(User.email == normalized_email)
        .options(selectinload(User.membership).selectinload(Membership.organization))
    )
    user = result.scalar_one_or_none()

    if user is None and "@" in normalized_email:
        parts = normalized_email.split("@", 1)
        domain = parts[1]
        # Avoid fallback branding for common public email providers
        if domain in ("gmail.com", "outlook.com", "yahoo.com", "hotmail.com", "icloud.com"):
            return BrandingOut()
        result = await db.execute(
            select(User)
            .where(User.email.like(f"%@{domain}"))
            .options(selectinload(User.membership).selectinload(Membership.organization))
            .limit(1)
        )
        user = result.scalar_one_or_none()

    membership = user.membership if user else None
    org = membership.organization if membership else None
    if not org:
        return BrandingOut()

    logo = find_client_logo_url(org.slug, org.logo_url)

    return BrandingOut(
        organization_name=org.name,
        logo_url=logo,
    )


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)) -> UserOut:
    membership = user.membership
    org = membership.organization if membership and membership.organization else None
    logo = None
    if org:
        logo = find_client_logo_url(org.slug, org.logo_url)

    return UserOut(
        email=user.email,
        full_name=user.full_name,
        roles=user.role_names,
        permissions=sorted(user.permission_codes),
        organization_name=org.name if org else None,
        organization_logo_url=logo,
        license_plan=org.license.plan_name if org and org.license else None,
        license_status=org.license.status if org and org.license else None,
        seat_limit=org.license.seat_limit if org and org.license else None,
        org_role=membership.role_name if membership else None,
        org_role_level=membership.role_level if membership else 0,
        can_manage_users=membership.role_level >= 80 if membership else False,
    )
