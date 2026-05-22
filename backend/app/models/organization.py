from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    logo_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    license: Mapped["OrganizationLicense"] = relationship(back_populates="organization", uselist=False, lazy="selectin")
    memberships: Mapped[list["Membership"]] = relationship(back_populates="organization", lazy="selectin")


class OrganizationLicense(Base):
    __tablename__ = "organization_licenses"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), unique=True, index=True)
    plan_name: Mapped[str] = mapped_column(String(64), default="enterprise")
    seat_limit: Mapped[int] = mapped_column(Integer, default=50)
    status: Mapped[str] = mapped_column(String(32), default="active")

    organization: Mapped[Organization] = relationship(back_populates="license", lazy="selectin")
