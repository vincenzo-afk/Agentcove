from datetime import datetime

from sqlalchemy import DateTime, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Crash(Base):
    """One fault of the site, however often it happened. Nothing in it says who met it."""

    __tablename__ = "crashes"
    key: Mapped[str] = mapped_column(Text, primary_key=True)  # a hash of kind, message and place
    kind: Mapped[str] = mapped_column(Text, nullable=False)  # browser | page | server | timer
    message: Mapped[str] = mapped_column(Text, nullable=False)
    place: Mapped[str] = mapped_column(Text, nullable=False)  # file and line, or the route
    path: Mapped[str] = mapped_column(Text, nullable=False)  # the page where it was seen last, without what was searched
    version: Mapped[str] = mapped_column(Text, nullable=False, default="")
    count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    first_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
