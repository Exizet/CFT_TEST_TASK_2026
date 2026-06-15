from sqlalchemy import Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

class Employee_booking(Base):
    __tablename__ = "employees_bookings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), nullable=False)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id"), nullable=False)

    employees_id: Mapped["Employee"] = relationship("Employee", back_populates="employee")
    bookings_id: Mapped["Booking"] = relationship("Booking", back_populates="booking")