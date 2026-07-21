from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.core.resources import ResourcePaths


PAGE_FILES: Mapping[str, str] = {
    "/": "index.html",
    "/practice": "practice.html",
    "/quiz": "quiz.html",
    "/result": "result.html",
    "/data": "data.html",
    "/errors": "errors.html",
    "/weak": "weak.html",
    "/settings": "settings.html",
    "/ai-admin": "ai-admin.html",
}

# Polyfill __webpack_chunk_load__ / __webpack_require__ used by the
# @vitejs/plugin-rsc react-server-dom-webpack client.  In the Vinext
# production build chunks are already loaded via native ES module
# imports, so the polyfill returns a no-op resolved promise.
_WEBPACK_CHUNK_LOAD_POLYFILL = (
    "<script>"
    "self.__webpack_chunk_load__=self.__webpack_chunk_load__||function(){"
    "return Promise.resolve()"
    "};"
    "self.__webpack_require__=self.__webpack_require__||function(){"
    "return Promise.resolve({})"
    "};"
    "</script>"
)

# Regex patterns to strip Next.js / Turbopack artifacts from prerendered
# HTML that conflict with Vinext hydration.
_RE_NEXT_F_SCRIPT = re.compile(
    r"\s*<script>\s*"
    r"(?:\(?self\.__next_f\s*=\s*self\.__next_f\s*\|\|\s*\[\]\)?"
    r"|self\.__next_f)"
    r"\.push\(.*?</script>",
    re.DOTALL,
)
# Next.js/Turbopack async chunks – loaded via ES module imports instead.
_RE_NEXT_CHUNK_SCRIPT = re.compile(
    r'\s*<script\s[^>]*src\s*=\s*"[^"]*chunks/(?:0dbhjjzl8qfwv|0n4vwn9nn0s5j'
    r'|0ht900cau6_ur|03cnjj9mnzy_p|07lhk_q6pmm3r|turbopack-[^"]*|03~yq9q893hmn)'
    r'\.js"[^>]*>\s*</script>',
)


def _read_bootstrap_script(manifest_path: Path) -> str:
    """Extract bootstrap script tag from Vinext RSC assets manifest."""
    if not manifest_path.is_file():
        return ""
    try:
        raw = manifest_path.read_text(encoding="utf-8")
        match = re.search(r"export\s+default\s+(\{.*\})", raw, re.DOTALL)
        if not match:
            return ""
        manifest = json.loads(match.group(1))
        content = manifest.get("bootstrapScriptContent", "")
        if not content:
            return ""
        return f'<script type="module">{content}</script>'
    except (json.JSONDecodeError, OSError):
        return ""


def _rsc_data_filename(route_path: str) -> str:
    """Map route path to RSC data file name."""
    if route_path == "/":
        return "_index.json"
    return f"{route_path.replace('/', '_')}.json"


def _read_rsc_chunks(rsc_dir: Path, route_path: str) -> list[str]:
    """Read pre-generated Vinext RSC flight data chunks for a route."""
    file_path = rsc_dir / _rsc_data_filename(route_path)
    if not file_path.is_file():
        return []
    try:
        return json.loads(file_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def _build_vinext_rsc_script(
    chunks: list[str], route_path: str
) -> str:
    """Build __VINEXT_RSC__ inline script for Vinext client hydration."""
    payload = json.dumps(
        {
            "rsc": chunks,
            "params": {},
            "nav": {"pathname": route_path, "searchParams": []},
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    # Escape </script> to prevent premature HTML script close
    payload = payload.replace("</", "<\\/")
    return f"<script>self.__VINEXT_RSC__={payload}</script>"


def _patch_html(
    html: str,
    route_path: str,
    bootstrap_script: str,
    rsc_chunks: list[str],
) -> str:
    """Inject Vinext RSC data, bootstrap script, and webpack polyfill into prerendered HTML.

    Also strips Next.js ``__next_f`` scripts and Turbopack chunk scripts that
    conflict with Vinext hydration.
    """
    # Strip Next.js __next_f inline scripts (Vinext uses __VINEXT_RSC__ instead)
    html = _RE_NEXT_F_SCRIPT.sub("", html)
    # Strip Next.js / Turbopack async chunk <script> tags
    html = _RE_NEXT_CHUNK_SCRIPT.sub("", html)

    # Inject __webpack_chunk_load__ / __webpack_require__ polyfill
    html = html.replace("<head>", "<head>" + _WEBPACK_CHUNK_LOAD_POLYFILL, 1)

    scripts = ""
    if rsc_chunks:
        scripts += _build_vinext_rsc_script(rsc_chunks, route_path)
    if bootstrap_script:
        scripts += bootstrap_script
    if scripts:
        html = html.replace("</body>", scripts + "</body>")
    return html


def install_frontend_routes(
    app: FastAPI,
    resources: ResourcePaths | None = None,
    *,
    required: bool = False,
) -> None:
    """Install an explicit frontend route allowlist and read-only assets mount."""
    paths = resources or ResourcePaths.discover()
    try:
        paths.validate_frontend()
    except FileNotFoundError:
        if required:
            raise
        return
    app.mount(
        "/assets",
        StaticFiles(directory=str(paths.frontend_assets), check_dir=True),
        name="frontend-assets",
    )

    bootstrap_script = _read_bootstrap_script(
        paths.frontend_pages.parent / "__vite_rsc_assets_manifest.js"
    )

    rsc_data_dir = paths.frontend_pages.parent / "rsc-data"
    has_patch = bool(bootstrap_script) and rsc_data_dir.is_dir()

    favicon = paths.frontend_client / "favicon.svg"
    if favicon.is_file():
        async def frontend_favicon() -> FileResponse:
            return FileResponse(favicon, media_type="image/svg+xml")

        app.add_api_route(
            "/favicon.svg",
            frontend_favicon,
            methods=["GET"],
            include_in_schema=False,
            name="frontend-favicon-svg",
        )
        app.add_api_route(
            "/favicon.ico",
            frontend_favicon,
            methods=["GET"],
            include_in_schema=False,
            name="frontend-favicon-ico",
        )

    for route_path, filename in PAGE_FILES.items():
        page = paths.frontend_pages / filename

        if has_patch:
            _html = page.read_text(encoding="utf-8")
            rsc_chunks = _read_rsc_chunks(rsc_data_dir, route_path)
            _html = _patch_html(_html, route_path, bootstrap_script, rsc_chunks)

            def create_page_handler(html_content: str):
                async def frontend_page() -> HTMLResponse:
                    return HTMLResponse(html_content)

                return frontend_page

            handler = create_page_handler(_html)
        else:

            def create_page_handler(file_path: Path):
                async def frontend_page() -> FileResponse:
                    return FileResponse(file_path, media_type="text/html; charset=utf-8")

                return frontend_page

            handler = create_page_handler(page)

        app.add_api_route(
            route_path,
            handler,
            methods=["GET"],
            include_in_schema=False,
            name=f"frontend-{filename.removesuffix('.html')}",
        )