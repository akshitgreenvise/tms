"""Backfill organization.logo_url from files in app/static/clients/<slug>/logo.*
Run: python -m app.scripts.backfill_logos
"""
import asyncio

from sqlalchemy import select

from app.core.branding import (
    clients_static_base,
    find_client_logo_url,
    CLIENT_LOGO_EXTENSIONS,
    CLIENT_LOGO_OUTPUT_SIZE,
    CLIENT_LOGO_OUTPUT_NAME,
)
from app.core.database import AsyncSessionLocal, init_db
from app.models.organization import Organization


async def main():
    await init_db()
    base = clients_static_base()
    async with AsyncSessionLocal() as db:
        for org in (await db.execute(select(Organization))).scalars().all():
            slug = org.slug
            candidate = find_client_logo_url(slug, org.logo_url)
            client_dir = base / slug
            if candidate and candidate != org.logo_url and candidate.startswith("/static/clients/"):
                org.logo_url = candidate
                db.add(org)
                print(f"Updated org {org.name} -> {candidate}")
            else:
                # Try to find existing logo files and generate a standardized PNG
                if client_dir.exists():
                    found = False
                    for ext in CLIENT_LOGO_EXTENSIONS:
                        src = client_dir / f"logo{ext}"
                        if src.is_file():
                            found = True
                            # If SVG, just point to it
                            if ext == ".svg":
                                candidate = f"/static/clients/{slug}/{src.name}"
                                if candidate != org.logo_url:
                                    org.logo_url = candidate
                                    db.add(org)
                                    print(f"Updated org {org.name} -> {candidate}")
                                break

                            # Raster image: create a square PNG at the configured size
                            try:
                                from io import BytesIO
                                from PIL import Image

                                with open(src, "rb") as f:
                                    content = f.read()

                                img = Image.open(BytesIO(content)).convert("RGBA")
                                size = CLIENT_LOGO_OUTPUT_SIZE
                                img.thumbnail((size, size), Image.LANCZOS)
                                canvas = Image.new("RGBA", (size, size), (255, 255, 255, 0))
                                x = (size - img.width) // 2
                                y = (size - img.height) // 2
                                canvas.paste(img, (x, y), img)

                                target = client_dir / CLIENT_LOGO_OUTPUT_NAME
                                canvas.save(target, format="PNG")
                                candidate = f"/static/clients/{slug}/{target.name}"
                                if candidate != org.logo_url:
                                    org.logo_url = candidate
                                    db.add(org)
                                    print(f"Resized and updated org {org.name} -> {candidate}")
                                break
                            except Exception as e:
                                print(f"Could not process {src}: {e}")
                                # Fallback: point to the raw file
                                candidate = f"/static/clients/{slug}/{src.name}"
                                if candidate != org.logo_url:
                                    org.logo_url = candidate
                                    db.add(org)
                                    print(f"Updated org {org.name} -> {candidate}")
                                break

                    if not found:
                        print(f"No supported logo found for org {org.name}")
        await db.commit()


if __name__ == "__main__":
    asyncio.run(main())
