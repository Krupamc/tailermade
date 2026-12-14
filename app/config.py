import os
from dotenv import load_dotenv, find_dotenv
from dotenv import load_dotenv, find_dotenv
from pathlib import Path

load_dotenv(find_dotenv(usecwd=True), override=False)

def bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")

def get_required(name: str):
    value = os.getenv(name)

    if not value:
        raise RuntimeError(f"Missing required enviromental variable: {name} -Krupam")

    return value

# System Name:
system_name = os.getenv("SYSTEM_NAME", "KrupamC")
system_name += "'s TailerMade!"

develop = bool("DEVELOP")
weather_ttl = 60
nn
# Weather
lat = os.getenv("LAT", "")
long = os.getenv("LONG", "")
nws_user_agent = os.getenv("NWS_USER_AGENT", "")
station_url = os.getenv("STATION_URL")

# HC ai
custom_prompt = os.getenv("CUSTOM_PROMPT", "")
hc_api_key = get_required("HC_API_KEY")
hc_base_url = os.getenv("HC_BASE_URL", "https://ai.hackclub.com/proxy/v1")
hc_model = get_required("HC_MODEL")
recent_days_block = os.getenv("RECENT_DAYS_BLOCK")
recent_days_block = int(recent_days_block)

# DB:
postgres_db = os.getenv("POSTGRES_DB", "mesonet")
postgres_user = os.getenv("POSTGRES_USER", "mesonet")
postgres_password = get_required("POSTGRES_PASSWORD")
postgres_host = os.getenv("POSTGRES_HOST", "db")
postgres_port = os.getenv("POSTGRES_PORT", 5432)



database_url = (
    f"postgresql+psycopg://{postgres_user}:"
    f"{postgres_password}@{postgres_host}:"
    f"{postgres_port}/{postgres_db}"
)