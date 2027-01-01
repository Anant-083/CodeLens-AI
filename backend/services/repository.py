import io
import ipaddress
import re
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import urlparse

import httpx


class RepositoryProcessor:
    """Safely retrieve public GitHub repository source code."""

    MAX_DOWNLOAD_BYTES = 20 * 1024 * 1024
    MAX_EXTRACTED_BYTES = 50 * 1024 * 1024
    MAX_FILES = 2000

    @staticmethod
    def parse_github_url(url: str) -> tuple[str, str]:
        parsed = urlparse(url.strip())

        if parsed.scheme != "https":
            raise ValueError("Only HTTPS GitHub URLs are supported.")

        if parsed.hostname != "github.com":
            raise ValueError("Only github.com repositories are supported.")

        if parsed.port is not None:
            raise ValueError("Custom ports are not allowed.")

        parts = parsed.path.strip("/").split("/")

        if len(parts) != 2:
            raise ValueError(
                "Expected URL: https://github.com/owner/repository"
            )

        owner, repo = parts

        if repo.endswith(".git"):
            repo = repo[:-4]

        valid_name = r"^[A-Za-z0-9_.-]+$"

        if not re.fullmatch(valid_name, owner):
            raise ValueError("Invalid repository owner.")

        if not re.fullmatch(valid_name, repo):
            raise ValueError("Invalid repository name.")

        return owner, repo

    def download(self, url: str) -> tuple[Path, tempfile.TemporaryDirectory]:
        owner, repo = self.parse_github_url(url)

        api_url = f"https://api.github.com/repos/{owner}/{repo}"

        with httpx.Client(
            timeout=20,
            follow_redirects=False,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "CodeLens-AI",
            },
        ) as client:

            metadata = client.get(api_url)
            metadata.raise_for_status()

            repository_info = metadata.json()

            if repository_info.get("private"):
                raise ValueError("Private repositories are not supported.")

            default_branch = repository_info["default_branch"]

            archive_url = (
                f"https://api.github.com/repos/"
                f"{owner}/{repo}/zipball/{default_branch}"
            )

            response = client.get(archive_url)

            if response.status_code in (301, 302, 307, 308):
                redirect_url = response.headers.get("location", "")

                if not redirect_url.startswith(
                    "https://codeload.github.com/"
                ):
                    raise ValueError("Unexpected download redirect.")

                response = client.get(redirect_url)

            response.raise_for_status()

            if len(response.content) > self.MAX_DOWNLOAD_BYTES:
                raise ValueError("Repository archive is too large.")

        temp_dir = tempfile.TemporaryDirectory()
        destination = Path(temp_dir.name)

        try:
            with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
                files = [
                    item
                    for item in archive.infolist()
                    if not item.is_dir()
                ]

                if len(files) > self.MAX_FILES:
                    raise ValueError("Repository contains too many files.")

                total_size = sum(item.file_size for item in files)

                if total_size > self.MAX_EXTRACTED_BYTES:
                    raise ValueError("Extracted repository is too large.")

                for item in files:
                    relative_parts = Path(item.filename).parts

                    if len(relative_parts) < 2:
                        continue

                    relative_path = Path(*relative_parts[1:])

                    if ".." in relative_path.parts:
                        raise ValueError("Unsafe archive path.")

                    target = (destination / relative_path).resolve()

                    if not target.is_relative_to(destination.resolve()):
                        raise ValueError("Unsafe extraction destination.")

                    if item.filename.endswith(".py"):
                        target.parent.mkdir(
                            parents=True,
                            exist_ok=True,
                        )

                        with archive.open(item) as source:
                            target.write_bytes(source.read())

            return destination, temp_dir

        except Exception:
            temp_dir.cleanup()
            raise