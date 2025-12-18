from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from database.connection import Base
class WordCard(Base):
    __tablename__ = "word_cards"
    id = Column(Integer, primary_key=True, index=True)
    word = Column(String, nullable=False)
    translation = Column(String, nullable=False)
    example = Column(String, nullable=True)
    language = Column(String, default="en")
    category = Column(String, default="general")
    difficulty = Column(String, default="medium")
    created_at = Column(DateTime, default=datetime.now)
    in_review = Column(Boolean, default=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    owner = relationship("User", back_populates="cards")