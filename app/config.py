import os

def get_required(name: str):
    value = os.getenv(name)

    if not value:
        raise RuntimeError(f"Missing required enviromental variable: {name}")

    return value

# System Name:
system_name = os.getenv("SYSTEM_NAME", "KrupamC")
system_name + "'s TailerMade!"

# DB:
postgres_db = os.getenv("POSTGRES_DB", "mesonet")
postgres_user = os.getenv("POSTGRES_USER", "mesonet")
postgres_password = get_required("POSTGRES_PASSWORD")
postgres_host = os.getenv("POSTGRES_HOST", "db")
postgres_port = get_required("POSTGRES_PORT", 5432)

database_url = (
    f"postgresql+psycopg://{postgres_user}:"
    f"{postgres_password}@{postgres_host}:"
    f"{postgres_port}/{postgres_db}"
)