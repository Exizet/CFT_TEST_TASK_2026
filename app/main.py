from fastapi import FastAPI
from app.routers import booking
from app.routers import profile
from app.routers import auth


app = FastAPI(debug=True, title="CFT_TEST_TASK", redirect_slashes=True)

app.include_router(booking.router)
app.include_router(profile.router)
app.include_router(auth.router)

@app.get("/")
async def welcome():
    return {"message": "Hello World"}