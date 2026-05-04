import os
import urllib.parse
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

root_dir = Path(__file__).resolve().parents[2]
dotenv_path = root_dir / ".env"
load_dotenv(dotenv_path=dotenv_path)

# Pulls from Docker environment or uses local host when running outside container.
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL or DATABASE_URL.startswith("sqlite"):
    from dotenv import dotenv_values
    file_env = dotenv_values(dotenv_path)
    file_database_url = file_env.get("DATABASE_URL")
    if file_database_url:
        DATABASE_URL = file_database_url

if DATABASE_URL:
    parsed = urllib.parse.urlparse(DATABASE_URL)
    if parsed.hostname == "db" and not os.path.exists("/.dockerenv"):
        local_host = os.getenv("LOCAL_DB_HOST", "localhost")
        auth = ""
        if parsed.username:
            auth = parsed.username
            if parsed.password:
                auth += f":{parsed.password}"
            auth += "@"
        host_port = f"{local_host}:{parsed.port}" if parsed.port else local_host
        DATABASE_URL = urllib.parse.urlunparse(parsed._replace(netloc=f"{auth}{host_port}"))
        print(f"DATABASE_URL host resolved from db to {local_host} for local execution")
else:
    DATABASE_URL = "postgresql://user:password@localhost:5432/ticketing_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Use this in your FastAPI routes
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()