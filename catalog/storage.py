"""
GitHub file storage (upload / delete). Pass raw bytes to PyGithub — it Base64-encodes.
"""

from __future__ import annotations

from functools import lru_cache
from urllib.parse import unquote

from django.conf import settings
from github import Github
from github.GithubException import GithubException

github_token = settings.CATALOG_GITHUB_TOKEN
branch_name = settings.CATALOG_GITHUB_BRANCH_NAME
github_repo_name = settings.CATALOG_GITHUB_REPO_NAME


@lru_cache(maxsize=1)
def _repo():
    github = Github(github_token)
    owner = (settings.CATALOG_GITHUB_REPO_OWNER or "").strip()
    if owner:
        return github.get_repo(f"{owner}/{github_repo_name}")
    return github.get_user().get_repo(github_repo_name)


def upload_file(file_path: str, content: bytes, commit_message: str) -> bool:
    """Create or update a file at ``file_path``. Returns True on success."""
    if not (file_path and str(file_path).strip()):
        return False
    if not isinstance(content, (bytes, bytearray)):
        return False

    raw = bytes(content)
    repo = _repo()

    try:
        existing = repo.get_contents(file_path, ref=branch_name)
    except GithubException as exc:
        if exc.status != 404:
            print(f"Failed to upload {file_path} to GitHub: {exc}")
            return False
        try:
            repo.create_file(
                path=file_path,
                message=commit_message,
                content=raw,
                branch=branch_name,
            )
            return True
        except GithubException as create_exc:
            print(f"Failed to upload {file_path} to GitHub: {create_exc}")
            return False
    else:
        try:
            repo.update_file(
                path=file_path,
                message=commit_message,
                content=raw,
                sha=existing.sha,
                branch=branch_name,
            )
            return True
        except GithubException as update_exc:
            print(f"Failed to update {file_path} on GitHub: {update_exc}")
            return False


def delete_file(file_path: str, commit_message: str) -> bool:
    """Delete a file at ``file_path``. Missing paths are treated as success."""
    if not (file_path and str(file_path).strip()):
        return True

    repo = _repo()
    try:
        contents = repo.get_contents(file_path, ref=branch_name)
        repo.delete_file(
            path=file_path,
            message=commit_message,
            sha=contents.sha,
            branch=branch_name,
        )
        return True
    except GithubException as exc:
        if exc.status == 404:
            return True
        print(f"Failed to delete {file_path} from GitHub: {exc}")
        return False
    except Exception as exc:
        print(f"Failed to delete {file_path} from GitHub: {exc}")
        return False


def delete_stored_path(stored_path: str | None, commit_message: str) -> bool:
    """Delete using a DB value (may be URL-encoded)."""
    if not stored_path:
        return True
    return delete_file(unquote(stored_path), commit_message)