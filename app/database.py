from sqlmodel import Session, SQLModel, create_engine, text
from typing import Annotated
from fastapi import Depends
import config as cfg

# Sqlite
print(f"devleop: {cfg.develop}")
if cfg.develop == True:
    sqlite_file_name = "database.db" 

    sqlite_url = f"sqlite:///{sqlite_file_name}"
    print(f"sql_url: {sqlite_url}")
    engine = create_engine(sqlite_url, connect_args={"check_same_thread": False})

#Postgres through docker
# else:
#     engine = create_engine(cfg.database_url, pool_pre_ping=True)

def create_db_table():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session

SessionDep = Annotated[Session, Depends(get_session)]