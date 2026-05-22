"""Set BRPL organization's logo_url to the first available static logo file.
Run: python -m app.scripts.set_brpl_logo
"""
import asyncio

from app.core.branding import find_client_logo_url
from app.core.database import AsyncSessionLocal, init_db
from sqlalchemy import select
from app.models.organization import Organization


async def main():
    await init_db()
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(Organization).where(Organization.slug == "brpl"))
        org = res.scalar_one_or_none()
        if not org:
            print("brpl org not found")
            return
        chosen = find_client_logo_url(org.slug, None)
        print("chosen:", chosen)
        org.logo_url = chosen
        db.add(org)
        await db.commit()
        print("updated brpl logo_url to", chosen)


if __name__ == "__main__":
    asyncio.run(main())
