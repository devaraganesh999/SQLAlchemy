from datetime import datetime, timezone
from sqlalchemy import Integer, String, DateTime, Boolean, text, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

class User(Base):
    __tablename__ = "users"
    #other arguments
    __table_args__ = (
        CheckConstraint("age >= 18", name="ck_users_age"),
    )
    

    id:Mapped[int] = mapped_column(primary_key=True)
    name:Mapped[str] = mapped_column(String(50), nullable=False)
    email:Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    age:Mapped[int] = mapped_column(Integer, nullable=True)
    is_active:Mapped[bool] = mapped_column(Boolean, nullable=False,default=True, server_default=text("true"))
    # default=True If we do not pass the value of is_active it will set to True and server_default sets to true even if we do not pass the column name 
    created_at:Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.now(timezone.utc), server_default=text("now()"))
    # one to one relationship
    profile: Mapped["Profile"] = relationship(back_populates="user", cascade="all, delete-orphan")
    #one to many relationship
    posts: Mapped[list["Post"]] = relationship(back_populates="user", cascade="all, delete-orphan")