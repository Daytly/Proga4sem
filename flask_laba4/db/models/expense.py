from sqlalchemy import Integer, String, Float
from sqlalchemy.orm import Mapped, mapped_column

from flask_laba4.db.models import Base


class Expense(Base):
    __tablename__ = "expenses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device: Mapped[str] = mapped_column(String(100), nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
