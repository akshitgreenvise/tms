from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class FaultPrediction(Base):
    __tablename__ = "fault_predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    transformer_id: Mapped[int] = mapped_column(ForeignKey("transformers.id"), index=True)
    fault_name: Mapped[str] = mapped_column(String(128))
    probability_pct: Mapped[float] = mapped_column(default=0)
    sort_order: Mapped[int] = mapped_column(default=0)
