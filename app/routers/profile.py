from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.testing.pickleable import User

from app.Services.auth import get_current_active_user, get_current_user
from app.schemas.schemas import EmployeeProfile as EmployeeProfileSchema, IsBooked as IsBookedSchema

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.db_depends import get_db
from app.db.models.rooms import Room as RoomModel
from app.db.models.employee import Employee as EmployeeModel
from app.db.models.booking import Booking as BookingModel
from app.db.models.employee_booking import Employee_booking as EmployeeBookingModel


router = APIRouter(
    prefix="/profile",
    tags=["profile"],
)

@router.get("/", response_model=EmployeeProfileSchema, status_code=status.HTTP_200_OK)
async def get_profile(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    res = await db.execute(select(EmployeeModel.name, EmployeeModel.surname,).where(EmployeeModel.id == current_user.id))
    profile = res.first()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='Employee not found',
        )

    return profile

@router.get("/bookings", response_model=list[IsBookedSchema], status_code=status.HTTP_200_OK)
async def get_bookings(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):

    if current_user.role == 'employee':
        res = await db.execute(
            select(BookingModel)
            .join(EmployeeBookingModel, BookingModel.id==EmployeeBookingModel.booking_id)
            .where(EmployeeBookingModel.employee_id == current_user.id)
            .options(selectinload(BookingModel.booking))
        )
    if current_user.role == 'admin':
        res = await db.execute(
            select(BookingModel)
            .join(EmployeeBookingModel, BookingModel.id == EmployeeBookingModel.booking_id)
            .options(selectinload(BookingModel.booking))
        )

    bookings =  res.scalars().all()

    booked_response =[]
    for booking in bookings:
        booked_response.append(
            IsBookedSchema(
                id=booking.id,
                room_id=booking.room_id,
                employee_id=booking.booking.employee_id,
                datetime=booking.time
            )
        )


    return booked_response



