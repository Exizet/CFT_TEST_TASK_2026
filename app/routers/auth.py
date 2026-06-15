from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, insert

from app.db.db_depends import get_db
from app.db.models.employee import Employee as EmployeeModel
from app.Services.auth import hash_password, verify_password, create_access_token

from app.schemas.schemas import Employee as EmployeeSchema, EmployeeCreate

router = APIRouter(
    prefix="/auth",
    tags=["auth"]
)

@router.post("/register", response_model=EmployeeSchema, status_code=status.HTTP_201_CREATED)
async def register_user(employee: EmployeeCreate, db: AsyncSession = Depends(get_db)):
    res = await db.scalars(select(EmployeeModel).where(EmployeeModel.login == employee.login))
    if res.first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Login already exists")

    db_emloyee = EmployeeModel(
        login=employee.login,
        name=employee.name,
        surname=employee.surname,
        hash_password=hash_password(employee.password),
        role=employee.role
    )

    db.add(db_emloyee)
    await db.commit()
    return db_emloyee

@router.post("/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):

    res = await db.scalars(
        select(EmployeeModel).where(EmployeeModel.login == form_data.username)
    )

    employee = res.first()

    if not employee or not verify_password(form_data.password, employee.hash_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )
    access_token = create_access_token(data={"sub": employee.login, "role": employee.role, "id": employee.id})
    return {"access_token": access_token, "token_type": "bearer"}