from sqlalchemy import Integer, ForeignKey
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime

from app.db.database import Base


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    room_id: Mapped[int] = mapped_column(ForeignKey('rooms.id'), nullable=False)
    time: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=False)

    room: Mapped["Room"] = relationship('Room', back_populates='bookings')
    booking: Mapped["Employee_booking"] = relationship("Employee_booking", uselist=False, back_populates="bookings_id")