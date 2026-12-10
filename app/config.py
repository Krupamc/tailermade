import os
from dotenv import load_dotenv, find_dotenv
from dotenv import load_dotenv, find_dotenv
from pathlib import Path

load_dotenv(find_dotenv(usecwd=True), override=False)

def get_required(name: str):
    value = os.getenv(name)

    if not value:
        raise RuntimeError(f"Missing required enviromental variable: {name} -Krupam")

    return value

# System Name:
system_name = os.getenv("SYSTEM_NAME", "KrupamC")
system_name + "'s TailerMade!"

develop = os.getenv("DEVELOP", False)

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