from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.dependencies import require_org_role
from app.core.org_access import can_manage_role, org_role_level, org_role_names
from app.core.security import hash_password
from app.models.membership import Membership
from app.models.rbac import Role
from app.models.user import User
from app.modules.users.schemas import UserAdminOut, UserInviteRequest, UserRoleUpdateRequest, UserStatusUpdate

router = APIRouter(prefix="/api/v1/users", tags=["users"])


async def _get_user_with_membership(db: AsyncSession, user_id: int) -> User | None:
    result = await db.execute(
        select(User)
        .options(
            selectinload(User.roles).selectinload(Role.permissions),
            selectinload(User.membership).selectinload(Membership.organization),
        )
        .where(User.id == user_id)
    )
    return result.scalar_one_or_none()


def _to_out(user: User) -> UserAdminOut:
    membership = user.membership
    return UserAdminOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        organization_name=membership.organization.name if membership and membership.organization else None,
        org_role=membership.role_name if membership else None,
        org_role_level=membership.role_level if membership else 0,
        roles=user.role_names,
        permissions=sorted(user.permission_codes),
    )


@router.get("", response_model=list[UserAdminOut])
async def list_users(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_org_role(80)),
) -> list[UserAdminOut]:
    membership = current_user.membership
    result = await db.execute(
        select(User)
        .options(
            selectinload(User.roles).selectinload(Role.permissions),
            selectinload(User.membership).selectinload(Membership.organization),
        )
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.organization_id == membership.organization_id)
        .order_by(User.email)
    )
    return [_to_out(user) for user in result.scalars().all()]


@router.post("", response_model=UserAdminOut, status_code=status.HTTP_201_CREATED)
async def invite_user(
    body: UserInviteRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_org_role(80)),
) -> UserAdminOut:
    membership = current_user.membership
    if membership is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No organization membership")
    if body.role_name not in org_role_names():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid organization role")
    target_level = org_role_level(body.role_name)
    if not can_manage_role(membership.role_level, target_level):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only create the next lower role")

    existing = await db.execute(select(User).where(User.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User already exists")

    role_name = "super_admin" if body.role_name == "super_admin" else body.role_name
    role_result = await db.execute(select(Role).where(Role.name == role_name))
    global_role = role_result.scalar_one_or_none()
    if global_role is None:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Global role not configured")

    user = User(
        email=body.email.strip().lower(),
        full_name=body.full_name.strip(),
        hashed_password=hash_password(body.password),
        roles=[global_role],
    )
    db.add(user)
    await db.flush()

    db.add(
        Membership(
            organization_id=membership.organization_id,
            user_id=user.id,
            role_name=body.role_name,
            role_level=target_level,
            is_owner=False,
        )
    )
    await db.commit()
    await db.refresh(user)
    await db.refresh(user, attribute_names=["roles", "membership"])
    user = await _get_user_with_membership(db, user.id) or user
    return _to_out(user)


@router.patch("/{user_id}/status", response_model=UserAdminOut)
async def update_status(
    user_id: int,
    body: UserStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_org_role(80)),
) -> UserAdminOut:
    user = await _get_user_with_membership(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    actor_membership = current_user.membership
    target_membership = user.membership
    if actor_membership is None or target_membership is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Missing organization membership")
    if actor_membership.organization_id != target_membership.organization_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cross-organization updates are not allowed")
    if user.id == current_user.id and not body.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot deactivate your own account")
    if target_membership.role_level >= actor_membership.role_level:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only manage people below you")
    user.is_active = body.is_active
    await db.commit()
    return _to_out(await _get_user_with_membership(db, user_id) or user)


@router.patch("/{user_id}/role", response_model=UserAdminOut)
async def update_role(
    user_id: int,
    body: UserRoleUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_org_role(80)),
) -> UserAdminOut:
    user = await _get_user_with_membership(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    actor_membership = current_user.membership
    target_membership = user.membership
    if actor_membership is None or target_membership is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Missing organization membership")
    if actor_membership.organization_id != target_membership.organization_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cross-organization updates are not allowed")
    if body.role_name not in org_role_names():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid organization role")
    new_level = org_role_level(body.role_name)
    if not can_manage_role(actor_membership.role_level, new_level):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only assign the next lower role")
    if target_membership.role_level >= actor_membership.role_level:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only manage people below you")

    role_name = "super_admin" if body.role_name == "super_admin" else body.role_name
    role_result = await db.execute(select(Role).where(Role.name == role_name))
    global_role = role_result.scalar_one_or_none()
    if global_role is None:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Global role not configured")

    user.roles = [global_role]
    target_membership.role_name = body.role_name
    target_membership.role_level = new_level
    await db.commit()
    return _to_out(await _get_user_with_membership(db, user_id) or user)
