from fastapi import APIRouter, Request, Form, Cookie, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database.connection import get_db
from models.users import User
user_router = APIRouter()
templates = Jinja2Templates(directory="templates")
def get_current_user(username: str = Cookie(default=None), db: Session = Depends(get_db)):
    if not username:
        return None
    user = db.query(User).filter(User.username == username).first()
    return user
@user_router.get("/register", response_class=HTMLResponse)
async def register_form(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})
@user_router.get("/login", response_class=HTMLResponse)
async def login_form(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})
@user_router.post("/register")
async def register_user(
        request: Request,
        username: str = Form(...),
        password: str = Form(...),
        db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter(User.username == username).first()
    if existing_user:
        return templates.TemplateResponse("register.html", {
            "request": request,
            "error": "Пользователь с таким именем уже существует"
        })
    new_user = User(username=username, password=password)
    db.add(new_user)
    db.commit()
    response = RedirectResponse(url="/cards", status_code=303)
    response.set_cookie(key="username", value=username)
    return response
@user_router.post("/login")
async def login_user(
        request: Request,
        username: str = Form(...),
        password: str = Form(...),
        db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.username == username,
        User.password == password
    ).first()
    if not user:
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": "Неверное имя пользователя или пароль"
        })
    response = RedirectResponse(url="/cards", status_code=303)
    response.set_cookie(key="username", value=username)
    return response
@user_router.post("/logout")
async def logout_user():
    response = RedirectResponse(url="/users/login", status_code=303)
    response.delete_cookie(key="username")
    return response