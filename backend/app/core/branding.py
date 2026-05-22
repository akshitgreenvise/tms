from pathlib import Path

CLIENT_LOGO_EXTENSIONS = (".png", ".jpg", ".jpeg", ".svg")

# Standardized output filename for processed logos (backend will generate this)
CLIENT_LOGO_OUTPUT_NAME = "logo.png"
# Size (square in pixels) to produce for raster logos. Frontend uses 56px in some places
# and 40px in others; producing a 56px square ensures good quality while allowing
# the frontend to scale down to 40px where needed.
CLIENT_LOGO_OUTPUT_SIZE = 56


def clients_static_base() -> Path:
    return Path(__file__).resolve().parents[1] / "static" / "clients"


def find_client_logo_url(slug: str | None, configured_url: str | None = None) -> str | None:
    if not slug:
        return configured_url

    if configured_url and not configured_url.startswith("/static/clients/"):
        return configured_url

    base = clients_static_base()
    if configured_url:
        relative_path = configured_url.removeprefix("/static/clients/")
        configured_path = base / relative_path
        if configured_path.is_file():
            return configured_url

    client_dir = base / slug
    for extension in CLIENT_LOGO_EXTENSIONS:
        candidate = client_dir / f"logo{extension}"
        if candidate.is_file():
            return f"/static/clients/{slug}/{candidate.name}"

    return None
