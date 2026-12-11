from sqlalchemy import text
from room_service.app.database import engine

with engine.connect() as connection:
    result = connection.execute(text("SELECT version()"))
    print(result.scalar())

print("Database connection successful!")