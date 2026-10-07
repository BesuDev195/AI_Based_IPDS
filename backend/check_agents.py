import asyncio
from app.db.session import AsyncSessionLocal
from app.services.agent_service import get_agent_service
from app.models.agent import Agent
from sqlalchemy import select

async def main():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Agent))
        for ag in result.scalars().all():
            print(f"ID: {ag.id}, Name: {ag.name}, Status DB: {ag.status}, Last HB: {ag.last_heartbeat}")

asyncio.run(main())
