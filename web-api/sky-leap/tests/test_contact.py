import base64
import json
from datetime import UTC, datetime
from uuid import UUID

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from boto3.dynamodb.types import TypeSerializer
from botocore.stub import Stubber
from fastapi.testclient import TestClient

from sky_leap.auth import get_current_user
from sky_leap.core.config import Settings, get_settings
from sky_leap.main import create_dev_app

PATH = "/contact/messages"
ADMIN_PATH = "/admin/contact/messages/visitor"
INBOX = "/admin/contact/conversations"
TABLE = "test-messages"
MESSAGE = {
    "user_id": "visitor",
    "message_id": "f13dcabe-d1bb-453b-a430-8cbb687202cc",
    "sent_at": "2026-12-27T10:30:00Z",
    "message": "Hello",
    "sender": "USER",
}


def stored(item):
    return TypeSerializer().serialize(item)["M"]


def query(subject):
    return {
        "TableName": TABLE,
        "KeyConditionExpression": Key("user_id").eq(subject)
        & Key("sent_at").lt("SUMMARY"),
    }


@pytest.fixture
def contact_api(monkeypatch):
    app = create_dev_app()
    settings = Settings(
        pinecone_api_key="test",
        aws_dynamodb_chat_table=TABLE,
        cognito_admin_group="admins",
    )
    app.dependency_overrides[get_settings] = lambda: settings
    claims = {"sub": "visitor", "cognito:groups": []}
    app.dependency_overrides[get_current_user] = lambda: claims
    resource = boto3.resource(
        "dynamodb",
        region_name="us-east-1",
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
    )
    monkeypatch.setattr(boto3, "resource", lambda *args, **kwargs: resource)
    with TestClient(app) as client, Stubber(resource.meta.client) as stub:
        yield client, stub, claims, settings
        stub.assert_no_pending_responses()


@pytest.mark.parametrize("path", [PATH, ADMIN_PATH, INBOX])
def test_login_required(path):
    app = create_dev_app()
    app.dependency_overrides[get_settings] = lambda: Settings(pinecone_api_key="test")
    with TestClient(app) as client:
        assert client.get(path).status_code == 401
        if path == PATH:
            assert client.post(path, json={"message": "Hello"}).status_code == 401


@pytest.fixture
def transactions(contact_api, monkeypatch):
    calls = []
    db = boto3.resource("dynamodb").meta.client
    write = db.transact_write_items

    def capture(**kwargs):
        calls.append(kwargs)
        return write(**kwargs)

    monkeypatch.setattr(db, "transact_write_items", capture)
    return calls


@pytest.mark.parametrize("name", [None, "Rahul"])
def test_send_message(contact_api, transactions, name):
    client, stub, claims, _ = contact_api
    if name:
        claims["name"] = name
    stub.add_response("transact_write_items", {})
    response = client.post(PATH, json={"message": "  Hello  "})
    assert response.status_code == 201
    data = response.json()
    assert data["user_id"] == claims["sub"]
    assert data["sender"] == "USER"
    assert data["message"] == "Hello"
    assert UUID(data["message_id"]).version == 4
    assert datetime.fromisoformat(data["sent_at"]).tzinfo == UTC
    (call,) = transactions
    assert call["ClientRequestToken"] == data["message_id"]
    put, update = call["TransactItems"]
    assert put["Put"]["TableName"] == TABLE
    assert put["Put"]["ConditionExpression"] == "attribute_not_exists(user_id)"
    item = put["Put"]["Item"]
    assert datetime.fromisoformat(item["sent_at"]) == datetime.fromisoformat(
        data["sent_at"]
    )
    assert item == {**data, "sent_at": item["sent_at"]}
    summary = update["Update"]
    assert summary["TableName"] == TABLE
    assert summary["Key"] == {"user_id": "visitor", "sent_at": "SUMMARY"}
    assert "last_message_at < :at" in summary["ConditionExpression"]
    assert "ADD unread_count :one" in summary["UpdateExpression"]
    assert ("if_not_exists(user_name" in summary["UpdateExpression"]) == (name is None)
    assert summary["ExpressionAttributeValues"] == {
        ":name": name or "visitor",
        ":inbox": "INBOX",
        ":at": item["sent_at"],
        ":one": 1,
        ":sender": "USER",
        ":text": "Hello",
    }


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"message": ""},
        {"message": "  "},
        {"message": "x" * 2001},
        {"message": "Hi", "sender": "ADMIN"},
        {"message": "Hi", "user_id": "other"},
        {"message": "Hi", "sent_at": "2026-12-27T10:30:00Z"},
    ],
)
def test_reject_invalid_send_before_writing(contact_api, body):
    client, _, _, _ = contact_api
    assert client.post(PATH, json=body).status_code == 422


def test_send_unavailable(contact_api):
    client, stub, _, _ = contact_api
    stub.add_client_error("transact_write_items", "InternalServerError")
    assert client.post(PATH, json={"message": "Hi"}).status_code == 503


def test_timestamp_collision_does_not_overwrite(contact_api):
    client, stub, _, _ = contact_api
    stub.add_client_error(
        "transact_write_items",
        "TransactionCanceledException",
        modeled_fields={
            "CancellationReasons": [
                {"Code": "ConditionalCheckFailed"},
                {"Code": "None"},
            ]
        },
    )
    assert client.post(PATH, json={"message": "Hi"}).status_code == 503


def test_late_message_preserves_newer_preview(contact_api, transactions):
    client, stub, _, _ = contact_api
    stub.add_client_error(
        "transact_write_items",
        "TransactionCanceledException",
        modeled_fields={
            "CancellationReasons": [
                {"Code": "None"},
                {"Code": "ConditionalCheckFailed"},
            ]
        },
    )
    stub.add_response("transact_write_items", {})
    assert client.post(PATH, json={"message": "x" * 2000}).status_code == 201
    first, retry = (call["TransactItems"] for call in transactions)
    assert first[0] == retry[0]
    update = retry[1]["Update"]
    assert update["Key"] == first[1]["Update"]["Key"]
    assert update["ConditionExpression"] == "last_message_at > :at"
    assert update["UpdateExpression"] == "ADD unread_count :one"


def test_own_history_ignores_requested_user_and_follows_pages(contact_api):
    client, stub, _, _ = contact_api
    key = {"user_id": "visitor", "sent_at": MESSAGE["sent_at"]}
    reply = {
        **MESSAGE,
        "message_id": "e13dcabe-d1bb-453b-a430-8cbb687202cd",
        "sent_at": "2026-12-27T10:31:00Z",
        "message": "Welcome",
        "sender": "ADMIN",
    }
    stub.add_response(
        "query",
        {"Items": [stored(MESSAGE)], "LastEvaluatedKey": stored(key)},
        query("visitor"),
    )
    stub.add_response(
        "query",
        {"Items": [stored(reply)]},
        {**query("visitor"), "ExclusiveStartKey": key},
    )
    response = client.get(PATH, params={"user_id": "someone-else"})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == [MESSAGE, reply]


def test_empty_history(contact_api):
    client, stub, _, _ = contact_api
    stub.add_response("query", {"Items": []}, query("visitor"))
    response = client.get(PATH)
    assert response.status_code == 200
    assert response.json() == []


def test_admin_reads_visitor_history(contact_api):
    client, stub, claims, _ = contact_api
    claims.update({"sub": "owner", "cognito:groups": ["admins"]})
    stub.add_response("query", {"Items": [stored(MESSAGE)]}, query("visitor"))
    response = client.get(ADMIN_PATH)
    assert response.status_code == 200
    assert response.json() == [MESSAGE]


def test_non_admin_denied(contact_api):
    client, _, _, _ = contact_api
    assert client.get(ADMIN_PATH).status_code == 403
    assert client.get(INBOX).status_code == 403


SUMMARY = {
    "user_id": "visitor",
    "user_name": "Rahul Kumar",
    "last_message": "Hello",
    "last_sender": "USER",
    "last_message_at": "2026-12-27T10:30:00Z",
    "unread_count": 3,
}
INDEX_KEYS = {"inbox_pk": "INBOX", "sent_at": "SUMMARY"}
PAGE_KEY = {
    **INDEX_KEYS,
    "user_id": "visitor",
    "last_message_at": SUMMARY["last_message_at"],
}


def inbox_query(limit=10):
    return {
        "TableName": TABLE,
        "IndexName": "inbox-index",
        "KeyConditionExpression": Key("inbox_pk").eq("INBOX"),
        "ScanIndexForward": False,
        "Limit": limit,
    }


@pytest.fixture
def inbox_api(contact_api):
    client, stub, claims, _ = contact_api
    claims["cognito:groups"] = ["admins"]
    return client, stub


def test_inbox_pagination(inbox_api):
    client, stub = inbox_api
    stub.add_response(
        "query",
        {
            "Items": [stored({**SUMMARY, **INDEX_KEYS})],
            "LastEvaluatedKey": stored(PAGE_KEY),
        },
        inbox_query(1),
    )
    response = client.get(INBOX, params={"limit": 1})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["conversations"] == [SUMMARY]
    cursor = response.json()["next_cursor"]
    assert cursor
    older = {
        **SUMMARY,
        "user_id": "other",
        "user_name": "Other",
        "last_sender": "ADMIN",
        "last_message_at": "2026-12-26T10:30:00Z",
        "unread_count": 0,
    }
    stub.add_response(
        "query",
        {"Items": [stored({**older, **INDEX_KEYS})]},
        {**inbox_query(1), "ExclusiveStartKey": PAGE_KEY},
    )
    response = client.get(INBOX, params={"cursor": cursor, "limit": 1})
    assert response.json() == {"conversations": [older], "next_cursor": None}


@pytest.mark.parametrize("params,limit", [({}, 10), ({"limit": 50}, 50)])
def test_empty_inbox(inbox_api, params, limit):
    client, stub = inbox_api
    stub.add_response("query", {"Items": []}, inbox_query(limit))
    assert client.get(INBOX, params=params).json() == {
        "conversations": [],
        "next_cursor": None,
    }


@pytest.mark.parametrize("limit", [0, -1, 51, "bad"])
def test_inbox_rejects_invalid_limit(inbox_api, limit):
    client, _ = inbox_api
    assert client.get(INBOX, params={"limit": limit}).status_code == 422


@pytest.mark.parametrize(
    "cursor",
    [
        "",
        "%",
        "x" * 4097,
        {},
        {**PAGE_KEY, "inbox_pk": "OTHER"},
        {**PAGE_KEY, "user_id": 7},
        {**PAGE_KEY, "last_message_at": "invalid"},
        {**PAGE_KEY, "sent_at": "MESSAGE"},
        {**PAGE_KEY, "extra": 1},
    ],
)
def test_inbox_rejects_invalid_cursor(inbox_api, cursor):
    client, _ = inbox_api
    if isinstance(cursor, dict):
        raw = json.dumps(cursor, sort_keys=True, separators=(",", ":")).encode()
        cursor = base64.urlsafe_b64encode(raw).decode()
    assert client.get(INBOX, params={"cursor": cursor}).status_code == 400


def test_inbox_missing_name(inbox_api):
    client, stub = inbox_api
    item = {**SUMMARY, **INDEX_KEYS}
    del item["user_name"]
    stub.add_response("query", {"Items": [stored(item)]}, inbox_query())
    assert client.get(INBOX).json()["conversations"][0]["user_name"] == "visitor"


@pytest.mark.parametrize(
    "changes",
    [
        {"last_sender": "UNKNOWN"},
        {"unread_count": -1},
        {"last_message_at": "invalid"},
        {"sent_at": "unexpected"},
    ],
)
def test_inbox_invalid_record(inbox_api, changes):
    client, stub = inbox_api
    stub.add_response(
        "query",
        {"Items": [stored({**SUMMARY, **INDEX_KEYS, **changes})]},
        inbox_query(),
    )
    assert client.get(INBOX).status_code == 500


def test_inbox_unavailable(inbox_api):
    client, stub = inbox_api
    stub.add_client_error("query", "InternalServerError", expected_params=inbox_query())
    assert client.get(INBOX).status_code == 503


def test_unavailable(contact_api):
    client, stub, _, _ = contact_api
    stub.add_client_error(
        "query", "ResourceNotFoundException", expected_params=query("visitor")
    )
    assert client.get(PATH).status_code == 503


@pytest.mark.parametrize("field", ["sent_at", "sender", "message_id", "message"])
def test_invalid_record(contact_api, field):
    client, stub, _, _ = contact_api
    item = {**MESSAGE, field: None}
    stub.add_response("query", {"Items": [stored(item)]}, query("visitor"))
    response = client.get(PATH)
    assert response.status_code == 500
    assert response.json() == {"detail": "Invalid message data"}


def test_missing_configuration(contact_api):
    client, _, _, settings = contact_api
    settings.aws_dynamodb_chat_table = ""
    assert client.get(PATH).status_code == 500


def test_chat_table_environment_alias(monkeypatch):
    monkeypatch.delenv("AWS_DYNAMODB_CHAT_TABLE", raising=False)
    monkeypatch.setenv("AWS_DYNMODB_CHAT_TABLE", "legacy")
    assert (
        Settings(pinecone_api_key="test", _env_file=None).aws_dynamodb_chat_table
        == "legacy"
    )
    monkeypatch.setenv("AWS_DYNAMODB_CHAT_TABLE", TABLE)
    assert (
        Settings(pinecone_api_key="test", _env_file=None).aws_dynamodb_chat_table
        == TABLE
    )
