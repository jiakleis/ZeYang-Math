from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules


PROJECT_ROOT = Path(SPEC).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"

def collect_runtime_tree(source: Path, destination: str):
    """Collect required runtime files without Python cache artifacts."""
    return [
        (
            str(path),
            (Path(destination) / path.parent.relative_to(source)).as_posix(),
        )
        for path in source.rglob("*")
        if path.is_file()
        and "__pycache__" not in path.parts
        and path.suffix != ".pyc"
    ]

datas = [
    (str(BACKEND_ROOT / "alembic.ini"), "backend"),
    (str(PROJECT_ROOT / "database" / "seeds"), "database/seeds"),
    (
        str(BACKEND_ROOT / "app" / "ai" / "prompts" / "templates"),
        "app/ai/prompts/templates",
    ),
    (
        str(PROJECT_ROOT / "dist" / "server" / "prerendered-routes"),
        "dist/server/prerendered-routes",
    ),
    (str(PROJECT_ROOT / "dist" / "client"), "dist/client"),
    (
        str(PROJECT_ROOT / "dist" / "server" / "__vite_rsc_assets_manifest.js"),
        "dist/server",
    ),
    (
        str(PROJECT_ROOT / "dist" / "server" / "rsc-data"),
        "dist/server/rsc-data",
    ),
]
datas += collect_runtime_tree(BACKEND_ROOT / "alembic", "backend/alembic")

hiddenimports = sorted(set(
    collect_submodules("uvicorn")
    + collect_submodules("alembic")
    + collect_submodules("webview")
    + [
        "app.main",
        "sqlalchemy.dialects.sqlite",
        "sqlalchemy.dialects.sqlite.pysqlite",
    ]
))

a = Analysis(
    [str(PROJECT_ROOT / "desktop" / "entrypoint.py")],
    pathex=[str(PROJECT_ROOT), str(BACKEND_ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "node_modules"],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="泽洋初中数学学习系统",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="ZeyangMath",
)
