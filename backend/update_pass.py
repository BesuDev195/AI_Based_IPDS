import asyncio
from app.db.session import AsyncSessionLocal
from app.services.auth_service import get_auth_service

async def main():
    async with AsyncSessionLocal() as session:
        service = get_auth_service()
        user = await service.get_user_by_username(session, 'sysadmin')
        if user:
            await service.change_password(session, user, '123123')
            print("Password updated successfully.")
        else:
            print("User not found.")

asyncio.run(main())
