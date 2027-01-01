import pytest

from backend.services.repository import RepositoryProcessor


def test_valid_github_url():
    owner, repo = RepositoryProcessor.parse_github_url(
        "https://github.com/Anant-083/Ingres-App"
    )

    assert owner == "Anant-083"
    assert repo == "Ingres-App"


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/user/repo",
        "https://example.com/user/repo",
        "https://github.com/user",
        "https://github.com/user/repo/extra",
    ],
)
def test_invalid_github_urls(url):
    with pytest.raises(ValueError):
        RepositoryProcessor.parse_github_url(url)