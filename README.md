# **CFT Test Task**

Веб-приложение для бронирования комнат в коворкинге.

## Технологии

- Python 3.13
- FastAPI
- PostgreSQL 16
- SQLAlchemy (async)
- Alembic
- Docker
- Poetry 2.4.1

## Запуск

```bash
# Клонировать репозиторий
git clone https://github.com/Exizet/CFT_TEST_TASK_2026
cd CFT_TEST_TASK

# Запустить через Docker-compose
docker-compose up -d

#Запуск через Docker run
#Запуск БД
docker-compose up -d db
#Запуск самого приложения
docker build -t cft-app .
docker run -p 8000:8000 --network cft_test_task_app-network -e DATABASE_URL=postgresql+asyncpg://cft_test_task:c3nttf1Nt39@db:5432/cft_test_task_db cft-app

# Запуск тестов в Docker
docker-compose exec app pytest -v

Приложение будет доступно на http://localhost:8000

API документация: http://localhost:8000/docs
```
# **Структура Проекта**
- `/app` - исходный код проекта
- `/app/Services` - Сервисы(`booking_service.py` и `auth.py`)
- `/app/schemas` - Pydantic-модели
- `/app/routers` - API-эндпоинты
- `/app/db` - модели базы данных + миграции
- `/tests` - тесты
- `Docker-compose.yml` - докер конфигурация
- `Dockerfile` - сборка образа

# Демонстрация работы

## API документация (Swagger)
![API Docs](screenshots/swager_docs.png)

## Создание брони
![Create Bookings](screenshots/make_booking.png)

## Удаление брони
![Delete Bookings](screenshots/delete_booking.png)

## Демонастрация работы фильтра(просмотр комнат)
![Booking Filter](screenshots/booking_filters_demo.png)

## Данные пользователей

### Админ
``
login: admin
password: admin1234
``
### Пользователь 1
``
login: user1
password: 12345678
``
### Пользователь 2
``
login: user2
password: 12345678
``

