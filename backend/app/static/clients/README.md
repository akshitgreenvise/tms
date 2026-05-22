Client logos folder

Place client-specific branding assets under this folder using a predictable path pattern.

Recommended structure:

 - `backend/app/static/clients/<client-slug>/logo.<ext>` where `<ext>` can be `png`, `jpg`, `jpeg`, or `svg`.

Usage:
 - Upload the client's logo to `backend/app/static/clients/<client-slug>/logo.<ext>` using `png`, `jpg`, `jpeg`, or `svg`.
 - The API will auto-detect the first available `logo.png`, `logo.jpg`, `logo.jpeg`, or `logo.svg` if `logo_url` is empty or points to a missing static file.
 - You can also set the organization's `logo_url` in the database to `/static/clients/<client-slug>/logo.<ext>` to pin a specific file.

Notes:
- The FastAPI app must mount the `static` directory (e.g., using `StaticFiles`) to serve these files at the `/static` URL path. Add `aiofiles` to dependencies if not present.
- Example seed data (see `backend/app/seed.py`) can use an absolute URL or a `/static/...` path.

If you'd like, I can update `backend/app/main.py` to mount the static folder and add a simple upload endpoint.
