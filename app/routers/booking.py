from fastapi import APIRouter, Depends, Query, HTTPException, status

from app.Services.auth import get_current_active_user, get_current_user
from app.schemas.schemas import Booking as BookingSchema, Room as RoomSchema, CreateBooking, BookingFilter
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, insert

from app.db.db_depends import get_db
from app.db.models.rooms import Room as RoomModel
from app.db.models.employee import Employee as EmployeeModel
from app.db.models.booking import Booking as BookingModel
from app.db.models.employee_booking import Employee_booking as EmployeeBookingModel
from typing import List

from app.Services.booking_service import BoookingService

from datetime import datetime, date

router = APIRouter(
    prefix="/booking",
    tags=["booking"]
)

#Страница со всеми комнатами(доступ Админы и сотрудники)
@router.get("/", response_model=List[BookingSchema])
async def get_booking_page(
        filter_enabled: bool = Query(default=False, description='Фильтр бронирований(забронировано или нет'),
        booking_date: date = Query(default=None, description='Фильтр даты(по умолчанию сегодняшняя)'),
        db: AsyncSession = Depends(get_db)
):
    if booking_date is None:
        booking_date = datetime.now().date()

    if booking_date < datetime.now().date():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='date lower than current date'
        )
    service = BoookingService(db)
    rooms = await service.get_rooms(filter_enabled=filter_enabled, booking_date=booking_date)

    return rooms

#Функционал для сотрудников и админов, позволяющий бронировать комнаты
@router.post("/", status_code=status.HTTP_201_CREATED)
async def make_booking(booking: CreateBooking,
                       db: AsyncSession = Depends(get_db),
                       current_user: EmployeeModel = Depends(get_current_active_user)
                       ):

    # Проверка на корректность комнаты
    room_result = await db.scalar(select(RoomModel).where(RoomModel.id == booking.room_id))
    if room_result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Room not found")

    date_time_now = datetime.now().replace(second=0, microsecond=0)
    #Проверка, что дата и время больше либо равны сегодняшней
    if booking.time < date_time_now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect datetime"
        )
    #Проверка, что время попадает в заданные слоты

    if booking.time.time() not in room_result.time_slots:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Time not in time slots"
        )

    #Проверка, что аналогичной брони нет
    res = await db.scalars(
        select(BookingModel).where(BookingModel.room_id == booking.room_id, BookingModel.time == booking.time)
    )
    if res.first():
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Booking already exists")

    db_booking = BookingModel(**booking.model_dump())
    db.add(db_booking)
    await db.flush()
    db_employee_booking = EmployeeBookingModel(booking_id=db_booking.id, employee_id=current_user.id)
    db.add(db_employee_booking)
    await db.commit()

    return db_booking

#Админ функционал
@router.delete("/{booking_id}")
async def delete_booking(
        booking_id: int,
        db: AsyncSession = Depends(get_db),
        current_user: EmployeeModel = Depends(get_current_user)
):
    db_booking = await db.scalar(
    select(EmployeeBookingModel).where(EmployeeBookingModel.booking_id == booking_id)
)
    #Проверяем что существует бронирование
    if not db_booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found"
        )
    #Проверяем что достаточно прав
    if current_user.role != 'admin' and db_booking.employee_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="Only admins or booking creator can delete booking")

    await db.execute(delete(EmployeeBookingModel).where(EmployeeBookingModel.booking_id == booking_id))
    await db.execute(delete(BookingModel).where(BookingModel.id == booking_id))
    await db.commit()
    return db_booking

