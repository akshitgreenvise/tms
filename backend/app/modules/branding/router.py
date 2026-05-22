from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.branding import CLIENT_LOGO_EXTENSIONS, clients_static_base
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.organization import Organization

router = APIRouter(prefix="/api/v1/clients", tags=["clients"])


def _clients_base() -> Path:
    return clients_static_base()


@router.post("/{slug}/logo", status_code=200)
async def upload_logo(
    slug: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_user),
):
    # require organization-level admin (owner or role_level >= 80)
    membership = user.membership
    if not membership or membership.role_level < 80:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")

    base = _clients_base()
    target_dir = base / slug
    target_dir.mkdir(parents=True, exist_ok=True)

    # Read uploaded bytes
    content = await file.read()

    # Determine provided suffix and normalize
    suffix = (Path(file.filename).suffix or ".png").lower()
    if suffix not in CLIENT_LOGO_EXTENSIONS:
        suffix = ".png"

    # If SVG, preserve and save as-is. For raster images, generate a
    # standardized square PNG at the configured output size so the frontend
    # sees consistent dimensions.
    if suffix == ".svg":
        target_path = target_dir / f"logo{suffix}"
        import aiofiles
        try:
            async with aiofiles.open(target_path, "wb") as out:
                await out.write(content)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")
    else:
        # Attempt in-memory image processing using Pillow; fall back to saving
        # the raw upload if processing fails.
        try:
            from io import BytesIO
            from PIL import Image
            from app.core.branding import CLIENT_LOGO_OUTPUT_SIZE, CLIENT_LOGO_OUTPUT_NAME

            buf = BytesIO(content)
            img = Image.open(buf)
            img = img.convert("RGBA")

            size = CLIENT_LOGO_OUTPUT_SIZE
            img.thumbnail((size, size), Image.LANCZOS)

            # Create a square canvas and center the thumbnail
            canvas = Image.new("RGBA", (size, size), (255, 255, 255, 0))
            x = (size - img.width) // 2
            y = (size - img.height) // 2
            canvas.paste(img, (x, y), img)

            out_buf = BytesIO()
            canvas.save(out_buf, format="PNG")
            out_bytes = out_buf.getvalue()

            target_path = target_dir / CLIENT_LOGO_OUTPUT_NAME
            import aiofiles
            async with aiofiles.open(target_path, "wb") as out:
                await out.write(out_bytes)
        except Exception:
            # Fallback - save original upload
            import aiofiles
            target_path = target_dir / f"logo{suffix}"
            try:
                async with aiofiles.open(target_path, "wb") as out:
                    await out.write(content)
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Failed to save file after processing error: {e}")

    # use raw query to find org by slug
    from sqlalchemy import select as _select

    org_res = await db.execute(_select(Organization).where(Organization.slug == slug))
    org = org_res.scalar_one_or_none()
    logo_url = f"/static/clients/{slug}/{target_path.name}"
    if org:
        org.logo_url = logo_url
        db.add(org)
        await db.flush()

    return {"slug": slug, "logo_url": logo_url}
