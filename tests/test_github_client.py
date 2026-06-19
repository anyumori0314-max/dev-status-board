import pytest
import requests
from unittest.mock import patch, MagicMock
from src.services.github_client import GitHubClient, GitHubAPIError


@pytest.fixture
def client():
    with patch("src.services.github_client.GITHUB_TOKEN", ""):
        with patch("src.services.github_client.GITHUB_OWNER", ""):
            yield GitHubClient(token="test-token", owner="testowner")


@pytest.fixture
def client_no_token():
    with patch("src.services.github_client.GITHUB_TOKEN", ""):
        with patch("src.services.github_client.GITHUB_OWNER", ""):
            yield GitHubClient(token="", owner="testowner")


def test_get_repos_no_token_raises(client_no_token):
    with pytest.raises(GitHubAPIError) as exc_info:
        client_no_token.get_repos()
    assert "GITHUB_TOKEN" in exc_info.value.message
    assert exc_info.value.status_code == 0


@patch("src.services.github_client.GitHubClient._get")
def test_get_repos_uses_user_repos_endpoint(mock_get, client):
    mock_get.return_value = [
        {"name": "repo1", "owner": {"login": "testowner"}, "private": False},
        {"name": "repo2", "owner": {"login": "testowner"}, "private": True},
    ]
    repos = client.get_repos()
    mock_get.assert_called_once_with(
        "/user/repos",
        params={
            "visibility": "all",
            "affiliation": "owner,collaborator,organization_member",
            "per_page": 100,
            "page": 1,
            "sort": "updated",
        },
    )
    assert len(repos) == 2


@patch("src.services.github_client.GitHubClient._get")
def test_get_repos_filters_by_owner(mock_get, client):
    mock_get.return_value = [
        {"name": "repo1", "owner": {"login": "testowner"}, "private": False},
        {"name": "other-repo", "owner": {"login": "otheruser"}, "private": False},
    ]
    repos = client.get_repos("testowner")
    assert len(repos) == 1
    assert repos[0]["name"] == "repo1"


@patch("src.services.github_client.GitHubClient._get")
def test_get_repos_owner_filter_case_insensitive(mock_get, client):
    mock_get.return_value = [
        {"name": "repo1", "owner": {"login": "TestOwner"}, "private": True},
    ]
    repos = client.get_repos("testowner")
    assert len(repos) == 1


@patch("src.services.github_client.GitHubClient._get")
def test_get_repos_includes_private(mock_get, client):
    mock_get.return_value = [
        {"name": "public-repo", "owner": {"login": "testowner"}, "private": False},
        {"name": "private-repo", "owner": {"login": "testowner"}, "private": True},
    ]
    repos = client.get_repos()
    private_repos = [r for r in repos if r["private"]]
    assert len(private_repos) == 1
    assert private_repos[0]["name"] == "private-repo"


@patch("src.services.github_client.GitHubClient._get")
def test_get_repos_pagination(mock_get, client):
    page1 = [{"name": f"repo{i}", "owner": {"login": "testowner"}, "private": False} for i in range(100)]
    page2 = [{"name": "repo100", "owner": {"login": "testowner"}, "private": True}]
    mock_get.side_effect = [page1, page2]

    repos = client.get_repos()
    assert len(repos) == 101
    assert mock_get.call_count == 2


@patch("src.services.github_client.GitHubClient._get")
def test_get_repos_empty_response(mock_get, client):
    mock_get.return_value = []
    repos = client.get_repos()
    assert repos == []


def test_get_401_raises_api_error(client):
    mock_resp = MagicMock()
    mock_resp.status_code = 401
    client.session.get = MagicMock(return_value=mock_resp)

    with pytest.raises(GitHubAPIError) as exc_info:
        client._get("/user/repos")
    assert exc_info.value.status_code == 401
    assert "認証エラー" in exc_info.value.message


def test_get_403_raises_api_error(client):
    mock_resp = MagicMock()
    mock_resp.status_code = 403
    client.session.get = MagicMock(return_value=mock_resp)

    with pytest.raises(GitHubAPIError) as exc_info:
        client._get("/user/repos")
    assert exc_info.value.status_code == 403
    assert "権限" in exc_info.value.message


def test_token_not_in_error_message(client_no_token):
    with pytest.raises(GitHubAPIError) as exc_info:
        client_no_token.get_repos()
    assert "test-token" not in exc_info.value.message


@patch("src.services.github_client.GITHUB_OWNER", "")
@patch("src.services.github_client.GITHUB_TOKEN", "")
@patch("src.services.github_client.GitHubClient._get")
def test_get_repos_no_owner_filter_when_empty(mock_get):
    c = GitHubClient(token="test-token", owner="")
    mock_get.return_value = [
        {"name": "repo1", "owner": {"login": "user1"}, "private": False},
        {"name": "repo2", "owner": {"login": "user2"}, "private": True},
    ]
    repos = c.get_repos("")
    assert len(repos) == 2


@pytest.mark.parametrize("status,headers,needle", [
    (401, {}, "認証"), (403, {}, "権限"),
    (403, {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "0"}, "レート制限"),
    (404, {}, "存在"), (429, {"Retry-After": "60"}, "60秒"),
])
def test_specific_http_errors_are_sanitized(client, status, headers, needle):
    response = MagicMock(status_code=status, headers=headers)
    client.session.get = MagicMock(return_value=response)
    with pytest.raises(GitHubAPIError) as exc:
        client._get("/secret?token=test-token")
    assert needle in str(exc.value)
    assert "test-token" not in str(exc.value)


@pytest.mark.parametrize("error,needle", [
    (requests.exceptions.Timeout(), "タイムアウト"),
    (requests.exceptions.ConnectionError(), "接続に失敗"),
])
def test_network_errors(client, error, needle):
    client.session.get = MagicMock(side_effect=error)
    with pytest.raises(GitHubAPIError) as exc:
        client._get("/user/repos")
    assert needle in str(exc.value)


@patch("src.services.github_client.GitHubClient._get")
def test_branches_and_issues_paginate_and_filter_prs(mock_get, client):
    mock_get.side_effect = [[{"name": str(i)} for i in range(100)], [{"name": "last"}]]
    assert len(client.get_branches("o", "r")) == 101
    mock_get.reset_mock()
    mock_get.side_effect = [[{"id": i} for i in range(99)] + [{"id": 100, "pull_request": {}}], [{"id": 101}]]
    issues = client.get_open_issues("o", "r")
    assert len(issues) == 100 and all("pull_request" not in i for i in issues)
