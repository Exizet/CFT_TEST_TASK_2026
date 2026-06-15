from pydantic import BaseModel, Field, ConfigDict,field_validator
from datetime import time, datetime, date
from typing import Optional

class Room(BaseModel):
    id: int
    name: str
    time_slots: list[time]

class CreateBooking(BaseModel):
    room_id: int
    time: datetime

    @field_validator("time")
    @classmethod
    def remove_time_zone(cls, value):
        if value.tzinfo is not None:
            value = value.replace(tzinfo=None)
        return value.replace(second=0, microsecond=0)


class BookingFilter(BaseModel):
    filter_availability: bool = Field(default=False, description='Фильтр доступности комнат')
    booking_date: Optional[date] = Field(default=None, description='Дата бронирования')



class Booking(BaseModel):
    room_id: int | None = Field(None, description="ID комнат(может и не быть, если установлены фильтры)")
    name: str | None
    available_time_slots: list[datetime] = Field(description='Доступные по времени слоты')

class EmployeeCreate(BaseModel):
    login: str = Field(description='Логин сотрудника')
    name: str = Field(max_length=20, description='Имя сотрудника, максимум 20 символов')
    surname: str = Field(max_length=50, description='Фамилия сотрудника, максимум 50 символов')
    password: str = Field(min_length=8,description='Пароль, минимум 8 символов')
    role: str = Field(default='employee', pattern="^(employee|admin)$", description='Роль сотрудник/админ')

class Employee(BaseModel):
    id: int
    login: str
    role: str
    model_config = ConfigDict(from_attributes=True)

class EmployeeProfile(BaseModel):
    name: str
    surname: str

class IsBooked(BaseModel):
    id: int
    room_id: int
    employee_id: int
    datetime: datetime





