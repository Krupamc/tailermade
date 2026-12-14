# SQL Tables
from sqlmodel import Field, SQLModel
from sqlalchemy import UniqueConstraint
from pydantic import BaseModel, EmailStr
from datetime import datetime, timezone
import config as cfg
from enum import Enum

def utcnow():
    return datetime.now(timezone.utc)

# only catgorize in this
class Status(str, Enum):
    clean = "clean"
    worn = "worn"
    in_wash = "in_wash"
    drying = "drying"
    unavailable = "unavailable"

# Clothes type:
class Category(str, Enum):
    top = "top",
    bottom = "bottom",
    shoes = "shoes",
    outerwear = "outerwear"

class ChooseIn(SQLModel):
    item_ids: list[int]
    rationale: str | None = None
    occasion: str | None = None

class ClothesBase(SQLModel):
    category: str = Field(index=True)
    type: str | None = None
    name: str | None = None
    color: str | None = None
    pattern: str | None = None
    material: str | None = None
    warmth: int | None = Field(default=None, ge=1, le=5) # Range 1-5
    formality: int | None = Field(default=None, ge=1, le=5)
    waterproof: bool = False
    seasons: str | None = None
    photo_path: str | None = None
    max_wears_before_wash: int = 1
    
class Clothes(ClothesBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    status: Status = Field(default=Status.clean, index=True)
    wears_since_wash: int = 0
    wear_count: int = 0
    last_worn: datetime | None = None

class ClothesCreate(ClothesBase):
    pass

class ClothesUpdate(ClothesBase):
    category: str | None = None
    type: str | None = None
    name: str | None = None
    color: str | None = None
    pattern: str | None = None
    material: str | None = None
    warmth: int | None = Field(default=None, ge=1, le=5)
    formality: int | None = Field(default=None, ge=1, le=5)
    waterproof: bool | None = None
    seasons: str | None = None
    photo_path: str | None = None
    max_wears_before_wash: int | None = None
    status: Status | None = None

class WearLog(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    item_id: int = Field(foreign_key="clothes.id", index=True)
    outfit_id: int | None = Field(default=None, foreign_key="outfit.id")
    worn_at: datetime = Field(default_factory=utcnow)

class Outfit(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    data: datetime = Field(default_factory=utcnow)
    occasion: str | None = None
    weather_json: str | None = None
    rationale: str | None = None
    created_by: str = "ai"
    rating: int | None = None

class OutfitItem(SQLModel, table=True):
    outfit_id: int = Field(foreign_key="outfit.id", primary_key=True)
    item_id: int = Field(foreign_key="clothes.id", primary_key=True)

