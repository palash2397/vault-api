# database.py
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from config.config import settings

  

DATABASE_URL = settings.database_url

# 1. Connection pool to MySQL
engine = create_async_engine(DATABASE_URL, echo=True)

# 2. Factory that creates a DB session for each request
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


# 3. Base class for all your database tables (like TypeORM's BaseEntity)
class Base(DeclarativeBase):
    pass


# 4. Dependency for routes (opens a DB session, closes it when the request finishes)
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session