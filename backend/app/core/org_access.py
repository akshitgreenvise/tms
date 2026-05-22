from fastapi import Depends, HTTPException, status

from app.core.dependencies import get_current_user
from app.models.user import User

ORG_ROLE_LEVELS = {
    "super_admin": 100,
    "admin": 80,
    "engineer": 60,
    "operator": 40,
    "viewer": 20,
}


def org_role_level(role_name: str | None) -> int:
    if not role_name:
        return 0
    return ORG_ROLE_LEVELS.get(role_name, 0)


def org_role_name_from_level(level: int) -> str:
    for name, value in ORG_ROLE_LEVELS.items():
        if value == level:
            return name
    raise ValueError(f"Unknown org role level: {level}")


def org_role_names() -> list[str]:
    return list(ORG_ROLE_LEVELS.keys())


def require_org_role(min_level: int):
    async def checker(user: User = Depends(get_current_user)) -> User:
        membership = user.membership
        if membership is None:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No organization membership")
        if membership.role_level < min_level:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient organization role")
        return user

    return checker


def can_manage_role(actor_level: int, target_level: int) -> bool:
    return target_level < actor_level and actor_level - target_level <= 20
