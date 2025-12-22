from fastapi import APIRouter, Request, Form, Cookie, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import and_
from database.connection import get_db
from models.cards import WordCard
from models.users import User
from datetime import datetime, timedelta
import random
card_router = APIRouter()
templates = Jinja2Templates(directory="templates")
def get_current_user(username: str = Cookie(default=None), db: Session = Depends(get_db)):
    if not username:
        return None
    return db.query(User).filter(User.username == username).first()

@card_router.get("/", response_class=HTMLResponse)
async def cards_dashboard(
        request: Request,
        edit_card_id: int = None,
        username: str = Cookie(default=None),
        db: Session = Depends(get_db)
):
    current_user = get_current_user(username, db)
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)

    user_cards = db.query(WordCard).filter(WordCard.user_id == current_user.id).all()
    review_cards = db.query(WordCard).filter(
        and_(
            WordCard.user_id == current_user.id,
            WordCard.in_review == True
        )
    ).all()
    if edit_card_id:
        for card in user_cards:
            if card.id == edit_card_id:
                card.edit_mode = True
                break
    return templates.TemplateResponse("index.html", {
        "request": request,
        "cards": user_cards,
        "review_count": len(review_cards),
        "current_user": current_user
    })

@card_router.get("/review", response_class=HTMLResponse)
async def review_cards(
    request: Request,
    card_id: int = None,
    show_translation: bool = False,
    username: str = Cookie(default=None),
    db: Session = Depends(get_db)
):
    current_user = get_current_user(username, db)
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)
    review_cards_list = db.query(WordCard).filter(
        and_(
            WordCard.user_id == current_user.id,
            WordCard.in_review == True
        )
    ).all()
    if not review_cards_list:
        return templates.TemplateResponse("no_cards.html", {
            "request": request,
            "current_user": current_user
        })
    if card_id:
        current_card = db.query(WordCard).filter(
            and_(
                WordCard.id == card_id,
                WordCard.user_id == current_user.id,
                WordCard.in_review == True
            )
        ).first()
        if not current_card:
            current_card = random.choice(review_cards_list)
    else:
        current_card = random.choice(review_cards_list)
    return templates.TemplateResponse("review.html", {
        "request": request,
        "card": current_card,
        "show_translation": show_translation,
        "remaining_count": len(review_cards_list),
        "current_user": current_user
    })

@card_router.post("/new")
async def create_card(
        request: Request,
        word: str = Form(...),
        translation: str = Form(...),
        language: str = Form("en"),
        category: str = Form("general"),
        difficulty: str = Form("medium"),
        example: str = Form(""),
        username: str = Cookie(default=None),
        db: Session = Depends(get_db)
):
    current_user = get_current_user(username, db)
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)
    new_card = WordCard(
        word=word,
        translation=translation,
        language=language,
        category=category,
        example=example.strip(),
        difficulty=difficulty,
        in_review=True,
        user_id=current_user.id
    )
    db.add(new_card)
    db.commit()
    return RedirectResponse(url="/cards", status_code=303)


@card_router.post("/{card_id}/learned")
async def mark_card_learned(
        card_id: int,
        username: str = Cookie(default=None),
        db: Session = Depends(get_db)
):
    current_user = get_current_user(username, db)
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)
    card = db.query(WordCard).filter(
        and_(
            WordCard.id == card_id,
            WordCard.user_id == current_user.id
        )
    ).first()
    if card:
        card.in_review = False
        db.commit()
    return RedirectResponse(url="/cards/review", status_code=303)


@card_router.post("/{card_id}/return")
async def return_card_to_review(
        card_id: int,
        username: str = Cookie(default=None),
        db: Session = Depends(get_db)
):
    current_user = get_current_user(username, db)
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)
    card = db.query(WordCard).filter(
        and_(
            WordCard.id == card_id,
            WordCard.user_id == current_user.id
        )
    ).first()
    if card:
        card.in_review = True
        db.commit()
    return RedirectResponse(url="/cards", status_code=303)

@card_router.post("/{card_id}/delete")
async def delete_card(
        card_id: int,
        username: str = Cookie(default=None),
        db: Session = Depends(get_db)
):
    current_user = get_current_user(username, db)
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)
    card = db.query(WordCard).filter(
        and_(
            WordCard.id == card_id,
            WordCard.user_id == current_user.id
        )
    ).first()
    if card:
        db.delete(card)
        db.commit()
    return RedirectResponse(url="/cards", status_code=303)


@card_router.get("/admin", response_class=HTMLResponse)
async def admin_panel(
        request: Request,
        username: str = Cookie(default=None),
        db: Session = Depends(get_db)
):
    current_user = get_current_user(username, db)
    if not current_user or not current_user.is_admin:
        return RedirectResponse(url="/cards", status_code=303)
    all_users = db.query(User).all()
    user_stats = []
    for user in all_users:
        user_cards = db.query(WordCard).filter(WordCard.user_id == user.id).all()
        review_cards = [card for card in user_cards if card.in_review == True]
        user_stats.append({
            "user": user,
            "total_cards": len(user_cards),
            "review_cards": len(review_cards),
            "learned_cards": len(user_cards) - len(review_cards)
        })
    return templates.TemplateResponse("admin.html", {
        "request": request,
        "user_stats": user_stats,
        "current_user": current_user
    })
@card_router.post("/{card_id}/update")
async def update_card(
        card_id: int,
        word: str = Form(...),
        translation: str = Form(...),
        language: str = Form("en"),
        category: str = Form("general"),
        difficulty: str = Form("medium"),
        example: str = Form(""),
        in_review: bool = Form(True),
        username: str = Cookie(default=None),
        db: Session = Depends(get_db)
):
    current_user = get_current_user(username, db)
    if not current_user:
        return RedirectResponse(url="/users/login", status_code=303)
    card = db.query(WordCard).filter(
        and_(
            WordCard.id == card_id,
            WordCard.user_id == current_user.id
        )
    ).first()
    if card:
        card.word = word
        card.translation = translation
        card.language = language
        card.category = category
        card.difficulty = difficulty
        card.example = example.strip()
        card.in_review = in_review
        db.commit()
    return RedirectResponse(url="/cards", status_code=303)