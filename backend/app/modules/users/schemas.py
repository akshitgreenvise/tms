from pydantic import BaseModel


class UserAdminOut(BaseModel):
    id: int
    email: str
    full_name: str
    is_active: bool
    organization_name: str | None = None
    org_role: str | None = None
    org_role_level: int = 0
    roles: list[str]
    permissions: list[str]

    model_config = {"from_attributes": True}


class UserStatusUpdate(BaseModel):
    is_active: bool


class UserInviteRequest(BaseModel):
    email: str
    full_name: str = ""
    password: str
    role_name: str


class UserRoleUpdateRequest(BaseModel):
    role_name: str
