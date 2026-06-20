from datetime import datetime, timezone
from typing import Any

import requests

from src.config.settings import GITHUB_API_BASE, GITHUB_OWNER, GITHUB_TOKEN


class GitHubAPIError(Exception):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(message)


class GitHubClient:
    MAX_PAGES = 20

    def __init__(self, token: str = "", owner: str = ""):
        self.token = token or GITHUB_TOKEN
        self.owner = owner or GITHUB_OWNER
        self.session = requests.Session()
        if self.token:
            self.session.headers["Authorization"] = f"token {self.token}"
        self.session.headers["Accept"] = "application/vnd.github.v3+json"

    def _require_token(self) -> None:
        if not self.token:
            raise GitHubAPIError(0, "GITHUB_TOKENが設定されていません")

    @staticmethod
    def _require_repo(owner: str, repo: str) -> None:
        if not owner or not repo:
            raise GitHubAPIError(0, "GitHubリポジトリのowner/repo情報が不足しています")

    def _handle_error_response(self, response: requests.Response) -> None:
        status = response.status_code
        if status < 400:
            return
        if status == 401:
            message = "GitHub認証エラー: トークンが無効または期限切れです"
        elif status == 403 and response.headers.get("X-RateLimit-Remaining") == "0":
            message = "GitHub APIレート制限に達しました"
            reset = response.headers.get("X-RateLimit-Reset")
            if reset:
                try:
                    when = datetime.fromtimestamp(int(reset), tz=timezone.utc)
                    message += f"。リセット予定: {when:%H:%M:%S UTC}"
                except (ValueError, OSError):
                    pass
        elif status == 403:
            message = "GitHubアクセス権限が不足しています"
        elif status == 404:
            message = "GitHubリソースが存在しないか、アクセスできません"
        elif status == 429:
            message = "GitHubへのリクエストが多すぎます"
            retry = response.headers.get("Retry-After")
            if retry and retry.isdigit():
                message += f"。{retry}秒後に再試行してください"
        else:
            message = f"GitHub APIエラー ({status})"
        raise GitHubAPIError(status, message)

    def _get(self, path: str, params: dict | None = None) -> Any:
        try:
            response = self.session.get(f"{GITHUB_API_BASE}{path}", params=params, timeout=15)
        except requests.exceptions.Timeout as exc:
            raise GitHubAPIError(0, "GitHub APIへの接続がタイムアウトしました") from exc
        except requests.exceptions.ConnectionError as exc:
            raise GitHubAPIError(0, "GitHub APIへの接続に失敗しました") from exc
        except requests.exceptions.RequestException as exc:
            raise GitHubAPIError(0, "GitHub APIリクエストに失敗しました") from exc
        self._handle_error_response(response)
        try:
            return response.json()
        except (ValueError, requests.exceptions.JSONDecodeError):
            raise GitHubAPIError(0, "GitHub APIから不正なJSON応答を受信しました")

    def _get_paginated(self, path: str, params: dict | None = None) -> list[dict]:
        query = dict(params or {})
        query["per_page"] = 100
        result: list[dict] = []
        for page in range(1, self.MAX_PAGES + 1):
            query["page"] = page
            data = self._get(path, params=query)
            if not isinstance(data, list):
                raise GitHubAPIError(0, "GitHub APIから不正な一覧応答を受信しました")
            result.extend(data)
            if len(data) < 100:
                break
        return result

    def get_repos(self, owner: str = "") -> list[dict]:
        self._require_token()
        repos = self._get_paginated("/user/repos", {"visibility": "all", "affiliation": "owner,collaborator,organization_member", "sort": "updated"})
        target = owner or self.owner
        return [r for r in repos if r.get("owner", {}).get("login", "").lower() == target.lower()] if target else repos

    def get_branches(self, owner: str, repo: str) -> list[dict]:
        return self._get_paginated(f"/repos/{owner}/{repo}/branches")

    def get_pull_requests(self, owner: str, repo: str, state: str = "all") -> list[dict]:
        return self._get_paginated(f"/repos/{owner}/{repo}/pulls", {"state": state})

    def get_open_issues(self, owner: str, repo: str) -> list[dict]:
        return [item for item in self._get_paginated(f"/repos/{owner}/{repo}/issues", {"state": "open"}) if "pull_request" not in item]

    def get_all_issues(self, owner: str, repo: str) -> list[dict]:
        self._require_token()
        self._require_repo(owner, repo)
        return [item for item in self._get_paginated(f"/repos/{owner}/{repo}/issues", {"state": "all"}) if "pull_request" not in item]

    def get_milestones(self, owner: str, repo: str) -> list[dict]:
        self._require_token()
        self._require_repo(owner, repo)
        return self._get_paginated(f"/repos/{owner}/{repo}/milestones", {"state": "all"})

    def get_workflow_runs(self, owner: str, repo: str) -> list[dict]:
        result: list[dict] = []
        for page in range(1, self.MAX_PAGES + 1):
            data = self._get(f"/repos/{owner}/{repo}/actions/runs", {"per_page": 100, "page": page})
            runs = data.get("workflow_runs", [])
            result.extend(runs)
            if len(runs) < 100:
                break
        return result

    def file_exists(self, owner: str, repo: str, path: str) -> bool:
        try:
            response = self.session.head(f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{path}", timeout=10)
        except requests.exceptions.Timeout as exc:
            raise GitHubAPIError(0, "GitHub APIへの接続がタイムアウトしました") from exc
        except requests.exceptions.ConnectionError as exc:
            raise GitHubAPIError(0, "GitHub APIへの接続に失敗しました") from exc
        if response.status_code == 404:
            return False
        self._handle_error_response(response)
        return True

    def check_file_exists(self, owner: str, repo: str, path: str) -> bool:
        return self.file_exists(owner, repo, path)

    def get_branch_protection(self, owner: str, repo: str, branch: str) -> bool:
        try:
            self._get(f"/repos/{owner}/{repo}/branches/{branch}/protection")
            return True
        except GitHubAPIError:
            return False
