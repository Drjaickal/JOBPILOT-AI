from __future__ import annotations

import os
import re
from typing import Any
from urllib.parse import quote

import httpx


class GitHubInspectionError(Exception):
    """Raised when GitHub source inspection fails."""


class GitHubSourceInspector:
    """Inspect a bounded set of text files from a public GitHub repository."""

    API_BASE = "https://api.github.com"
    RAW_BASE = "https://raw.githubusercontent.com"

    MAX_FILES = 20
    MAX_FILE_BYTES = 40_000
    MAX_TOTAL_BYTES = 250_000

    SKIP_DIRS = {
        ".git", ".github", ".venv", "venv", "env", "node_modules",
        "__pycache__", ".next", "dist", "build", "coverage",
        ".pytest_cache", ".mypy_cache", ".idea", ".vscode", "vendor",
        "target", "out", "release", "debug", "site-packages",
    }

    SKIP_EXTENSIONS = {
        ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf",
        ".zip", ".gz", ".exe", ".dll", ".so", ".pyc", ".class",
        ".jar", ".woff", ".woff2", ".ttf", ".mp4", ".mp3", ".lock",
        ".db", ".sqlite", ".sqlite3", ".bin", ".wasm",
    }

    ALLOWED_EXTENSIONS = {
        ".py", ".pyi", ".js", ".jsx", ".ts", ".tsx", ".java", ".go",
        ".rs", ".cpp", ".c", ".h", ".cs", ".php", ".rb", ".swift",
        ".kt", ".html", ".css", ".scss", ".sql", ".sh", ".ps1",
        ".yml", ".yaml", ".toml", ".ini", ".json", ".xml", ".md",
    }

    IMPORTANT_FILENAMES = {
        "package.json", "requirements.txt", "pyproject.toml", "setup.py",
        "setup.cfg", "dockerfile", "docker-compose.yml",
        "docker-compose.yaml", "compose.yml", "compose.yaml", "cargo.toml",
        "go.mod", "pom.xml", "build.gradle", "makefile", "schema.prisma",
        "prisma.schema",
    }

    SKIP_FILENAMES = {
        ".env", ".env.local", ".env.production", ".env.development",
        "id_rsa", "id_ed25519", "credentials", "secrets.json",
        "service-account.json",
    }

    ASSIGNMENT_LINE_PATTERN = re.compile(
        r"""^(?P<indent>\s*)(?P<export>export\s+)?"""
        r"""(?P<key>["']?[A-Za-z0-9_.-]+["']?)"""
        r"""(?P<separator>\s*[:=]\s*)(?P<value>.*)$""",
        re.IGNORECASE,
    )

    INLINE_SECRET_PAIR_PATTERN = re.compile(
        r"""(?P<prefix>["']?(?:[A-Za-z0-9_.-]+)["']?\s*:\s*)"""
        r"""(?P<quote>["'])(?P<value>.*?)(?P=quote)""",
        re.IGNORECASE,
    )

    URL_CREDENTIAL_PATTERN = re.compile(
        r"""(?i)\b((?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://)"""
        r"""([^:/@\s]+):([^@/\s]+)@"""
    )

    PEM_PATTERN = re.compile(
        r"-----BEGIN [^-]*PRIVATE KEY-----.*?-----END [^-]*PRIVATE KEY-----",
        re.DOTALL,
    )
    BEARER_PATTERN = re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._~+/=-]+")
    TOKEN_ASSIGNMENT_PATTERN = re.compile(
        r"""(?i)\b(api[_-]?key|access[_-]?token|refresh[_-]?token|"""
        r"""auth[_-]?token|client[_-]?secret|secret[_-]?key|"""
        r"""password|passwd|private[_-]?key|authorization)"""
        r"""(\s*[:=]\s*)(["']?)[^"'\s,;}]+(["']?)"""
    )

    SECRET_KEY_WORDS = (
        "apikey", "token", "clientsecret", "secretkey", "privatekey",
        "password", "passwd", "credential", "authorization",
    )

    def __init__(
        self,
        timeout: float = 20.0,
        max_files: int = MAX_FILES,
        max_file_bytes: int = MAX_FILE_BYTES,
        max_total_bytes: int = MAX_TOTAL_BYTES,
        api_client: httpx.Client | None = None,
        raw_client: httpx.Client | None = None,
    ):
        if max_files < 1 or max_file_bytes < 1 or max_total_bytes < 1:
            raise ValueError("All inspection limits must be positive.")

        self.max_files = min(max_files, 50)
        self.max_file_bytes = max_file_bytes
        self.max_total_bytes = max_total_bytes

        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "JOBPILOT-AI",
        }
        token = os.getenv("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"

        self.client = api_client or httpx.Client(
            headers=headers, timeout=timeout, follow_redirects=True
        )
        self.raw_client = raw_client or httpx.Client(
            headers={"User-Agent": "JOBPILOT-AI"},
            timeout=timeout,
            follow_redirects=True,
        )
        self._owns_api_client = api_client is None
        self._owns_raw_client = raw_client is None

    def close(self) -> None:
        if self._owns_api_client:
            self.client.close()
        if self._owns_raw_client:
            self.raw_client.close()

    @staticmethod
    def _validate_repository(full_name: str) -> tuple[str, str]:
        if not isinstance(full_name, str):
            raise ValueError("Repository must be a string.")
        parts = full_name.strip().split("/")
        if len(parts) != 2:
            raise ValueError("Repository must use owner/repository format.")
        owner, repo = parts
        pattern = re.compile(r"^[A-Za-z0-9_.-]+$")
        if not pattern.fullmatch(owner) or not pattern.fullmatch(repo):
            raise ValueError("Invalid GitHub repository name.")
        if owner in {".", ".."} or repo in {".", ".."}:
            raise ValueError("Invalid GitHub repository name.")
        return owner, repo

    @staticmethod
    def _validate_branch(branch: str) -> str:
        """Validate a Git ref name while allowing branch names containing '/'."""
        if not isinstance(branch, str) or not branch:
            raise ValueError("Invalid default branch.")
        if (
            branch.startswith("/")
            or branch.endswith("/")
            or "//" in branch
            or branch.startswith(".")
            or branch.endswith(".")
            or ".." in branch
            or "@{" in branch
            or branch == "@"
            or any(ord(char) < 32 or ord(char) == 127 for char in branch)
            or any(char in branch for char in " ~^:?*[\\")
        ):
            raise ValueError("Invalid default branch.")
        components = branch.split("/")
        if any(
            not component
            or component.startswith(".")
            or component.endswith(".lock")
            for component in components
        ):
            raise ValueError("Invalid default branch.")
        return branch

    def _api_get(self, url: str) -> dict[str, Any]:
        try:
            response = self.client.get(url)
        except httpx.HTTPError as exc:
            raise GitHubInspectionError(
                f"GitHub API request failed: {exc}"
            ) from exc

        if response.status_code == 403:
            remaining = response.headers.get("X-RateLimit-Remaining", "unknown")
            reset = response.headers.get("X-RateLimit-Reset", "unknown")
            raise GitHubInspectionError(
                "GitHub API rate limit or permission issue. "
                f"Remaining requests: {remaining}; reset timestamp: {reset}."
            )
        if response.status_code == 404:
            raise GitHubInspectionError(
                "Repository or Git tree was not found."
            )
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise GitHubInspectionError(
                f"GitHub API returned HTTP {response.status_code}."
            ) from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise GitHubInspectionError(
                "GitHub API returned invalid JSON."
            ) from exc
        if not isinstance(data, dict):
            raise GitHubInspectionError(
                "GitHub API returned an unexpected response structure."
            )
        return data

    def _should_skip(self, path: str) -> bool:
        parts = path.split("/")
        filename = parts[-1].lower()
        if any(part.lower() in self.SKIP_DIRS for part in parts):
            return True
        if filename in self.SKIP_FILENAMES or filename.startswith(".env."):
            return True
        if filename.endswith((".pem", ".key", ".p12", ".pfx", ".keystore")):
            return True
        return os.path.splitext(filename)[1].lower() in self.SKIP_EXTENSIONS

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
        if filename in {
            "package.json", "requirements.txt", "pyproject.toml", "setup.py",
            "setup.cfg", "cargo.toml", "go.mod", "pom.xml", "build.gradle",
            "dockerfile", "docker-compose.yml", "docker-compose.yaml",
            "compose.yml", "compose.yaml", "schema.prisma", "prisma.schema",
        }:
            priority = 0
        elif filename in {
            "main.py", "app.py", "server.py", "main.ts", "main.tsx",
            "app.ts", "app.tsx", "index.ts", "index.js", "manage.py",
            "wsgi.py", "asgi.py",
        }:
            priority = 1
        elif (
            "/tests/" in normalized or "/test/" in normalized
            or filename.startswith("test_") or filename.endswith("_test.py")
            or filename.endswith((".test.ts", ".test.tsx", ".test.js",
                                  ".spec.ts", ".spec.tsx", ".spec.js"))
        ):
            priority = 4
        elif any(marker in normalized for marker in (
            "/ai_engine/", "/services/", "/models/", "/database/", "/db/",
            "/core/", "/backend/", "/api/", "/routes/", "/controllers/",
        )):
            priority = 2
        elif "/src/" in normalized or "/app/" in normalized:
            priority = 3
        else:
            priority = 5
        return priority, len(path), path

    @classmethod
    def _is_secret_key(cls, key: str) -> bool:
        normalized = re.sub(r"[^a-z0-9]", "", key.strip("\"'").lower())
        return any(word in normalized for word in cls.SECRET_KEY_WORDS)

    @classmethod
    def _redact_assignment_line(cls, line: str) -> str:
        match = cls.ASSIGNMENT_LINE_PATTERN.match(line)
        if not match or not cls._is_secret_key(match.group("key")):
            return line

        value = match.group("value")
        trailing = ""
        if value.rstrip().endswith(","):
            trailing = ","
            value = value.rstrip()[:-1]

        comment = ""
        comment_match = re.search(r"\s+#.*$", value)
        if comment_match:
            comment = comment_match.group(0)
        return (
            match.group("indent")
            + (match.group("export") or "")
            + match.group("key")
            + match.group("separator")
            + '"[REDACTED]"'
            + trailing
            + comment
        )

    @classmethod
    def redact_secrets(cls, content: str) -> str:
        """Best-effort redaction; this is not a guarantee of secret removal."""
        content = cls.PEM_PATTERN.sub("[REDACTED PRIVATE KEY]", content)
        content = cls.BEARER_PATTERN.sub(r"\1[REDACTED]", content)
        content = cls.URL_CREDENTIAL_PATTERN.sub(
            r"\1[REDACTED]:[REDACTED]@", content
        )
        content = cls.TOKEN_ASSIGNMENT_PATTERN.sub(
            r"\1\2[REDACTED]", content
        )

        # Redact quoted JSON/YAML-style key-value pairs on a line.
        def redact_pair(match: re.Match[str]) -> str:
            prefix = match.group("prefix")
            key = prefix.split(":", 1)[0].strip().strip("\"'")
            if not cls._is_secret_key(key):
                return match.group(0)
            quote_char = match.group("quote")
            return f'{prefix}{quote_char}[REDACTED]{quote_char}'

        lines = content.splitlines(keepends=True)
        output = []
        for original in lines:
            newline = ""
            line = original
            if line.endswith("\r\n"):
                line, newline = line[:-2], "\r\n"
            elif line.endswith("\n"):
                line, newline = line[:-1], "\n"
            line = cls._redact_assignment_line(line)
            line = cls.INLINE_SECRET_PAIR_PATTERN.sub(redact_pair, line)
            output.append(line + newline)
        return "".join(output)

    def _download_raw_file(
        self,
        owner: str,
        repo: str,
        branch: str,
        path: str,
        max_bytes: int,
    ) -> dict[str, Any] | None:
        encoded_path = quote(path, safe="/")
        encoded_branch = quote(branch, safe="/")
        url = f"{self.RAW_BASE}/{owner}/{repo}/{encoded_branch}/{encoded_path}"

        try:
            with self.raw_client.stream("GET", url) as response:
                if response.status_code != 200:
                    return None
                content_type = response.headers.get("content-type", "").lower()
                if any(marker in content_type for marker in (
                    "image/", "audio/", "video/", "application/pdf",
                    "application/zip", "application/octet-stream",
                )):
                    return None

                chunks = bytearray()
                for chunk in response.iter_bytes():
                    remaining = max_bytes + 1 - len(chunks)
                    if remaining <= 0:
                        break
                    chunks.extend(chunk[:remaining])
                    if len(chunks) > max_bytes:
                        break

                truncated = len(chunks) > max_bytes
                stored = bytes(chunks[:max_bytes])
                if b"\x00" in stored:
                    return None
                try:
                    decoded = stored.decode("utf-8")
                except UnicodeDecodeError:
                    return None

                content_length = response.headers.get("content-length")
                try:
                    original_size = int(content_length) if content_length else None
                except ValueError:
                    original_size = None

                # If Content-Length is absent, reading max_bytes + 1 still
                # proves truncation when the extra byte is observed.
                if original_size is not None and original_size > max_bytes:
                    truncated = True

                return {
                    "content": self.redact_secrets(decoded),
                    "truncated": truncated,
                    "original_size_bytes": original_size,
                    "downloaded_size_bytes": len(stored),
                }
        except httpx.HTTPError:
            return None

    def inspect_repository(
        self,
        full_name: str,
        default_branch: str,
    ) -> dict[str, Any]:
        owner, repo = self._validate_repository(full_name)
        branch = self._validate_branch(default_branch)

        tree_url = (
            f"{self.API_BASE}/repos/{owner}/{repo}/git/trees/"
            f"{quote(branch, safe='')}?recursive=1"
        )
        tree_data = self._api_get(tree_url)
        tree = tree_data.get("tree")
        if not isinstance(tree, list):
            raise GitHubInspectionError(
                "GitHub returned an invalid repository tree."
            )

        tree_warning = None
        if tree_data.get("truncated"):
            tree_warning = (
                "GitHub returned a truncated repository tree. "
                "Some files may not have been inspected."
            )

        candidates = [
            item["path"]
            for item in tree
            if isinstance(item, dict)
            and item.get("type") == "blob"
            and isinstance(item.get("path"), str)
            and self._is_candidate_file(item["path"])
        ]
        candidates.sort(key=self._file_priority)
        selected_files = candidates[:self.max_files]

        source_files: list[dict[str, Any]] = []
        skipped_files: list[str] = []
        total_bytes = 0

        for path in selected_files:
            remaining = self.max_total_bytes - total_bytes
            if remaining <= 0:
                skipped_files.extend(selected_files[len(source_files) + len(skipped_files):])
                break

            file_limit = min(self.max_file_bytes, remaining)
            downloaded = self._download_raw_file(
                owner, repo, branch, path, file_limit
            )
            if downloaded is None or not downloaded["content"]:
                skipped_files.append(path)
                continue

            content = downloaded["content"]
            downloaded_size = downloaded["downloaded_size_bytes"]
            total_bytes += downloaded_size
            source_files.append({
                "path": path,
                "content": content,
                "source_type": "repository_file",
                "truncated": downloaded["truncated"],
                "original_size_bytes": downloaded["original_size_bytes"],
                "downloaded_size_bytes": downloaded_size,
            })

        return {
            "repository": full_name,
            "default_branch": branch,
            "files_discovered": len(candidates),
            "files_selected": len(selected_files),
            "files_downloaded": len(source_files),
            "files_skipped": len(skipped_files),
            "total_bytes_downloaded": total_bytes,
            "tree_warning": tree_warning,
            "skipped_files": skipped_files,
            "source_files": source_files,
        }
