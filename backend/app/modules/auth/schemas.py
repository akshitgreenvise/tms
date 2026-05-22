from pydantic import BaseModel, field_validator


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class BrandingOut(BaseModel):
    organization_name: str | None = None
    logo_url: str | None = None

    model_config = {"from_attributes": True}


class UserOut(BaseModel):
    email: str
    full_name: str
    roles: list[str]
    permissions: list[str]
    organization_name: str | None = None
    organization_logo_url: str | None = None
    license_plan: str | None = None
    license_status: str | None = None
    seat_limit: int | None = None
    org_role: str | None = None
    org_role_level: int = 0
    can_manage_users: bool = False

    model_config = {"from_attributes": True}
