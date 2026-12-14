from dotenv import load_dotenv, find_dotenv
import config as cfg
# Developer mode (allows env variables in desktop)
if cfg.develop == True:
    load_dotenv(find_dotenv(), override=False)
from datetime import datetime, timezone, timedelta
from openai import OpenAI, BadRequestError
from fastapi import FastAPI, Cookie, HTTPException, Query, Depends, status, Request, Header, Form, Response
from fastapi.responses import HTMLResponse, RedirectResponse, PlainTextResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.exception_handlers import http_exception_handler
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from typing import Annotated
from sqlmodel import select, Session
from contextlib import asynccontextmanager
from pathlib import Path
from collections import Counter
import requests, re, time, json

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

templates = Jinja2Templates(directory=TEMPLATES_DIR)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Pass into all templates
def template_context(request: Request):
    return {"system_name": cfg.system_name}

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

def apply_wear(session, item_ids, outfit_id=None):
    now = datetime.now(timezone.utc)
    for i in item_ids:
        item = session.get(Clothes, i)
        if not item or item.status != Status.clean:
            raise HTTPException(400, f"Item {i} unavailable")
        item.wears_since_wash += 1
        item.wear_count += 1
        item.last_worn = now
        if item.wears_since_wash >= item.max_wears_before_wash:
            item.status = Status.worn
        # Shows and acceries can be worn whenever
        if item.category not in NO_WASH and item.wears_since_wash >= item.max_wears_before_wash:
            item.status = Status.worn
        session.add(item)
        session.add(WearLog(item_id=i, outfit_id=outfit_id, worn_at=now))


@app.post("/wear")
def wear(item_ids: list[int], session: SessionDep):
    apply_wear(session, item_ids)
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

# reset clothes to clean
@app.post("/laundry/done")
def done(session: SessionDep):
    items = session.exec(select(Clothes).where(Clothes.status == Status.in_wash)).all()
    for item in items:
        item.status = Status.clean
        item.wears_since_wash = 0
        session.add(item)
    session.commit()
    return {"moved": len(items)}

# * Weather yayayaya * 
_weather_cache = {
    "expires": 0,
    "data": None
}

@app.get("/weather")
def weather(refresh: bool = False):
    try:
        return get_weather(force=refresh)

    except Exception as e:
        raise HTTPException(502, f"Weather Unavailable: {e}")

@app.get("/nws")
def fetch_nws(hours: int = 12):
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
            "precip_pct": (p.get("probabilityOfPrecipitation") or {}).get("value") or 0,
            "wind_mph": max(map(int, wind)) if wind else 0,
            "humidity": (p.get("relativeHumidity") or {}).get("value"),
            "summary": p["shortForecast"],
        })

    temps = [r["temp_f"] for r in rows]
    return {
        "source": "nws",
        "now": rows[0],
        "high_f": max(temps),
        "low_f": min(temps),
        "max_precip_pct": max(r["precip_pct"] for r in rows),
        "max_wind_mph": max(r["wind_mph"] for r in rows),
        "hourly": rows,
    }


def fetch_station() -> dict:
    if not cfg.station_url:
        return None
    try:
        r = requests.get(cfg.station_url, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None

def get_weather(force: bool = False):
    if not force and _weather_cache["data"] and time.time() - _weather_cache["expires"] < cfg.weather_ttl:
        return _weather_cache["data"]

    data = fetch_nws()
    station = fetch_station()

    if station:
        # overwrite nws
        data["now"].update({key: value for key, value in station.items() if key in data["now"] })
        data["station_override"] = True

    _weather_cache.update(expires=time.time(), data=data)
    return data


# * HC AI * 
client = OpenAI(base_url=cfg.hc_base_url, api_key=cfg.hc_api_key)
REQUIRED = {"top", "bottom", "shoes"}
NO_WASH = {"shoes", "accessory"}

# warmth levels
def target_warmth(feels_low_f: float) -> int:
    if feels_low_f < 25: return 5
    if feels_low_f < 40: return 4
    if feels_low_f < 55: return 3
    if feels_low_f < 70: return 2
    return 1

def candidates(session: db.Session, weather: dict) -> list[Clothes]:
    target = target_warmth(weather["low_f"])
    rainy = weather["max_precip_pct"] >= 40
    cutoff = datetime.now(timezone.utc) - timedelta(days=cfg.recent_days_block)

    items = session.exec(select(Clothes).where(Clothes.status == Status.clean)).all()
    def keep(it, strict):
        if strict and it.last_worn and it.category not in NO_WASH:
            lw = it.last_worn if it.last_worn.tzinfo else it.last_worn.replace(tzinfo=timezone.utc)
            if lw > cutoff:
                return False
        if it.category in ("top", "outerwear") and it.warmth:
            if abs(it.warmth - target) > (1 if strict else 2):
                return False
        if strict and rainy and it.category == "shoes" and not it.waterproof:
            return False
        return True

    out = [i for i in items if keep(i, True)]
    # relax when a category is empty
    for cat in REQUIRED - {i.category for i in out}:
        out += [i for i in items if i.category == cat and keep(i, False)]
    return out

# Data in 1 dict
def compact(it: Clothes) -> dict:
    return {
        "id": it.id, "cat": it.category, "type": it.type, "name": it.name,
        "color": it.color, "pattern": it.pattern, "warmth": it.warmth, 
        "formality": it.formality, "waterproof": it.waterproof  
    }

# Yap tap yap
def build_prompt(items, weather, occasion):
    now = weather["now"]
    w = {
        "now_f": now["temp_f"], "high_f": weather["high_f"], "low_f": weather["low_f"],
        "rain_chance_pct": weather["max_precip_pct"], "max_wind_mph": weather["max_wind_mph"], "summary": now["summary"]
    }
    # omg you have no clue how long this took
    return f"""
    You are a personal stylist. Build 3 different outfits using ONLY the items below. {cfg.custom_prompt}.

    Weather (next 12 hours): {json.dumps(w)}
    Occasion: {occasion}

    Rules:
    - Each outfit needs exactly one top, one bottom, and one pair of shoes. Add outerwear or accesories if weather needs it.
    - Use the exact item "id" values as given. NEVER invent items
    - If the temperature spread is more than 15F, include a removeable layer.
    - Colors and patterns must work together. Match formality with the occasion.
    - Keep rational to one sentence

    Closet: {json.dumps([compact(i) for i in items])}

    Respond with JSON only, no other text in this shape:
    {{"outfits":[{{"item_ids":[1,2,3],"rationale":"..."}}]}}
    """

# remove thinking
def parse_json(text: str) -> dict:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("AI response not in JSON")
    return json.loads(text[start:end + 1])

def validate(data: dict, items: list[Clothes]) -> list[dict]:
    by_id = {i.id: i for i in items}
    good = []
    for outfit in data.get("outfits", []):
        ids = outfit.get("item_ids", [])
        # Make sure ids exist
        if not ids or any(i not in by_id for i in ids) or len(set(ids)) != len(ids):
            continue
        cats = {by_id[i].category for i in ids}
        if not REQUIRED <= cats:
            continue
        # No dupes
        counts = Counter(by_id[i].category for i in ids)
        if any(counts[c] != 1 for c in REQUIRED):
            continue
        good.append({
            "item_ids": ids,
            "items": [compact(by_id[i]) for i in ids],
            "rationale": outfit.get("rationale", ""),
        })

    return good

# prompt the ai
def suggest(session: Session, weather: dict, occasion: str = "everyday") -> list[dict]:
    items = candidates(session, weather)
    cats = {i.category for i in items}
    if not REQUIRED <= cats:
        raise ValueError(f"Not enough clean items. Missing {REQUIRED - cats}")

    prompt = build_prompt(items, weather, occasion)
    for _ in range(2): 
        try:
            resp = client.chat.completions.create(model=cfg.hc_model, messages=[{"role": "user", "content": prompt}], temperature=0.7)

        except BadRequestError as e:
            print("Mdoel:", repr(cfg.hc_model))
            print("Prompt Chars:", len(prompt))
            print("Body:", e.response.text)
            raise HTTPException(502, f"AI error: {e.response.text}")

        try:
            good = validate(parse_json(resp.choices[0].message.content), items)
            if good:
                return good
        except (ValueError, json.JSONDecodeError):
            continue
    raise ValueError("AI gave no good outifts")

# GET ai input
@app.get("/outfits/suggest")
def outfits_suggest(session: SessionDep, occasion: str = "everyday"):
    try:
        return suggest(session, get_weather(), occasion)
    except ValueError as e:
        raise HTTPException(400, str(e))

# Choose the outgits
def create_outfit(session, item_ids, rational=None, occasion=None):
    outfit = m.Outfit(occasion=occasion, rationale=rational, weather_json=json.dumps(get_weather()["now"]))
    session.add(outfit)
    session.flush()
    for i in item_ids:
        session.add(m.OutfitItem(outfit_id=outfit.id, item_id=i))
    apply_wear(session, item_ids, outfit.id)
    session.commit()
    return outfit

@app.post("/outfits/choose")
def outfits_choose(item_ids: list[int], session: SessionDep, rationale: str | None = None, occasion: str | None = None):
    return {"outfit_id": create_outfit(session, item_ids, rationale, occasion).id}

# * UI *
@app.get("/", response_class=HTMLResponse)
def home(request: Request, session: SessionDep):
    items = session.exec(select(Clothes).order_by(Clothes.category, Clothes.name)).all()
    try:
        w = get_weather()
    except Exception:
        w = None
    counts = Counter(i.status.value for i in items)
    print(counts)
    return templates.TemplateResponse(request, "index.html", {"items": items, "w": w, "counts": counts})

@app.get("/suggest", response_class=HTMLResponse)
def suggest_page(request: Request, session: SessionDep, occasion: str = "everyday"):
    try:
        outfits, error = suggest(session, get_weather(), occasion), None
    except HTTPException as e:
        outfits, error = [], str(e.detail)
    except Exception as e:
        outfits, error = [], str(e)
    return templates.TemplateResponse(request, "outfits.html",
        {"outfits": outfits, "error": error, "occasion": occasion})
@app.post("/choose", response_class=HTMLResponse)
def choose(session: SessionDep, item_ids: str = Form(), rationale: str = Form(), occasion: str = Form("everyday")):
    ids = [int(x) for x in item_ids.split(",")]
    create_outfit(session, ids, rationale, occasion)
    return HTMLResponse("<article><b>Logged.</b> Those items are now marked worn. Refresh the page.</article>")

@app.get("/debug/db")
def debug_db():
    return {"url": str(db.engine.url), "cwd": str(Path.cwd())}