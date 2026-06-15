import pytest
from datetime import datetime, timedelta, time
from fastapi import status
from sqlalchemy import select, delete

from app.db.models.employee_booking import Employee_booking
from app.db.models.booking import Booking as BookingModel


@pytest.fixture
async def test_room(db_session):
    """Создаем тестовую комнату."""
    from app.db.models.rooms import Room as RoomModel

    result = await db_session.execute(
        select(RoomModel).filter(RoomModel.name == "Test Room")
    )
    room = result.scalar_one_or_none()

    if not room:
        room = RoomModel(
            name="Test Room",
            time_slots=[
                time(hour=10, minute=0),
                time(hour=12, minute=0),
                time(hour=14, minute=0)
            ]
        )
        db_session.add(room)
        await db_session.flush()
        await db_session.refresh(room)

    return room


@pytest.mark.asyncio
async def test_create_booking_success(client, test_admin_user, test_room):
    """Тест успешного создания бронирования."""
    booking_time = datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)
    if booking_time < datetime.now():
        booking_time += timedelta(days=1)

    booking_data = {
        "room_id": test_room.id,
        "time": booking_time.isoformat()
    }

    response = await client.post(
        "/booking/",
        json=booking_data,
        headers=test_admin_user["headers"]
    )

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["room_id"] == test_room.id


@pytest.mark.asyncio
async def test_create_booking_conflict(client, test_admin_user, test_room, db_session):
    """Тест попытки создать дублирующее бронирование."""
    from sqlalchemy import delete
    from app.db.models.booking import Booking as BookingModel
    from app.db.models.employee_booking import Employee_booking

    await db_session.execute(
        delete(Employee_booking).where(
            Employee_booking.booking_id.in_(
                select(BookingModel.id).where(BookingModel.room_id == test_room.id)
            )
        )
    )


    await db_session.execute(
        delete(BookingModel).where(BookingModel.room_id == test_room.id)
    )

    await db_session.commit()


    now = datetime.now()
    booking_time = datetime(
        year=now.year,
        month=now.month,
        day=now.day,
        hour=12,
        minute=0,
        second=0,
        microsecond=0
    )

    if booking_time < now:
        booking_time += timedelta(days=1)

    booking_data = {
        "room_id": test_room.id,
        "time": booking_time.isoformat()
    }


    response1 = await client.post(
        "/booking/",
        json=booking_data,
        headers=test_admin_user["headers"]
    )
    assert response1.status_code == status.HTTP_201_CREATED


    response2 = await client.post(
        "/booking/",
        json=booking_data,
        headers=test_admin_user["headers"]
    )

    assert response2.status_code == status.HTTP_409_CONFLICT
    assert response2.json()["detail"] == "Booking already exists"


@pytest.mark.asyncio
async def test_delete_booking_as_admin_success(client, test_admin_user, test_room, db_session):
    """Тест удаления бронирования администратором."""


    await db_session.execute(
        delete(Employee_booking).where(
            Employee_booking.booking_id.in_(
                select(BookingModel.id).where(BookingModel.room_id == test_room.id)
            )
        )
    )
    await db_session.execute(
        delete(BookingModel).where(BookingModel.room_id == test_room.id)
    )
    await db_session.commit()


    booking_time = datetime.now().replace(hour=14, minute=0, second=0, microsecond=0)
    if booking_time < datetime.now():
        booking_time += timedelta(days=1)

    booking_data = {
        "room_id": test_room.id,
        "time": booking_time.isoformat()
    }


    create_response = await client.post(
        "/booking/",
        json=booking_data,
        headers=test_admin_user["headers"]
    )
    assert create_response.status_code == status.HTTP_201_CREATED
    booking_id = create_response.json()["id"]


    delete_response = await client.delete(
        f"/booking/{booking_id}",
        headers=test_admin_user["headers"]
    )

    assert delete_response.status_code == status.HTTP_200_OK

@pytest.mark.asyncio
async def test_create_booking_invalid_time(client, test_admin_user, test_room):
    """Тест попытки бронирования на неподдерживаемое время."""
    booking_time = datetime.now().replace(hour=15, minute=30, second=0, microsecond=0)
    if booking_time < datetime.now():
        booking_time += timedelta(days=1)

    booking_data = {
        "room_id": test_room.id,
        "time": booking_time.isoformat()
    }

    response = await client.post(
        "/booking/",
        json=booking_data,
        headers=test_admin_user["headers"]
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["detail"] == "Time not in time slots"


@pytest.mark.asyncio
async def test_create_booking_past_time(client, test_admin_user, test_room):
    """Тест попытки бронирования на прошедшее время."""
    booking_time = datetime.now() - timedelta(hours=1)

    booking_data = {
        "room_id": test_room.id,
        "time": booking_time.isoformat()
    }

    response = await client.post(
        "/booking/",
        json=booking_data,
        headers=test_admin_user["headers"]
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["detail"] == "Incorrect datetime"


@pytest.mark.asyncio
async def test_create_booking_nonexistent_room(client, test_admin_user):
    """Тест попытки бронирования несуществующей комнаты."""
    booking_time = datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)
    if booking_time < datetime.now():
        booking_time += timedelta(days=1)

    booking_data = {
        "room_id": 99999,
        "time": booking_time.isoformat()
    }

    response = await client.post(
        "/booking/",
        json=booking_data,
        headers=test_admin_user["headers"]
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json()["detail"] == "Room not found"


@pytest.mark.asyncio
async def test_delete_booking_as_creator_success(client, test_user, test_room, db_session):
    """Тест удаления бронирования создателем (не админом)."""

    await db_session.execute(
        delete(Employee_booking).where(
            Employee_booking.booking_id.in_(
                select(BookingModel.id).where(BookingModel.room_id == test_room.id)
            )
        )
    )
    await db_session.execute(
        delete(BookingModel).where(BookingModel.room_id == test_room.id)
    )
    await db_session.commit()

    booking_time = datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)
    if booking_time < datetime.now():
        booking_time += timedelta(days=1)

    booking_data = {
        "room_id": test_room.id,
        "time": booking_time.isoformat()
    }

    create_response = await client.post(
        "/booking/",
        json=booking_data,
        headers=test_user["headers"]
    )
    assert create_response.status_code == status.HTTP_201_CREATED
    booking_id = create_response.json()["id"]


    delete_response = await client.delete(
        f"/booking/{booking_id}",
        headers=test_user["headers"]
    )

    assert delete_response.status_code == status.HTTP_200_OK


@pytest.mark.asyncio
async def test_delete_booking_forbidden_for_other_user(client, test_admin_user, test_user, test_room, db_session):
    """Тест попытки удалить чужое бронирование обычным пользователем."""

    await db_session.execute(
        delete(Employee_booking).where(
            Employee_booking.booking_id.in_(
                select(BookingModel.id).where(BookingModel.room_id == test_room.id)
            )
        )
    )
    await db_session.execute(
        delete(BookingModel).where(BookingModel.room_id == test_room.id)
    )
    await db_session.commit()

    booking_time = datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)
    if booking_time < datetime.now():
        booking_time += timedelta(days=1)

    booking_data = {
        "room_id": test_room.id,
        "time": booking_time.isoformat()
    }

    create_response = await client.post(
        "/booking/",
        json=booking_data,
        headers=test_admin_user["headers"]
    )
    assert create_response.status_code == status.HTTP_201_CREATED
    booking_id = create_response.json()["id"]

    delete_response = await client.delete(
        f"/booking/{booking_id}",
        headers=test_user["headers"]
    )

    assert delete_response.status_code == status.HTTP_403_FORBIDDEN
    assert delete_response.json()["detail"] == "Only admins or booking creator can delete booking"


@pytest.mark.asyncio
async def test_get_booking_page_with_filter(client, test_admin_user, test_room, db_session):
    """Тест получения страницы с комнатами и фильтром."""

    booking_time = datetime.now().replace(hour=14, minute=0, second=0, microsecond=0)
    if booking_time < datetime.now():
        booking_time += timedelta(days=1)

    booking_data = {
        "room_id": test_room.id,
        "time": booking_time.isoformat()
    }

    await client.post(
        "/booking/",
        json=booking_data,
        headers=test_admin_user["headers"]
    )

    response = await client.get(
        "/booking/",
        params={"filter_enabled": True, "booking_date": booking_time.date().isoformat()},
        headers=test_admin_user["headers"]
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_get_booking_page_past_date(client, test_admin_user):
    """Тест попытки получить комнаты на прошедшую дату."""
    past_date = (datetime.now() - timedelta(days=1)).date()

    response = await client.get(
        "/booking/",
        params={"booking_date": past_date.isoformat()},
        headers=test_admin_user["headers"]
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json()["detail"] == "date lower than current date"


@pytest.mark.asyncio
async def test_delete_nonexistent_booking(client, test_admin_user):
    """Тест удаления несуществующего бронирования."""
    response = await client.delete(
        "/booking/99999",
        headers=test_admin_user["headers"]
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert response.json()["detail"] == "Booking not found"