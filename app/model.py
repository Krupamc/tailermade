# SQL Tables
from sqlmodel import Field, SQLModel
from sqlalchemy import UniqueConstraint
from pydantic import BaseModel, EmailStr
from datetime import datetime
import config as cfg

class ClothesBase(SQLModel):
    category: str = Field(index=True)
    type: str | None = None
    name: str | None = None
    color: str | None = None
    

class Clothes(ClothesBase, table=True):
    id: int | None = Field(default=None, primary_key=True)

class ClothesCreate(ClothesBase):
    pass

class ClothesUpdate(ClothesBase):
    type: str | None = None
    name: str | None = None
    color: str | None = None