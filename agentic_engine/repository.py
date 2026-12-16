from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any


IGNORED_DIRECTORIES = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "bin",
    "obj",
    "dist",
    "build",
}
IGNORED_FILES = {
    ".env",
    ".env.local",
    "id_rsa",
    "id_ed25519",
    "credentials",
    "secrets.json",
}
SOURCE_SUFFIXES = {
    ".cs",
    ".go",
    ".java",
    ".js",
    ".py",
    ".rb",
    ".rs",
    ".ts",
    ".tsx",
}
MANIFEST_NAMES = {
    "Cargo.toml",
    "Directory.Build.props",
    "go.mod",
    "package.json",
    "pom.xml",
    "pyproject.toml",
    "requirements.txt",
    "sln",
}
MAX_FILES = 1000
MAX_MANIFEST_BYTES = 16_384


class RepositoryAnalyzer:
    def analyze(self, repo_path: str | None, requirement: str) -> dict[str, Any]:
        if repo_path is None:
            return {
                "provided": False,
                "read_only": True,
                "files_scanned": 0,
                "languages": [],
                "manifests": [],
                "relevant_files": [],
                "architecture_signals": ["No repository supplied; treating request as greenfield."],
            }

        root = Path(repo_path).expanduser().resolve(strict=True)
        if not root.is_dir():
            raise ValueError(f"Repository path is not a directory: {root}")

        files: list[Path] = []
        for current, directories, filenames in os.walk(root, followlinks=False):
            current_path = Path(current)
            directories[:] = sorted(
                name
                for name in directories
                if name not in IGNORED_DIRECTORIES
                and not (current_path / name).is_symlink()
            )
            for filename in sorted(filenames):
                candidate = current_path / filename
                if filename.casefold() in IGNORED_FILES or candidate.is_symlink():
                    continue
                if candidate.is_file():
                    files.append(candidate)
                    if len(files) >= MAX_FILES:
                        break
            if len(files) >= MAX_FILES:
                break

        relative = [path.relative_to(root).as_posix() for path in files]
        suffixes = sorted({path.suffix.lower() for path in files if path.suffix})
        manifests = [
            name
            for name in relative
            if Path(name).name in MANIFEST_NAMES
            or name.casefold().endswith((".sln", ".csproj", ".fsproj", ".vbproj"))
        ]

        terms = {
            word.casefold()
            for word in requirement.replace("/", " ").replace("-", " ").split()
            if len(word) >= 4
        }
        relevant: list[str] = []
        for name in relative:
            path = root / Path(name)
            if path.suffix.lower() not in SOURCE_SUFFIXES:
                continue
            name_terms = {
                term
                for part in path.parts
                for term in re.split(r"[^a-zA-Z0-9]+", part.casefold())
                if len(term) >= 4
            }
            if terms.intersection(name_terms):
                relevant.append(name)

        signals = []
        if manifests:
            signals.append(f"Build/dependency manifests found: {len(manifests)}.")
        if any("test" in name.casefold() for name in relative):
            signals.append("Test-related paths found.")
        if any("api" in name.casefold() or "controller" in name.casefold() for name in relative):
            signals.append("API/controller naming signals found.")
        if len(files) >= MAX_FILES:
            signals.append(f"File scan capped at {MAX_FILES} entries.")
        if not signals:
            signals.append("Repository structure scanned; no standard architecture signals detected.")

        return {
            "provided": True,
            "root": str(root),
            "read_only": True,
            "files_scanned": len(files),
            "languages": suffixes,
            "manifests": manifests[:100],
            "relevant_files": relevant[:100],
            "architecture_signals": signals,
        }
