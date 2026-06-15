from sqlalchemy import Integer, String
from sqlalchemy.dialects.postgresql import ARRAY, TIME
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import time
from typing import List

from app.db.database import Base

class Room(Base):
    __tablename__ = 'rooms'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[String] = mapped_column(String(50), nullable=False)
    time_slots: Mapped[List[time]] = mapped_column(ARRAY(TIME), nullable=False)

    bookings: Mapped[list["Booking"]] = relationship("Booking", back_populates="room")

