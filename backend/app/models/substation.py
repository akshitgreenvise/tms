from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Substation(Base):
    __tablename__ = "substations"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    voltage: Mapped[str] = mapped_column(String(64))
    grid_zone: Mapped[str] = mapped_column(String(128), default="")
    mqtt_prefix: Mapped[str] = mapped_column(String(128), default="substation/alpha")
