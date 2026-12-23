from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from sky_leap import auth
from sky_leap.api.dependencies import get_admin_service
from sky_leap.core.config import Settings, get_settings
from sky_leap.domain.models.portfolio import Projects, Section
from sky_leap.main import app

ACCESS = "/admin/portfolio/access"
PROJECTS = "/admin/portfolio/projects"
POOL = "ap-south-1_example"
CLIENT = "example-client"
ISSUER = f"https://cognito-idp.ap-south-1.amazonaws.com/{POOL}"


@pytest.fixture(scope="module")
def signing_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def client(monkeypatch, signing_key):
    settings = Settings(
        pinecone_api_key="test",
        user_pool_id=POOL,
        client_id=CLIENT,
        aws_region="ap-south-1",
        jwks_url="",
        cognito_admin_group="admins",
    )
    monkeypatch.setitem(app.dependency_overrides, get_settings, lambda: settings)

    def database_guard():
        pytest.fail(
            "Authorization failure must not construct an admin database service"
        )

    monkeypatch.setitem(app.dependency_overrides, get_admin_service, database_guard)

    def jwks(url):
        assert url == f"{ISSUER}/.well-known/jwks.json"
        return SimpleNamespace(
            get_signing_key_from_jwt=lambda _: SimpleNamespace(
                key=signing_key.public_key()
            )
        )

    monkeypatch.setattr(auth, "get_jwks_client", jwks)
    with TestClient(app) as test_client:
        yield test_client


def access_token(signing_key, **overrides):
    claims = {
        "sub": "user-subject",
        "iss": ISSUER,
        "token_use": "access",
        "client_id": CLIENT,
        "exp": datetime.now(UTC) + timedelta(minutes=5),
        "cognito:groups": ["admins"],
        **overrides,
    }
    return {
        "Authorization": "Bearer " + jwt.encode(claims, signing_key, algorithm="RS256")
    }


@pytest.mark.parametrize(
    ("method", "path"), [("GET", ACCESS), ("GET", PROJECTS), ("PUT", PROJECTS)]
)
def test_anonymous_cannot_access_admin(client, method, path):
    response = client.request(method, path, json={"projects": []})
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize("groups", [[], ["members"], ["Admins"], "admins", None])
def test_non_admin_cannot_access_admin(client, signing_key, groups):
    headers = access_token(signing_key, **{"cognito:groups": groups})
    assert client.get(ACCESS, headers=headers).status_code == 403
    assert client.get(PROJECTS, headers=headers).status_code == 403
    assert (
        client.put(PROJECTS, headers=headers, json={"projects": []}).status_code == 403
    )


@pytest.mark.parametrize(
    "claims",
    [
        {"client_id": "other-app"},
        {"iss": "https://example.org/other-pool"},
        {"token_use": "id"},
        {"exp": 0},
    ],
)
def test_invalid_access_claims_are_denied(client, signing_key, claims):
    assert (
        client.get(ACCESS, headers=access_token(signing_key, **claims)).status_code
        == 401
    )


def test_token_signed_by_another_key_is_denied(client):
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    assert client.get(ACCESS, headers=access_token(other)).status_code == 401


def test_admin_access_check_does_not_use_dynamodb(client, signing_key):
    response = client.get(ACCESS, headers=access_token(signing_key))
    assert response.status_code == 200
    assert response.json() == {"allowed": True}
    assert response.headers["Cache-Control"] == "no-store"


def test_admin_with_bearer_can_read_and_save(client, signing_key, monkeypatch):
    def save(section, payload, version):
        assert (section, payload, version) == (Section.PROJECTS, {"projects": []}, 1)
        return Projects(()), 2

    service = SimpleNamespace(
        get_section=lambda section: (Projects(()), 1),
        save_section=save,
    )
    monkeypatch.setitem(app.dependency_overrides, get_admin_service, lambda: service)
    headers = access_token(signing_key)
    response = client.get(PROJECTS, headers=headers)
    assert response.status_code == 200
    assert response.headers["ETag"] == '"1"'
    assert (
        client.put(
            PROJECTS, headers={**headers, "If-Match": '"1"'}, json={"projects": []}
        ).status_code
        == 200
    )


def test_unavailable_jwks_fails_closed(client, signing_key, monkeypatch):
    def unavailable(_):
        raise jwt.PyJWKClientConnectionError("test outage")

    monkeypatch.setattr(auth, "get_jwks_client", unavailable)
    assert client.get(ACCESS, headers=access_token(signing_key)).status_code == 503
