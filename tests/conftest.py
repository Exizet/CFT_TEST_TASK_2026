import pytest
import asyncio
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import NullPool
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.main import app
from app.db.database import Base
from app.db.db_depends import get_db
from app.Services.auth import create_access_token, hash_password
from app.db.models.employee import Employee as EmployeeModel

TEST_DATABASE_URL = "postgresql+asyncpg://cft_test_task:c3nttf1Nt39@test-db:5432/cft_test_task_test_db"


test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    poolclass=NullPool
)

TestingSessionLocal = async_sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest.fixture(scope="session")
def event_loop():
    """Создаем event loop для сессии тестов."""
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    asyncio.set_event_loop(loop)
    yield loop

    pending = asyncio.all_tasks(loop)
    for task in pending:
        task.cancel()
    loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
    loop.close()


@pytest.fixture(scope="session", autouse=True)
async def setup_database():
    """Создаем таблицы перед тестами."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await test_engine.dispose()


@pytest.fixture
async def db_session():
    """Создаем сессию для каждого теста."""
    async with TestingSessionLocal() as session:

        yield session
        await session.rollback()
        await session.close()


@pytest.fixture
async def client(db_session):
    """Создаем тестового клиента с уникальной сессией для каждого запроса."""


    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client


    app.dependency_overrides.clear()


@pytest.fixture
async def test_admin_user(db_session: AsyncSession):
    """Создаем тестового администратора."""
    admin_login = "admin_test"
    admin_password = "strong_password"

    from sqlalchemy import select

    result = await db_session.execute(
        select(EmployeeModel).filter(EmployeeModel.login == admin_login)
    )
    employee = result.scalar_one_or_none()

    if not employee:
        employee = EmployeeModel(
            login=admin_login,
            name="Admin",
            surname="Testov",
            hash_password=hash_password(admin_password),
            role="admin"
        )
        db_session.add(employee)
        await db_session.flush()
        await db_session.refresh(employee)
    else:
        employee.hash_password = hash_password(admin_password)
        await db_session.flush()
        await db_session.refresh(employee)

    access_token = create_access_token(
        data={"sub": employee.login, "role": employee.role, "id": employee.id}
    )

    return {
        "user": employee,
        "token": access_token,
        "headers": {"Authorization": f"Bearer {access_token}"}
    }


@pytest.fixture
async def test_user(db_session: AsyncSession):
    """Создаем тестового обычного пользователя (не админа)."""
    user_login = "regular_user"
    user_password = "regular_password123"

    from sqlalchemy import select

    result = await db_session.execute(
        select(EmployeeModel).filter(EmployeeModel.login == user_login)
    )
    employee = result.scalar_one_or_none()

    if not employee:
        employee = EmployeeModel(
            login=user_login,
            name="Regular",
            surname="User",
            hash_password=hash_password(user_password),
            role="employee"  # Обычный пользователь, не admin
        )
        db_session.add(employee)
        await db_session.flush()
        await db_session.refresh(employee)
    else:

        employee.hash_password = hash_password(user_password)
        employee.role = "user"
        await db_session.flush()
        await db_session.refresh(employee)

    access_token = create_access_token(
        data={"sub": employee.login, "role": employee.role, "id": employee.id}
    )

    return {
        "user": employee,
        "token": access_token,
        "headers": {"Authorization": f"Bearer {access_token}"}
    }


@pytest.fixture
async def test_another_user(db_session: AsyncSession):
    """Создаем еще одного тестового пользователя для проверки прав доступа."""
    another_login = "another_user"
    another_password = "another_password123"

    from sqlalchemy import select

    result = await db_session.execute(
        select(EmployeeModel).filter(EmployeeModel.login == another_login)
    )
    employee = result.scalar_one_or_none()

    if not employee:
        employee = EmployeeModel(
            login=another_login,
            name="Another",
            surname="User",
            hash_password=hash_password(another_password),
            role="employee"
        )
        db_session.add(employee)
        await db_session.flush()
        await db_session.refresh(employee)

    access_token = create_access_token(
        data={"sub": employee.login, "role": employee.role, "id": employee.id}
    )

    return {
        "user": employee,
        "token": access_token,
        "headers": {"Authorization": f"Bearer {access_token}"}
    }

