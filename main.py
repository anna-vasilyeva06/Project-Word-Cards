from fastapi import FastAPI, Depends
from fastapi.staticfiles import StaticFiles
from starlette.responses import RedirectResponse
from database.connection import engine, SessionLocal
from contextlib import asynccontextmanager
from routes.cards import card_router
from routes.users import user_router
from models import users, cards
import uvicorn
users.Base.metadata.create_all(bind=engine)
cards.Base.metadata.create_all(bind=engine)
def create_admin():
    db = SessionLocal()
    try:
        admin = db.query(users.User).filter(users.User.username == "admin").first()
        if not admin:
            admin_user = users.User(
                username="admin",
                password="admin123",
                is_admin=True
            )
            db.add(admin_user)
            db.commit()
    finally:
        db.close()
@asynccontextmanager
async def lifespan(app: FastAPI):
    create_admin()
    yield
app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
app.include_router(card_router, prefix="/cards")
app.include_router(user_router, prefix="/users")
@app.get("/")
async def root():
    return RedirectResponse(url="/cards")
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)