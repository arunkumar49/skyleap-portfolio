from uuid import UUID

import boto3
import pytest
from boto3.dynamodb.types import TypeSerializer
from botocore.stub import Stubber
from fastapi.testclient import TestClient

from sky_leap.core.config import Settings, get_settings
from sky_leap.domain.models.portfolio import About, Section
from sky_leap.infrastructure.db.dynamo_db import DynamoDb

OWNER = UUID("7522a165-ba77-4208-acb0-ba62879c3f47")
TABLE = "test-portfolio"
PATH = "/admin/portfolio/projects"
GET = {
    "TableName": TABLE,
    "Key": {"id": str(OWNER), "section": "projects"},
    "ConsistentRead": True,
}
PROJECT = {
    "id": "example",
    "title": "Example",
    "category": "Web",
    "summary": "Example application",
    "tags": ["Python"],
    "visual": "grid",
}


@pytest.fixture
def admin_api(monkeypatch):
    monkeypatch.setenv("PINECONE_API_KEY", "test")
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")
    from sky_leap.auth import get_current_user
    from sky_leap.main import create_dev_app

    app = create_dev_app()
    app.dependency_overrides[get_current_user] = lambda: {"cognito:groups": ["admins"]}
    resource = boto3.resource(
        "dynamodb",
        region_name="us-east-1",
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
    )
    settings = Settings(
        pinecone_api_key="test", portfolio_owner_id=OWNER, aws_dynamodb_table=TABLE
    )
    app.dependency_overrides[get_settings] = lambda: settings
    monkeypatch.setattr(boto3, "resource", lambda *args, **kwargs: resource)
    assert resource.meta is not None
    with TestClient(app) as client, Stubber(resource.meta.client) as stub:
        yield client, stub, settings, DynamoDb(resource, TABLE)
        stub.assert_no_pending_responses()


def stored(data, section="projects"):
    item = {"id": str(OWNER), "section": section, "data": data}
    return {"Item": TypeSerializer().serialize(item)["M"]}


def test_get_projects(admin_api):
    client, stub, _, _ = admin_api
    project = {
        **PROJECT,
        "visual": "flow",
        "flow": {"top": ["Input"], "middle": ["Process"], "bottom": ["Output"]},
        "case_study_url": "https://example.org/study",
    }
    stub.add_response(
        "get_item", stored({"projects": [{**project, "internal": "private"}]}), GET
    )
    response = client.get(PATH, params={"user_id": "another-owner"})
    assert response.status_code == 200
    assert response.json() == {"projects": [project]}


@pytest.mark.parametrize("projects", [[], [PROJECT], [{**PROJECT, "visual": "layers"}]])
def test_optional_project_fields(admin_api, projects):
    client, stub, _, _ = admin_api
    stub.add_response("get_item", stored({"projects": projects}), GET)
    response = client.get(PATH)
    assert response.status_code == 200
    assert response.json() == {
        "projects": [
            {**item, "flow": None, "case_study_url": None} for item in projects
        ]
    }


SECTIONS = [
    (
        "hero",
        {
            "first_name": "A",
            "last_name": "B",
            "headline": "Hi",
            "role": "Dev",
            "company": "C",
            "portrait_url": None,
            "resume_url": None,
        },
    ),
    (
        "about",
        {"bio": "Bio", "languages": ["English"], "focus_areas": [], "secondary": ""},
    ),
    (
        "contact",
        {
            "email": "a@example.org",
            "location": "Goa",
            "open_to": "Work",
            "timezone": "IST",
            "topics": [],
        },
    ),
    ("education", {"qualifications": []}),
    ("experience", {"period": "2025", "summary": "Dev", "experience_history": []}),
    ("skills", {"categories": []}),
    ("social", {"linkedin": None, "github": "https://github.com/example"}),
    ("projects", {"projects": [{**PROJECT, "flow": None, "case_study_url": None}]}),
    (
        "research",
        {"research": [{"id": "r", "title": "Research", "body": "Study", "focus": []}]},
    ),
    (
        "writing",
        {
            "writing": [
                {
                    "id": "w",
                    "title": "Article",
                    "date": "2026-01-02",
                    "category": "Web",
                    "summary": "Article",
                    "url": "https://example.org",
                }
            ]
        },
    ),
]


@pytest.mark.parametrize(("section", "data"), SECTIONS)
def test_get_section(admin_api, section, data):
    client, stub, _, _ = admin_api
    expected = {**GET, "Key": {"id": str(OWNER), "section": section}}
    stub.add_response("get_item", stored(data, section), expected)
    response = client.get(f"/admin/portfolio/{section}")
    assert response.status_code == 200
    assert response.json() == data
    assert response.headers["ETag"] == '"0"'


def test_unknown_section_returns_422(admin_api):
    client, _, _, _ = admin_api
    assert client.get("/admin/portfolio/unsupported").status_code == 422


def test_other_section_returns_domain_model(admin_api):
    _, stub, _, repo = admin_api
    data = {"bio": "Bio", "languages": ["English"], "focus_areas": []}
    expected = {**GET, "Key": {"id": str(OWNER), "section": "about"}}
    stub.add_response("get_item", stored(data, "about"), expected)
    assert repo.get_section(OWNER, Section.ABOUT) == (About("Bio", (), ("English",)), 0)


def test_unknown_section_rejected_before_read(admin_api):
    _, _, _, repo = admin_api
    with pytest.raises(ValueError, match="unsupported"):
        repo.get_section(OWNER, "unsupported")


@pytest.mark.parametrize(
    ("result", "status"),
    [
        ({}, 404),
        ({"Item": {"id": {"S": str(OWNER)}}}, 500),
        (stored(None), 500),
        (stored({"projects": "private"}), 500),
        (stored({"projects": [{**PROJECT, "title": " "}]}), 500),
        (stored({"projects": [{**PROJECT, "visual": "unknown"}]}), 500),
        (stored({"projects": [{**PROJECT, "visual": "flow"}]}), 500),
        (
            stored(
                {"projects": [{**PROJECT, "case_study_url": "http://private.example"}]}
            ),
            500,
        ),
    ],
)
def test_missing_or_invalid_projects(admin_api, result, status):
    client, stub, _, _ = admin_api
    stub.add_response("get_item", result, GET)
    response = client.get(PATH)
    assert response.status_code == status
    assert "private" not in response.text


def test_unavailable(admin_api):
    client, stub, _, _ = admin_api
    stub.add_client_error(
        "get_item", "InternalServerError", "private", expected_params=GET
    )
    response = client.get(PATH)
    assert response.status_code == 503
    assert "private" not in response.text


def test_missing_owner_configuration(admin_api):
    client, _, settings, _ = admin_api
    settings.portfolio_owner_id = None
    assert client.get(PATH).status_code == 500


def test_default_app_requires_authentication_for_admin_routes(admin_api):
    from sky_leap.main import app

    with TestClient(app) as client:
        assert client.get(PATH).status_code == 401
        assert client.put(PATH, json={"projects": []}).status_code == 401
        assert "/admin/portfolio/{section}" in app.openapi()["paths"]


WRITE_CONDITIONS = {
    None: ("attribute_not_exists(#id)", {"#id": "id"}),
    0: ("attribute_exists(#id) AND attribute_not_exists(#version)", {"#id": "id"}),
    1: ("#version = :expected", {}),
}


def expected_write(section, data, version):
    condition, names = WRITE_CONDITIONS[version]
    values = {":data": data, ":version": (version or 0) + 1}
    if version:
        values[":expected"] = version
    return {
        "Key": {"id": str(OWNER), "section": section},
        "UpdateExpression": "SET #data = :data, #version = :version",
        "ConditionExpression": condition,
        "ExpressionAttributeNames": {"#data": "data", "#version": "version", **names},
        "ExpressionAttributeValues": values,
        "TableName": TABLE,
    }


@pytest.mark.parametrize(("section", "data"), SECTIONS)
@pytest.mark.parametrize("version", [None, 0, 1])
def test_upsert_sections(admin_api, section, data, version):
    client, stub, _, _ = admin_api
    headers = (
        {"If-None-Match": "*"} if version is None else {"If-Match": f'"{version}"'}
    )
    stub.add_response("update_item", {}, expected_write(section, data, version))
    response = client.put(f"/admin/portfolio/{section}", headers=headers, json=data)
    assert response.status_code == (201 if version is None else 200)
    assert response.json() == data


@pytest.mark.parametrize(
    "projects",
    [
        [PROJECT, {**PROJECT, "id": "new"}],
        [{**PROJECT, "title": "Edited"}],
        [{**PROJECT, "id": "new"}, PROJECT],
        [],
    ],
)
def test_replace_project_list(admin_api, projects):
    client, stub, _, _ = admin_api
    data = {
        "projects": [
            {**project, "flow": None, "case_study_url": None} for project in projects
        ]
    }
    stub.add_response("update_item", {}, expected_write("projects", data, 1))
    response = client.put(
        PATH, headers={"If-Match": '"1"'}, json={"projects": projects}
    )
    assert response.status_code == 200
    assert response.json() == data


@pytest.mark.parametrize(
    "data",
    [
        {"bio": "Wrong section"},
        {"projects": [{"rowKey": 1, **PROJECT}]},
        {"projects": [PROJECT, PROJECT]},
    ],
)
def test_reject_invalid_write(admin_api, data):
    client, _, _, _ = admin_api
    assert (
        client.put(PATH, headers={"If-None-Match": "*"}, json=data).status_code == 422
    )


@pytest.mark.parametrize(
    ("code", "status"),
    [
        ("ConditionalCheckFailedException", 412),
        ("InternalServerError", 503),
    ],
)
def test_write_failures(admin_api, code, status):
    client, stub, _, _ = admin_api
    data = {"projects": []}
    stub.add_client_error(
        "update_item",
        code,
        "private",
        expected_params=expected_write("projects", data, 1),
    )
    response = client.put(PATH, headers={"If-Match": '"1"'}, json=data)
    assert response.status_code == status
    assert "private" not in response.text


def test_write_requires_precondition(admin_api):
    client, _, _, _ = admin_api
    assert client.put(PATH, json={"projects": []}).status_code == 428


def test_cors_allows_conditional_writes_and_exposes_version(admin_api):
    client, stub, _, _ = admin_api
    origin = "http://localhost:5173"
    preflight = client.options(
        PATH,
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "content-type,if-match,if-none-match",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers["Access-Control-Allow-Origin"] == origin
    stub.add_response(
        "get_item",
        {
            "Item": {
                **stored({"projects": []})["Item"],
                "version": {"N": "2"},
            }
        },
        GET,
    )
    response = client.get(PATH, headers={"Origin": origin})
    assert response.headers["ETag"] == '"2"'
    assert response.headers["Access-Control-Expose-Headers"] == "ETag"
