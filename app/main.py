from dotenv import load_dotenv, find_dotenv
import config as cfg
# Developer mode (allows env variables in desktop)
if cfg.develop == True:
    load_dotenv(find_dotenv(), override=False)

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

import database as db
import model as m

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
def root(request: Request):
    return {"ok": True}