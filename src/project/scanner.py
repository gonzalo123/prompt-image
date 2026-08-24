import os
import re
from collections.abc import Iterator
from pathlib import Path

from src.domain.project import ProjectFile, ProjectSnapshot


class ProjectScanner:
    """Build a useful project summary without forwarding the whole checkout."""

    ignored_directories = {
        ".git",
        ".idea",
        ".codegraph",
        ".hg",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
        ".venv",
        ".terraform",
        "__pycache__",
        "build",
        "coverage",
        "dist",
        "htmlcov",
        "node_modules",
        "output",
        "venv",
    }
    ignored_suffixes = {
        ".7z",
        ".db",
        ".gif",
        ".gz",
        ".ico",
        ".jpeg",
        ".jpg",
        ".lock",
        ".mp3",
        ".mp4",
        ".png",
        ".pyc",
        ".sqlite",
        ".tar",
        ".wav",
        ".webp",
        ".zip",
        ".der",
        ".p12",
        ".pfx",
        ".tfstate",
        ".tfvars",
    }
    ignored_names = {
        ".env",
        ".env.local",
        "credentials",
        "id_rsa",
        "secrets.yml",
        "secrets.yaml",
    }
    sensitive_name_pattern = re.compile(
        r"(^|[._-])(secret|secrets|credential|credentials|password|passwd|token|apikey|api_key|private)([._-]|$)",
        re.IGNORECASE,
    )
    env_name_pattern = re.compile(r"^\.env(?:\..+)?$", re.IGNORECASE)
    secret_content_patterns = (
        re.compile(r"-----BEGIN [A-Z ]+PRIVATE KEY-----"),
        re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
        re.compile(
            r"(?i)\b(?:aws_secret_access_key|api[_-]?key|secret[_-]?key|access[_-]?token|password|passwd)\b\s*[:=]\s*[\"']?[^\s\"']{12,}"
        ),
        re.compile(r"\b(?:ghp|github_pat|xox[baprs])_[A-Za-z0-9_-]{20,}\b"),
    )
    priority_names = {
        "README",
        "README.md",
        "Dockerfile",
        "Makefile",
        "compose.yml",
        "compose.yaml",
        "pyproject.toml",
        "package.json",
        "requirements.txt",
        "go.mod",
        "Cargo.toml",
    }
    source_suffixes = {
        ".css",
        ".go",
        ".html",
        ".java",
        ".js",
        ".jsx",
        ".php",
        ".py",
        ".rb",
        ".rs",
        ".sql",
        ".ts",
        ".tsx",
        ".vue",
        ".yaml",
        ".yml",
    }

    def __init__(self, max_files: int = 24, max_file_bytes: int = 12_000) -> None:
        self.max_files = max_files
        self.max_file_bytes = max_file_bytes

    def scan(self, root: Path) -> ProjectSnapshot:
        root = root.expanduser().resolve()
        if not root.is_dir():
            raise ValueError(f"Project path is not a directory: {root}")

        files = list(self._iter_candidate_files(root))
        files.sort(key=lambda path: (self._priority(path), str(path.relative_to(root))))
        tree = [str(path.relative_to(root)) for path in files[:200]]
        selected = self._select_files(files, root)
        return ProjectSnapshot(
            name=root.name,
            technologies=self._technologies(files),
            tree=tree,
            selected_files=selected,
        )

    def _iter_candidate_files(self, root: Path) -> Iterator[Path]:
        for current, directories, filenames in os.walk(root):
            directories[:] = sorted(
                directory
                for directory in directories
                if directory not in self.ignored_directories
            )
            for filename in sorted(filenames):
                path = Path(current) / filename
                if self._is_candidate(path, root):
                    yield path

    def _is_candidate(self, path: Path, root: Path) -> bool:
        if not path.is_file() or path.is_symlink():
            return False
        relative = path.relative_to(root)
        if any(part in self.ignored_directories for part in relative.parts):
            return False
        if (
            path.name in self.ignored_names
            or self.env_name_pattern.fullmatch(path.name)
            or self.sensitive_name_pattern.search(path.name)
            or path.suffix.lower() in self.ignored_suffixes
        ):
            return False
        if path.name.endswith((".pem", ".key", ".crt")):
            return False
        return True

    def _select_files(self, files: list[Path], root: Path) -> list[ProjectFile]:
        selected: list[ProjectFile] = []
        for path in files:
            relative = path.relative_to(root)
            if not self._is_relevant(path, relative):
                continue
            try:
                content = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if not content.strip():
                continue
            if self._contains_secret_pattern(content):
                continue
            selected.append(
                ProjectFile(
                    path=str(relative),
                    content=content[: self.max_file_bytes],
                )
            )
            if len(selected) >= self.max_files:
                break
        return selected

    def _contains_secret_pattern(self, content: str) -> bool:
        return any(pattern.search(content) for pattern in self.secret_content_patterns)

    def _is_relevant(self, path: Path, relative: Path) -> bool:
        if path.name in self.priority_names:
            return True
        if path.suffix.lower() not in self.source_suffixes:
            return False
        return any(part in {"src", "app", "backend", "frontend", "lib", "server"} for part in relative.parts)

    def _priority(self, path: Path) -> int:
        if path.name in self.priority_names:
            return 0
        if path.suffix.lower() in self.source_suffixes:
            return 1
        return 2

    def _technologies(self, files: list[Path]) -> list[str]:
        names = {path.name for path in files}
        suffixes = {path.suffix.lower() for path in files}
        technologies: list[str] = []
        if "pyproject.toml" in names or ".py" in suffixes:
            technologies.append("Python")
        if "package.json" in names or suffixes & {".js", ".jsx", ".ts", ".tsx", ".vue"}:
            technologies.append("JavaScript/TypeScript")
        if "Dockerfile" in names or names & {"compose.yml", "compose.yaml"}:
            technologies.append("Docker")
        if "go.mod" in names or ".go" in suffixes:
            technologies.append("Go")
        if "Cargo.toml" in names or ".rs" in suffixes:
            technologies.append("Rust")
        if "Makefile" in names:
            technologies.append("Make")
        return technologies
