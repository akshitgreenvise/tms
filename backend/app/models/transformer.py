from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Transformer(Base):
    __tablename__ = "transformers"

    id: Mapped[int] = mapped_column(primary_key=True)
    unit_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    capacity_mva: Mapped[float] = mapped_column()
    voltage: Mapped[str] = mapped_column(String(64))
    age_years: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="good")
    substation_id: Mapped[int] = mapped_column(ForeignKey("substations.id"))

    substation: Mapped["Substation"] = relationship(lazy="selectin")
