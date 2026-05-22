from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class RecommendedAction(Base):
    __tablename__ = "recommended_actions"

    id: Mapped[int] = mapped_column(primary_key=True)
    transformer_id: Mapped[int | None] = mapped_column(ForeignKey("transformers.id"), nullable=True)
    priority: Mapped[int] = mapped_column(Integer, default=1)
    severity: Mapped[str] = mapped_column(String(32), default="")
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    due_label: Mapped[str] = mapped_column(String(64), default="")
