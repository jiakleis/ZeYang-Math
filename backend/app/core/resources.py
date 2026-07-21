from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys


@dataclass(frozen=True, slots=True)
class ResourcePaths:
    """Resolve read-only application resources in source and PyInstaller builds."""

    root: Path
    backend: Path
    alembic_ini: Path
    alembic_scripts: Path
    knowledge_seed: Path
    question_seed: Path
    frontend_pages: Path
    frontend_client: Path
    frontend_assets: Path

    @classmethod
    def discover(cls, bundle_root: Path | None = None) -> "ResourcePaths":
        if bundle_root is None:
            frozen_root = getattr(sys, "_MEIPASS", None)
            bundle_root = (
                Path(frozen_root)
                if frozen_root
                else Path(__file__).resolve().parents[3]
            )
        root = bundle_root.resolve()
        backend = root / "backend"
        return cls(
            root=root,
            backend=backend,
            alembic_ini=backend / "alembic.ini",
            alembic_scripts=backend / "alembic",
            knowledge_seed=(
                root
                / "database"
                / "seeds"
                / "knowledge_points"
                / "knowledge_points.v1.json"
            ),
            question_seed=(
                root
                / "database"
                / "seeds"
                / "questions"
                / "questions.v1.json"
            ),
            frontend_pages=root / "dist" / "server" / "prerendered-routes",
            frontend_client=root / "dist" / "client",
            frontend_assets=root / "dist" / "client" / "assets",
        )

    def validate(self) -> None:
        required = (
            self.alembic_ini,
            self.alembic_scripts,
            self.knowledge_seed,
            self.question_seed,
        )
        missing = [str(path) for path in required if not path.exists()]
        if missing:
            raise FileNotFoundError("Application resources are incomplete")

    def validate_frontend(self) -> None:
        required = (
            self.frontend_pages / "index.html",
            self.frontend_assets,
        )
        if any(not path.exists() for path in required):
            raise FileNotFoundError("Frontend production resources are incomplete")
