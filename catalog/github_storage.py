from __future__ import annotations

import base64
from functools import lru_cache

from django.conf import settings
from github import Github
from github.GithubException import GithubException


class GitHubStorageError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def _github_client() -> Github:
    token = settings.CATALOG_GITHUB_TOKEN
    if not token:
        raise GitHubStorageError("CATALOG_GITHUB_TOKEN is not set.")
    return Github(token)


@lru_cache(maxsize=1)
def _repository():
    repo_name = settings.CATALOG_GITHUB_REPO_NAME
    if not repo_name:
        raise GitHubStorageError("CATALOG_GITHUB_REPO_NAME is not set.")
    client = _github_client()
    owner = settings.CATALOG_GITHUB_REPO_OWNER.strip()
    if owner:
        return client.get_repo(f"{owner}/{repo_name}")
    return client.get_user().get_repo(repo_name)


def upload_file(file_path: str, content: bytes, commit_message: str) -> None:
    """Create or update a binary file in the configured GitHub repo."""
    branch = settings.CATALOG_GITHUB_BRANCH_NAME
    repo = _repository()
    encoded = base64.b64encode(content).decode("ascii")
    try:
        existing = repo.get_contents(file_path, ref=branch)
        repo.update_file(
            path=file_path,
            message=commit_message,
            content=encoded,
            sha=existing.sha,
            branch=branch,
        )
    except GithubException as exc:
        if getattr(exc, "status", None) != 404:
            raise GitHubStorageError(f"GitHub upload failed for {file_path}: {exc}") from exc
        repo.create_file(
            path=file_path,
            message=commit_message,
            content=encoded,
            branch=branch,
        )


def delete_file(file_path: str, commit_message: str) -> None:
    branch = settings.CATALOG_GITHUB_BRANCH_NAME
    repo = _repository()
    try:
        contents = repo.get_contents(file_path, ref=branch)
        repo.delete_file(
            path=file_path,
            message=commit_message,
            sha=contents.sha,
            branch=branch,
        )
    except GithubException as exc:
        if getattr(exc, "status", None) == 404:
            return
        raise GitHubStorageError(f"GitHub delete failed for {file_path}: {exc}") from exc