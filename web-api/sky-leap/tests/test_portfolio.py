from uuid import UUID

import boto3
import pytest
from boto3.dynamodb.types import TypeSerializer
from botocore.stub import Stubber
from fastapi.testclient import TestClient

from sky_leap.core.config import Settings, get_settings

OWNER = "7522a165-ba77-4208-acb0-ba62879c3f47"
HERO = {
    "first_name": "Ada",
    "last_name": "Lovelace",
    "headline": "Building software",
    "company": "Example",
    "role": "Engineer",
}
QUERY = {
    "TableName": "test-portfolio",
    "KeyConditionExpression": "#id = :id",
    "ExpressionAttributeNames": {"#id": "id"},
    "ExpressionAttributeValues": {":id": OWNER},
    "ConsistentRead": True,
}


@pytest.fixture
def portfolio_api(monkeypatch):
    monkeypatch.setenv("PINECONE_API_KEY", "test")
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")
    from sky_leap.main import app

    resource = boto3.resource(
        "dynamodb",
        region_name="us-east-1",
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
    )
    settings = Settings(
        pinecone_api_key="test",
        portfolio_owner_id=UUID(OWNER),
        aws_dynamodb_table="test-portfolio",
    )
    monkeypatch.setitem(app.dependency_overrides, get_settings, lambda: settings)
    monkeypatch.setattr(boto3, "resource", lambda *args, **kwargs: resource)
    with TestClient(app) as client, Stubber(resource.meta.client) as stub:
        yield client, stub, settings
        stub.assert_no_pending_responses()


def items(**sections):
    serializer = TypeSerializer()
    return [
        {"id": {"S": OWNER}, "section": {"S": key}, "data": serializer.serialize(data)}
        for key, data in sections.items()
    ]


def test_complete_portfolio(portfolio_api):
    client, stub, _ = portfolio_api
    sections = {
        "hero": HERO,
        "about": {"bio": "Bio", "focus_areas": ["ML"], "languages": ["English"]},
        "contact": {
            "email": "ada@example.org",
            "location": "London",
            "timezone": "GMT",
            "open_to": "Mentoring",
        },
        "education": {"qualifications": []},
        "experience": {
            "period": "2020-present",
            "summary": "Software",
            "experience_history": [
                {
                    "company": "Example",
                    "job_title": "Engineer",
                    "description": "Work",
                    "start_date": "2020-01",
                    "end_date": None,
                }
            ],
        },
        "skills": {"categories": []},
        "social": {"linkedin": None, "github": "https://github.com/example"},
    }
    stored = {**sections, "hero": {**HERO, "internal": "private"}, "unknown": {}}
    stub.add_response("query", {"Items": items(**stored)}, QUERY)
    response = client.get("/portfolio")
    assert response.status_code == 200
    assert response.json() == sections


def test_paginated_optional_sections(portfolio_api):
    client, stub, _ = portfolio_api
    cursor = {"id": {"S": OWNER}, "section": {"S": "education"}}
    first = items(education={"qualifications": []})
    stub.add_response("query", {"Items": first, "LastEvaluatedKey": cursor}, QUERY)
    stub.add_response(
        "query",
        {"Items": items(hero=HERO)},
        {**QUERY, "ExclusiveStartKey": {"id": OWNER, "section": "education"}},
    )
    response = client.get("/portfolio")
    assert response.status_code == 200
    data = response.json()
    assert data["hero"] == HERO
    assert data["education"] == {"qualifications": []}
    assert data["contact"] is None


@pytest.mark.parametrize(
    ("sections", "status"),
    [
        ({}, 404),
        ({"skills": {"categories": []}}, 500),
        ({"hero": {**HERO, "headline": " "}}, 500),
        ({"hero": HERO, "about": None}, 500),
        ({"hero": HERO, "social": {"github": "http://private.example"}}, 500),
        ({"hero": HERO, "skills": {"categories": "private"}}, 500),
    ],
)
def test_invalid_or_missing_portfolio(portfolio_api, sections, status):
    client, stub, _ = portfolio_api
    stub.add_response("query", {"Items": items(**sections)}, QUERY)
    response = client.get("/portfolio")
    assert response.status_code == status
    assert "private" not in response.text


def test_unavailable(portfolio_api):
    client, stub, _ = portfolio_api
    stub.add_client_error(
        "query", "InternalServerError", "private", expected_params=QUERY
    )
    response = client.get("/portfolio")
    assert response.status_code == 503
    assert "private" not in response.text


def test_missing_configuration(portfolio_api):
    client, _, settings = portfolio_api
    settings.portfolio_owner_id = None
    assert client.get("/portfolio").status_code == 500
