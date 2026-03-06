#!/bin/bash
set -e

echo "=== RiskNova Backend Starting ==="

echo ">> Waiting for PostgreSQL..."
python -c "
import asyncio, time
from sqlalchemy.ext.asyncio import create_async_engine
from backend.app.core.config import settings

async def wait():
    for i in range(30):
        try:
            engine = create_async_engine(settings.database_url)
            async with engine.connect() as conn:
                await conn.execute(type('T', (), {'text': __import__('sqlalchemy').text})().text('SELECT 1'))
            await engine.dispose()
            print('PostgreSQL is ready')
            return
        except Exception:
            print(f'Waiting for PostgreSQL... ({i+1}/30)')
            time.sleep(2)
    raise Exception('PostgreSQL not available')

asyncio.run(wait())
"

echo ">> Creating database tables..."
python -c "
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from backend.app.db.models import Base
from backend.app.core.config import settings

async def create_tables():
    engine = create_async_engine(settings.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()
    print('Tables created successfully')

asyncio.run(create_tables())
"

echo ">> Seeding database..."
python -m backend.app.db.seed

echo ">> Starting uvicorn..."
exec uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 "$@"
