from dotenv import load_dotenv, find_dotenv
import config as cfg
# Developer mode (allows env variables in desktop)
if cfg.develop == True:
    load_dotenv(find_dotenv(), override=False)
from datetime import datetime, timezone
from fastapi import FastAPI, Cookie, HTTPException, Query, Depends, status, Request, Header, Form, Response
from fastapi.responses import HTMLResponse, RedirectResponse, PlainTextResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.exception_handlers import http_exception_handler
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from typing import Annotated
from sqlmodel import select
from contextlib import asynccontextmanager
from pathlib import Path

import requests, re

import database as db
import model as m
from model import Clothes, ClothesCreate, ClothesUpdate, Status, WearLog
from database import SessionDep

# fastapi dev --host 0.0.0.0  --port 8002 app/main.py
# Start server: uvicorn main:app --reload

# on boot
@asynccontextmanager
async def lifespan(app: FastAPI):
    db.create_db_table()
    yield

app = FastAPI(title=cfg.system_name, lifespan=lifespan) # docs_url=None, redoc_url=None, openapi_url=None

# Open Parent dir
BASE_DIR = Path(__file__).resolve().parent

STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

# Pass into all templates
def template_context(request: Request):
    return {"system_name": cfg.system_name}

@app.get("/")
def root():
    return {"ok": True}

# Clothes crud
@app.post("/clothes", response_model=Clothes)
def create_item(data: ClothesCreate, session: SessionDep):
    item = Clothes.model_validate(data)
    session.add(item)
    session.commit()
    session.refresh(item)
    return item

@app.get("/clothes", response_model=list[Clothes])
def list_items(session: SessionDep, status: Status | None = None, category: str | None = None):
    q = select(Clothes)
    if status:
        q = q.where(Clothes.status == status)
    if category:
        q = q.where(Clothes.category == category)
    return session.exec(q).all()

@app.patch("/clothes/{item_id}")
def update_item(item_id: int, data: ClothesUpdate, session: SessionDep):
    item = session.get(Clothes, item_id)
    if not item: 
        raise HTTPException(404, "Not Found")
    item.sqlmodel_update(data.model_dump(exclude_unset=True))
    session.add(item)
    session.commit()
    session.refresh(item)
    return item

@app.delete("/clothes/{item_id}")
def delete_item(item_id: int, session: SessionDep):
    item = session.get(Clothes, item_id)
    if not item:
        raise HTTPException(404, "Not Found")
    session.delete(item)
    session.commit()
    return {"ok": True}

@app.post("/wear")
def wear(item_ids: list[int], session: SessionDep):
    now = datetime.now(timezone.utc)
    for i in item_ids:
        item = session.get(Clothes, i)
        if not item or item.status != Status.clean:
            raise HTTPException(400, f"Item {i} unavailable")
        item.wears_since_wash += 1
        item.wear_count += 1
        item.last_worn = now
        # Reusable items (jackets) are clean until limit
        if item.wears_since_wash >= item.max_wears_before_wash:
            item.status = Status.worn
        session.add(item)
        session.add(WearLog(item_id=i, worn_at=now))
    session.commit()
    return {"ok": True}

# Whats in the laundry
@app.post("/laundry/wash")
def wash(session: SessionDep):
    items = session.exec(select(Clothes).where(Clothes.status == Status.worn)).all()
    for item in items:
        item.status = Status.in_wash
        session.add(item)
    session.commit()
    return {"moved": len(items)}

@app.post("/laundry/done")
def done(session: SessionDep):
    items = session.exec(select(Clothes).where(Clothes.status == Status.in_wash)).all()
    for item in items:
        item.status = Status.clean
        item.wears_since_wash = 0
        session.add(item)
    session.commit()
    return {"moved": len(items)}

# * Weather * 
_weather_cache = {
    "expires": 0,
    "data": None
}

@app.get("/weather")
def fetch_nws(hours: int = 12) -> dict:
    headers = {"User-Agent": cfg.nws_user_agent, "Accept": "application/geo+json"}
    
    points = requests.get(f"https://api.weather.gov/points/{cfg.lat},{cfg.long}", headers=headers, timeout=15)
    points.raise_for_status()
    properties = points.json().get("properties")

    forecast_url = properties["forecastHourly"] #forecastHourly
    forecast = requests.get(forecast_url, headers=headers, timeout=15)
    periods = forecast.json().get("properties")["periods"][:hours]

    rows = []
    for p in periods:
        wind = re.findall(r"\d+", p["windSpeed"])
        rows.append({
            "time": p["startTime"],
            "temp_f": p["temperature"],
            "precip_pct": (p.get("probabilityOfPrecipitation") or {}.get("value") or 0, )
        })

    return (periods)