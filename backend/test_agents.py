import asyncio
from app.db.session import AsyncSessionLocal
from app.services.agent_service import get_agent_service

async def main():
    async with AsyncSessionLocal() as session:
        service = get_agent_service()
        items, total = await service.list_agents(session)
        print("Total:", total)
        for item in items:
            print("Agent:", item.name, item.created_at)

asyncio.run(main())
