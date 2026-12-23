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


PUBLIC_SECTIONS = {
    "hero": {**HERO, "portrait_url": None, "resume_url": "https://example.org/resume"},
    "about": {
        "bio": "Bio",
        "focus_areas": [],
        "languages": [],
        "secondary": "Another paragraph",
    },
    "contact": {
        "email": "ada@example.org",
        "location": "London",
        "timezone": "GMT",
        "open_to": "Mentoring",
        "topics": [],
    },
    "education": {
        "qualifications": [{"course": "Math", "stream": "Science", "college": "Uni"}]
    },
    "experience": {
        "period": "2020-present",
        "summary": "Software",
        "experience_history": [],
    },
    "skills": {"categories": [{"category": "Languages", "skills": ["Python"]}]},
    "social": {"linkedin": None, "github": "https://github.com/example"},
    "projects": {
        "projects": [
            {
                "id": "p",
                "title": "Project",
                "category": "Web",
                "summary": "Summary",
                "tags": [],
                "visual": "grid",
                "flow": None,
                "case_study_url": "https://example.org/study",
            }
        ]
    },
    "research": {
        "research": [{"id": "r", "title": "Research", "body": "Study", "focus": []}]
    },
    "writing": {
        "writing": [
            {
                "id": "w",
                "title": "Writing",
                "category": "Web",
                "date": "2026-01-02",
                "summary": "Summary",
                "url": "https://example.org",
            }
        ]
    },
}


def section_read(section):
    return {
        "TableName": "test-portfolio",
        "Key": {"id": OWNER, "section": section},
        "ConsistentRead": True,
    }


@pytest.mark.parametrize(("section", "data"), PUBLIC_SECTIONS.items())
def test_public_section(portfolio_api, section, data):
    client, stub, _ = portfolio_api
    item = items(**{section: {**data, "internal": "private"}})[0]
    stub.add_response("get_item", {"Item": item}, section_read(section))
    response = client.get(f"/portfolio/{section}")
    assert response.status_code == 200
    assert response.json() == data
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize(
    ("db_result", "status"),
    [
        ({}, 404),
        ({"Item": items(projects={"projects": []})[0]}, 200),
        ({"Item": items(projects={"projects": "invalid"})[0]}, 500),
    ],
)
def test_public_section_missing_empty_or_invalid(portfolio_api, db_result, status):
    client, stub, _ = portfolio_api
    stub.add_response("get_item", db_result, section_read("projects"))
    response = client.get("/portfolio/projects")
    assert response.status_code == status
    if status == 200:
        assert response.json() == {"projects": []}
    if status == 404:
        assert response.json() == {"detail": "Projects not found"}
        assert response.headers["Cache-Control"] == "no-store"


def test_public_section_unavailable(portfolio_api):
    client, stub, _ = portfolio_api
    stub.add_client_error(
        "get_item", "InternalServerError", expected_params=section_read("projects")
    )
    assert client.get("/portfolio/projects").status_code == 503


def test_public_section_does_not_accept_writes(portfolio_api):
    client, _, _ = portfolio_api
    assert client.put("/portfolio/projects", json={"projects": []}).status_code == 405
    assert (
        client.put("/admin/portfolio/projects", json={"projects": []}).status_code
        == 401
    )
