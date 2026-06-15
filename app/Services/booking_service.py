from datetime import datetime, time, date
from typing import List

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.rooms import Room as RoomModel
from app.db.models.booking import Booking as BookingModel

from typing import Optional

class BoookingService:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_rooms(self, filter_enabled: bool = False, booking_date: Optional[date] = None) -> List[dict]:

        target_date = booking_date if booking_date else datetime.now().date()
        current_time = time(9,0)#datetime.now().time()
        current_date = datetime.now().date()

        if target_date < current_date:
            raise ValueError(f'Дата не может быть раньше сегодняшней. Сегодня: {current_date}, запрошено: {target_date}')

        current_datetime = datetime.combine(current_date, current_time)

        target_datetime_for_comparison = datetime.combine(target_date, current_time)

        start_of_day = datetime.combine(target_date, time.min)
        end_of_day = datetime.combine(target_date, time.max)

        booked_slots_subquery = (
            select(
                BookingModel.room_id,
                func.array_agg(BookingModel.time).label("booked_times")
            )
            .where(BookingModel.time.between(start_of_day, end_of_day))
            .group_by(BookingModel.room_id)
            .subquery()
        )

        query = (
            select(
                RoomModel.id,
                RoomModel.name,
                RoomModel.time_slots,
                booked_slots_subquery.c.booked_times
            )
            .outerjoin(
                booked_slots_subquery,
                booked_slots_subquery.c.room_id == RoomModel.id
            )
        )

        result = await self.db.execute(query)
        rooms = result.all()

        available_rooms = []

        for room in rooms:

            booked_times = set()
            print('room_booked_time', room)

            if room.booked_times and len(room.booked_times) > 0:
                for bt in room.booked_times:
                    if bt is not None:
                        booked_times.add(bt)

            available_slots = []

            for slot in room.time_slots:
                slot_datetime = datetime.combine(target_date, slot)

                slot_is_past = False
                if target_date == current_date:
                    slot_is_past = slot_datetime <= current_datetime

                is_booked = slot_datetime in booked_times

                if filter_enabled:
                    if not is_booked and not slot_is_past:
                        available_slots.append(slot_datetime)
                else:
                    if not slot_is_past:
                        available_slots.append(slot_datetime)

            if available_slots:
                available_rooms.append({
                    "room_id" : room.id,
                    "name" : room.name,
                    "available_time_slots" : available_slots
                })

        return available_rooms