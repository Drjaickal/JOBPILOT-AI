
from __future__ import annotations

import os
import re
from typing import Any
from urllib.parse import quote

import httpx


class GitHubInspectionError(Exception):
    """Raised when GitHub source inspection fails."""


class GitHubSourceInspector:
    """Safely inspects selected text files from a public GitHub repository."""

    API_BASE = "https://api.github.com"
    RAW_BASE = "https://raw.githubusercontent.com"

    MAX_FILES = 20
    MAX_FILE_BYTES = 40_000
    MAX_TOTAL_BYTES = 250_000

    SKIP_DIRS = {
        ".git", ".github", ".venv", "venv", "env",
        "node_modules", "__pycache__", ".next", "dist",
        "build", "coverage", ".pytest_cache", ".mypy_cache",
        ".idea", ".vscode", "vendor", "target", "out",
        "release", "debug", "site-packages",
    }

    SKIP_EXTENSIONS = {
        ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico",
        ".pdf", ".zip", ".gz", ".exe", ".dll", ".so",
        ".pyc", ".class", ".jar", ".woff", ".woff2",
        ".ttf", ".mp4", ".mp3", ".lock", ".db",
        ".sqlite", ".sqlite3", ".bin", ".wasm",
    }

    ALLOWED_EXTENSIONS = {
        ".py", ".pyi", ".js", ".jsx", ".ts", ".tsx",
        ".java", ".go", ".rs", ".cpp", ".c", ".h",
        ".cs", ".php", ".rb", ".swift", ".kt",
        ".html", ".css", ".scss", ".sql", ".sh",
        ".ps1", ".yml", ".yaml", ".toml", ".ini",
        ".json", ".xml", ".md",
    }

    IMPORTANT_FILENAMES = {
        "package.json", "requirements.txt", "pyproject.toml",
        "setup.py", "setup.cfg", "dockerfile",
        "docker-compose.yml", "docker-compose.yaml",
        "compose.yml", "compose.yaml", "cargo.toml",
        "go.mod", "pom.xml", "build.gradle", "makefile",
        "prisma.schema", "schema.prisma",
    }

    SKIP_FILENAMES = {
        ".env", ".env.local", ".env.production",
        ".env.development", "id_rsa", "id_ed25519",
        "credentials", "secrets.json", "service-account.json",
    }

    # Match a complete assignment line. The key is checked separately
    # to avoid fragile regex matching of prefixes and suffixes.
    ASSIGNMENT_LINE_PATTERN = re.compile(
        r"""^(?P<indent>\s*)"""
        r"""(?P<export>export\s+)?"""
        r"""(?P<key>["']?[A-Za-z0-9_.-]+["']?)"""
        r"""(?P<separator>\s*[:=]\s*)"""
        r"""(?P<value>.*)$""",
        re.IGNORECASE,
    )

    SECRET_KEY_WORDS = (
        "apikey",
        "accesstoken",
        "refreshtoken",
        "authtoken",
        "clientsecret",
        "secretkey",
        "privatekey",
        "password",
        "passwd",
        "credential",
        "authorization",
    )

    PEM_PATTERN = re.compile(
        r"-----BEGIN [^-]*PRIVATE KEY-----.*?"
        r"-----END [^-]*PRIVATE KEY-----",
        re.DOTALL,
    )

    BEARER_PATTERN = re.compile(
        r"(?i)(Bearer\s+)[A-Za-z0-9._~+/=-]+"
    )

    def __init__(
        self,
        timeout: float = 20.0,
        max_files: int = MAX_FILES,
        max_file_bytes: int = MAX_FILE_BYTES,
        max_total_bytes: int = MAX_TOTAL_BYTES,
    ):
        self.max_files = max(1, min(max_files, 50))
        self.max_file_bytes = max(1, max_file_bytes)
        self.max_total_bytes = max(1, max_total_bytes)

        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "JOBPILOT-AI",
        }

        token = os.getenv("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"

        # Authenticated client: GitHub API only.
        self.client = httpx.Client(
            headers=headers,
            timeout=timeout,
            follow_redirects=True,
        )

        # Unauthenticated client: raw repository files only.
        self.raw_client = httpx.Client(
            headers={"User-Agent": "JOBPILOT-AI"},
            timeout=timeout,
            follow_redirects=True,
        )

    def close(self) -> None:
        self.client.close()
        self.raw_client.close()

    @staticmethod
    def _validate_repository(full_name: str) -> tuple[str, str]:
        parts = full_name.split("/")

        if len(parts) != 2:
            raise ValueError(
                "Repository must use owner/repository format."
            )

        owner, repo = parts
        pattern = re.compile(r"^[A-Za-z0-9_.-]+$")

        if not pattern.fullmatch(owner):
            raise ValueError("Invalid GitHub owner.")

        if not pattern.fullmatch(repo):
            raise ValueError("Invalid GitHub repository name.")

        return owner, repo

    def _api_get(self, url: str) -> dict[str, Any]:
        try:
            response = self.client.get(url)

            if response.status_code == 403:
                remaining = response.headers.get(
                    "X-RateLimit-Remaining", "unknown"
                )
                raise GitHubInspectionError(
                    "GitHub API rate limit or permission issue. "
                    f"Remaining requests: {remaining}"
                )

            if response.status_code == 404:
                raise GitHubInspectionError(
                    "Repository or Git tree was not found."
                )

            response.raise_for_status()
            return response.json()

        except httpx.HTTPError as exc:
            raise GitHubInspectionError(
                f"GitHub API request failed: {exc}"
            ) from exc

    def _should_skip(self, path: str) -> bool:
        parts = path.split("/")
        filename = parts[-1].lower()

        if any(part.lower() in self.SKIP_DIRS for part in parts):
            return True

        if filename in self.SKIP_FILENAMES:
            return True

        if filename.startswith(".env."):
            return True

        if filename.endswith(
            (".pem", ".key", ".p12", ".pfx", ".keystore")
        ):
            return True

        extension = os.path.splitext(filename)[1].lower()
        return extension in self.SKIP_EXTENSIONS

    def _is_candidate_file(self, path: str) -> bool:
        if not path or self._should_skip(path):
            return False

        filename = path.split("/")[-1].lower()
        extension = os.path.splitext(filename)[1].lower()

        return (
            filename in self.IMPORTANT_FILENAMES
            or filename == "dockerfile"
            or extension in self.ALLOWED_EXTENSIONS
        )

    @staticmethod
    def _file_priority(path: str) -> tuple[int, int, str]:
        normalized = path.lower()
        filename = normalized.split("/")[-1]

        # Priority 0: dependency manifests and configuration.
        if filename in {
            "package.json", "requirements.txt",
            "pyproject.toml", "setup.py", "setup.cfg",
            "cargo.toml", "go.mod", "pom.xml",
            "build.gradle", "dockerfile",
            "docker-compose.yml", "docker-compose.yaml",
            "compose.yml", "compose.yaml",
            "schema.prisma", "prisma.schema",
        }:
            priority = 0

        # Priority 1: application entry points.
        elif filename in {
            "main.py", "app.py", "server.py",
            "main.ts", "main.tsx", "app.ts",
            "app.tsx", "index.ts", "index.js",
            "manage.py", "wsgi.py", "asgi.py",
        }:
            priority = 1

        # Check tests BEFORE broad /api/, /app/ and /src/ matches.
        elif (
            "/tests/" in normalized
            or "/test/" in normalized
            or filename.startswith("test_")
            or filename.endswith("_test.py")
            or filename.endswith(".test.ts")
            or filename.endswith(".test.tsx")
            or filename.endswith(".test.js")
            or filename.endswith(".spec.ts")
            or filename.endswith(".spec.tsx")
            or filename.endswith(".spec.js")
        ):
            priority = 4

        # Priority 2: backend, AI, database and core modules.
        elif any(
            marker in normalized
            for marker in (
                "/ai_engine/", "/services/", "/models/",
                "/database/", "/db/", "/core/",
                "/backend/", "/api/", "/routes/",
                "/controllers/",
            )
        ):
            priority = 2

        # Priority 3: remaining application source.
        elif "/src/" in normalized or "/app/" in normalized:
            priority = 3

        else:
            priority = 5

        return priority, len(path), path

    @classmethod
    def _is_secret_key(cls, key: str) -> bool:
        # Remove quotes and separators so names such as
        # POSTGRES_PASSWORD and GEMINI_API_KEY normalize correctly.
        normalized = re.sub(
            r"[^a-z0-9]",
            "",
            key.strip().strip("\"'").lower(),
        )

        return any(
            word in normalized
            for word in cls.SECRET_KEY_WORDS
        )

    @classmethod
    def _redact_assignment_line(cls, line: str) -> str:
        match = cls.ASSIGNMENT_LINE_PATTERN.match(line)

        if not match:
            return line

        key = match.group("key")

        if not cls._is_secret_key(key):
            return line

        value = match.group("value")

        # Preserve JSON commas and YAML comments where possible.
        trailing = ""
        comment = ""

        if value.rstrip().endswith(","):
            trailing = ","
            value = value.rstrip()[:-1]

        # Preserve a simple trailing YAML comment.
        comment_match = re.search(r"\s+#.*$", value)
        if comment_match:
            comment = comment_match.group(0)
            value = value[:comment_match.start()]

        if not value.strip():
            return line

        return (
            match.group("indent")
            + (match.group("export") or "")
            + key
            + match.group("separator")
            + '"[REDACTED]"'
            + trailing
            + comment
        )

    @classmethod
    def redact_secrets(cls, content: str) -> str:
        """Redact common secret assignments and private-key blocks."""

        content = cls.PEM_PATTERN.sub(
            "[REDACTED PRIVATE KEY]",
            content,
        )

        content = cls.BEARER_PATTERN.sub(
            r"\1[REDACTED]",
            content,
        )

        lines = content.splitlines(keepends=True)

        return "".join(
            cls._redact_assignment_line(line.rstrip("\r\n"))
            + ("\r\n" if line.endswith("\r\n")
               else "\n" if line.endswith("\n")
               else "")
            for line in lines
        )

    def _download_raw_file(
        self,
        owner: str,
        repo: str,
        branch: str,
        path: str,
        max_bytes: int,
    ) -> str | None:
        encoded_path = quote(path, safe="/")
        encoded_branch = quote(branch, safe="")

        url = (
            f"{self.RAW_BASE}/{owner}/{repo}/"
            f"{encoded_branch}/{encoded_path}"
        )

        try:
            # Never send the GitHub API token to raw file URLs.
            response = self.raw_client.get(url)

            if response.status_code != 200:
                return None

            content_type = response.headers.get(
                "content-type", ""
            ).lower()

            if any(
                marker in content_type
                for marker in (
                    "image/", "audio/", "video/",
                    "application/pdf", "application/zip",
                    "application/octet-stream",
                )
            ):
                return None

            raw = response.content

            if b"\x00" in raw:
                return None

            raw = raw[:max_bytes]

            try:
                content = raw.decode("utf-8")
            except UnicodeDecodeError:
                return None

            return self.redact_secrets(content)

        except httpx.HTTPError:
            return None

    def inspect_repository(
        self,
        full_name: str,
        default_branch: str,
    ) -> dict[str, Any]:
        owner, repo = self._validate_repository(full_name)

        if (
            not default_branch
            or "/" in default_branch
            or default_branch in {".", ".."}
        ):
            raise ValueError("Invalid default branch.")

        tree_url = (
            f"{self.API_BASE}/repos/{owner}/{repo}/git/trees/"
            f"{quote(default_branch, safe='')}?recursive=1"
        )

        tree_data = self._api_get(tree_url)

        tree_warning = None
        if tree_data.get("truncated"):
            tree_warning = (
                "GitHub returned a truncated repository tree. "
                "Some files may not have been inspected."
            )

        candidates = [
            item["path"]
            for item in tree_data.get("tree", [])
            if item.get("type") == "blob"
            and self._is_candidate_file(item.get("path", ""))
        ]

        candidates.sort(key=self._file_priority)
        selected_files = candidates[:self.max_files]

        source_files: list[dict[str, str]] = []
        skipped_files: list[str] = []
        total_bytes = 0

        for path in selected_files:
            remaining = self.max_total_bytes - total_bytes

            if remaining <= 0:
                break

            file_limit = min(self.max_file_bytes, remaining)

            content = self._download_raw_file(
                owner=owner,
                repo=repo,
                branch=default_branch,
                path=path,
                max_bytes=file_limit,
            )

            if content is None or not content:
                skipped_files.append(path)
                continue

            content_bytes = len(content.encode("utf-8"))
            total_bytes += content_bytes

            source_files.append({
                "path": path,
                "content": content,
                "source_type": "repository_file",
            })

        return {
            "repository": full_name,
            "default_branch": default_branch,
            "files_discovered": len(candidates),
            "files_selected": len(selected_files),
            "files_downloaded": len(source_files),
            "files_skipped": len(skipped_files),
            "total_bytes_downloaded": total_bytes,
            "tree_warning": tree_warning,
            "skipped_files": skipped_files,
            "source_files": source_files,
        }
