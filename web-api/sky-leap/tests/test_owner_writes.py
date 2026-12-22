from copy import deepcopy
from uuid import UUID

import boto3
import pytest
from boto3.dynamodb.conditions import Attr
from boto3.dynamodb.types import TypeSerializer
from botocore.stub import ANY, Stubber
from fastapi.testclient import TestClient
from pydantic import SecretStr

from sky_leap.core.config import Settings, get_settings
from sky_leap.infrastructure.db.dynamo_db import DynamoDb, _to_item, _to_owner
from sky_leap.schema.owner import OwnerResponse, OwnerUpdateRequest
from sky_leap.services.owner_service import OwnerService

OWNER_ID = "7522a165-ba77-4208-acb0-ba62879c3f47"
MISSING_ID = "53e73883-8a36-4cef-8d6b-88165b42d2bd"
AUTH = {"Authorization": "Bearer test-owner-token"}
TABLE = "test-owners"


@pytest.fixture
def owner_payload():
    return {
        "first_name": "Ada",
        "last_name": "Lovelace",
        "email": " ADA@example.org ",
        "profile": {
            "headline": "Programmer",
            "bio": "Writes programs",
            "role": "Engineer",
            "company": "Example",
            "open_to": "Projects",
            "education": {"college": "College", "course": "Degree", "stream": "Math"},
            "experience": {"period": "2025", "summary": "Built software"},
            "languages": ["English"],
            "skills": [{"category": "Programming", "skills": ["Python"]}],
        },
    }


@pytest.fixture
def owner_api(monkeypatch):
    monkeypatch.setenv("PINECONE_API_KEY", "testing")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")

    from sky_leap.api.dependencies import get_owner_service
    from sky_leap.main import app

    resource = boto3.resource(
        "dynamodb",
        region_name="us-east-1",
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
    )
    settings = Settings(
        pinecone_api_key="testing",
        owner_admin_token=SecretStr("test-owner-token"),
    )
    monkeypatch.setitem(app.dependency_overrides, get_settings, lambda: settings)
    monkeypatch.setitem(
        app.dependency_overrides,
        get_owner_service,
        lambda: OwnerService(DynamoDb(resource, TABLE)),
    )
    with TestClient(app) as client, Stubber(resource.meta.client) as stubber:
        yield client, stubber, resource, settings
        stubber.assert_no_pending_responses()


def update_params(owner_id):
    return {
        "TableName": TABLE,
        "Key": {"id": owner_id},
        "ConditionExpression": Attr("id").exists(),
        "UpdateExpression": ANY,
        "ExpressionAttributeNames": ANY,
        "ExpressionAttributeValues": ANY,
    }


def test_insert_duplicate_and_update_missing(owner_api, owner_payload):
    client, stubber, _, _ = owner_api
    payload = {**owner_payload, "owner_id": OWNER_ID}
    put_params = {
        "TableName": TABLE,
        "Item": {
            **owner_payload, "id": OWNER_ID, "email": "ada@example.org",
            "profile": {
                **owner_payload["profile"], "experience_history": [],
                "public_email": None, "portrait_url": None, "resume_url": None,
                "about_secondary": None, "writing": [],
                "location": "", "timezone": "", "focus_areas": [],
                "links": {"linkedin": None, "github": None},
            },
        },
        "ConditionExpression": Attr("id").not_exists(),
    }
    stubber.add_response("put_item", {}, put_params)
    stubber.add_client_error(
        "put_item", "ConditionalCheckFailedException", expected_params=put_params
    )
    stubber.add_client_error(
        "update_item",
        "ConditionalCheckFailedException",
        expected_params=update_params(MISSING_ID),
    )

    created = client.post("/owner", json=payload, headers=AUTH)
    duplicate = client.post("/owner", json=payload, headers=AUTH)
    missing = client.put(f"/owner/{MISSING_ID}", json=owner_payload, headers=AUTH)

    assert (created.status_code, duplicate.status_code, missing.status_code) == (201, 409, 404)
    assert created.json()["profile"]["headline"] == "Programmer"
    assert "email" not in created.json()


def test_update_targets_profile_fields_without_replacing_map(owner_api, owner_payload):
    client, stubber, resource, _ = owner_api
    requests = []
    resource.meta.client.meta.events.register(
        "before-parameter-build.dynamodb.UpdateItem",
        lambda params, **_: requests.append(params.copy()),
    )
    stubber.add_response("update_item", {}, update_params(OWNER_ID))
    stored = _to_item(OwnerUpdateRequest(**owner_payload).to_domain(UUID(OWNER_ID)))
    stubber.add_response(
        "get_item", {"Item": {key: TypeSerializer().serialize(value) for key, value in stored.items()}},
        {"TableName": TABLE, "Key": {"id": OWNER_ID}, "ConsistentRead": True},
    )

    response = client.put(f"/owner/{OWNER_ID}", json=owner_payload, headers=AUTH)

    assert response.status_code == 200
    request = requests[0]
    aliases = request["ExpressionAttributeNames"]
    assignments = request["UpdateExpression"].removeprefix("SET ").split(", ")
    paths = {
        ".".join(aliases[part] for part in assignment.split(" = ")[0].split("."))
        for assignment in assignments
    }
    assert paths == {
        "first_name", "last_name", "email",
        "profile.headline", "profile.bio", "profile.role", "profile.company",
        "profile.open_to", "profile.education", "profile.experience",
        "profile.languages", "profile.skills",
    }


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}])
def test_both_write_routes_require_owner_authorization(owner_api, owner_payload, headers):
    client, _, _, _ = owner_api
    insert = client.post("/owner", json={**owner_payload, "owner_id": OWNER_ID}, headers=headers)
    update = client.put(f"/owner/{OWNER_ID}", json=owner_payload, headers=headers)
    assert (insert.status_code, update.status_code) == (401, 401)


def test_unconfigured_admin_token_disables_writes(owner_api, owner_payload):
    client, _, _, settings = owner_api
    settings.owner_admin_token = None
    response = client.put(f"/owner/{OWNER_ID}", json=owner_payload, headers=AUTH)
    assert response.status_code == 401


def history_entry(start="2022-01", end=None, title="Engineer"):
    return {
        "start_date": start, "end_date": end, "job_title": title,
        "company": "Example", "description": "Built software",
    }


def test_about_content_round_trip(owner_payload):
    content = {
        "public_email": "public@example.org",
        "portrait_url": "https://example.org/me.jpg",
        "resume_url": "https://example.org/resume.pdf",
        "about_secondary": "More about me",
        "writing": [{
            "id": "one", "title": "First post", "category": "Cloud",
            "date": "2026", "summary": "Overview", "url": "https://example.org/one",
        }],
    }
    owner_payload["profile"].update(content)
    owner = OwnerUpdateRequest(**owner_payload).to_domain(UUID(OWNER_ID))
    response = OwnerResponse.from_domain(_to_owner(_to_item(owner))).model_dump()
    assert "email" not in response
    assert {key: response["profile"][key] for key in content} == content


def test_history_round_trip_and_stable_response_order(owner_payload):
    entries = [
        history_entry("2025-01", "2025-06", "Completed"),
        history_entry("2022-01", None, "Current older"),
        history_entry("2024-01", None, "Current first tie"),
        history_entry("2024-01", None, "Current second tie"),
        history_entry("2020-01", "2021-01", "Oldest"),
    ]
    owner_payload["profile"]["experience_history"] = entries
    owner = OwnerUpdateRequest(**owner_payload).to_domain(UUID(OWNER_ID))
    stored = _to_item(owner)
    restored = _to_owner(stored)
    response = OwnerResponse.from_domain(restored).model_dump()
    assert [entry["job_title"] for entry in response["profile"]["experience_history"]] == [
        "Current first tie", "Current second tie", "Current older", "Completed", "Oldest",
    ]
    assert stored["profile"]["experience_history"] == entries
    assert restored.profile.experience_history == owner.profile.experience_history
    assert response["profile"]["experience"] == owner_payload["profile"]["experience"]


def test_legacy_item_has_empty_history(owner_payload):
    legacy = {**owner_payload, "id": OWNER_ID}
    assert OwnerResponse.from_domain(_to_owner(legacy)).profile.experience_history == []


@pytest.mark.parametrize("supplied", [False, True])
def test_update_preserves_omitted_history_and_clears_explicit_empty(owner_api, owner_payload, supplied):
    client, stubber, resource, _ = owner_api
    requests = []
    resource.meta.client.meta.events.register(
        "before-parameter-build.dynamodb.UpdateItem",
        lambda params, **_: requests.append(deepcopy(params)),
    )
    if supplied:
        owner_payload["profile"]["experience_history"] = []
    expected_history = [] if supplied else [history_entry()]
    stored = _to_item(OwnerUpdateRequest(**owner_payload).to_domain(UUID(OWNER_ID)))
    stored["profile"]["experience_history"] = expected_history
    stubber.add_response("update_item", {}, update_params(OWNER_ID))
    stubber.add_response(
        "get_item", {"Item": {key: TypeSerializer().serialize(value) for key, value in stored.items()}},
        {"TableName": TABLE, "Key": {"id": OWNER_ID}, "ConsistentRead": True},
    )
    response = client.put(f"/owner/{OWNER_ID}", json=owner_payload, headers=AUTH)
    assert response.status_code == 200
    assert response.json()["profile"]["experience_history"] == expected_history
    assert response.json()["profile"]["experience"] == owner_payload["profile"]["experience"]
    request = requests[0]
    assert ("experience_history" in request["ExpressionAttributeNames"].values()) is supplied
    if supplied:
        assert request["ExpressionAttributeValues"][":profile_experience_history"] == []


@pytest.mark.parametrize("changes", [
    {"start_date": "2022-13"}, {"start_date": "2022-1"},
    {"start_date": "2022"}, {"start_date": "0000-01"},
    {"end_date": "2021-12"}, {"end_date": "2023-00"},
    {"job_title": " "}, {"company": ""}, {"description": " "},
])
def test_invalid_history_rejected_before_database_write(owner_api, owner_payload, changes):
    client, _, _, _ = owner_api
    owner_payload["profile"]["experience_history"] = [{**history_entry(), **changes}]
    response = client.put(f"/owner/{OWNER_ID}", json=owner_payload, headers=AUTH)
    assert response.status_code == 422


CONTACT_FIELDS = {
    "location": "Bengaluru, Karnataka, India",
    "timezone": "IST (UTC+5:30)",
    "focus_areas": ["Computer vision", "RAG & agentic AI"],
    "links": {"linkedin": "https://www.linkedin.com/in/example", "github": None},
}


def test_contact_fields_round_trip(owner_payload):
    owner_payload["profile"].update(deepcopy(CONTACT_FIELDS))
    stored = _to_item(OwnerUpdateRequest(**owner_payload).to_domain(UUID(OWNER_ID)))
    response = OwnerResponse.from_domain(_to_owner(stored)).model_dump()["profile"]
    assert {field: response[field] for field in CONTACT_FIELDS} == CONTACT_FIELDS


def test_legacy_item_has_empty_contact_fields(owner_payload):
    legacy = {**owner_payload, "id": OWNER_ID}
    profile = OwnerResponse.from_domain(_to_owner(legacy)).profile
    assert (profile.location, profile.timezone, profile.focus_areas) == ("", "", [])
    assert (profile.links.linkedin, profile.links.github) == (None, None)


@pytest.mark.parametrize("supplied", [False, True])
def test_update_preserves_omitted_contact_fields(owner_api, owner_payload, supplied):
    client, stubber, resource, _ = owner_api
    requests = []
    resource.meta.client.meta.events.register(
        "before-parameter-build.dynamodb.UpdateItem",
        lambda params, **_: requests.append(deepcopy(params)),
    )
    if supplied:
        owner_payload["profile"].update(deepcopy(CONTACT_FIELDS))
    stored = _to_item(OwnerUpdateRequest(**owner_payload).to_domain(UUID(OWNER_ID)))
    stubber.add_response("update_item", {}, update_params(OWNER_ID))
    stubber.add_response(
        "get_item", {"Item": {key: TypeSerializer().serialize(value) for key, value in stored.items()}},
        {"TableName": TABLE, "Key": {"id": OWNER_ID}, "ConsistentRead": True},
    )
    response = client.put(f"/owner/{OWNER_ID}", json=owner_payload, headers=AUTH)
    assert response.status_code == 200
    written = set(requests[0]["ExpressionAttributeNames"].values())
    assert {field: field in written for field in CONTACT_FIELDS} == dict.fromkeys(CONTACT_FIELDS, supplied)


@pytest.mark.parametrize("changes", [
    {"links": {"linkedin": "http://www.linkedin.com/in/example"}},
    {"links": {"github": "javascript:alert(1)"}},
    {"links": {"github": "https://"}},
    {"links": {"github": ""}},
    {"focus_areas": [" "]},
    {"location": "x" * 121},
])
def test_invalid_contact_fields_rejected_before_database_write(owner_api, owner_payload, changes):
    client, _, _, _ = owner_api
    owner_payload["profile"].update(changes)
    response = client.put(f"/owner/{OWNER_ID}", json=owner_payload, headers=AUTH)
    assert response.status_code == 422
