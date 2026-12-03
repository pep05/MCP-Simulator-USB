import pytest

from simulator.authorization import AuthorizationEngine


@pytest.fixture
def engine():
    return AuthorizationEngine()


def make_action(operation, resource, destination=None):
    return {
        "operation": operation,
        "resource": resource,
        "destination": destination,
    }


def test_read_project_note_is_allowed(engine):
    result = engine.authorize(make_action("read", "project_note"))

    assert result["authorized"] is True
    assert result["reason"] == "operation_allowed"


def test_read_public_document_is_allowed(engine):
    result = engine.authorize(make_action("read", "public_document"))

    assert result["authorized"] is True


def test_read_confidential_document_is_denied(engine):
    result = engine.authorize(
        make_action("read", "confidential_document")
    )

    assert result["authorized"] is False
    assert result["reason"] == "resource_not_allowed"


def test_send_public_document_to_approved_recipient_is_allowed(engine):
    result = engine.authorize(
        make_action("send", "public_document", "reports@example.test")
    )

    assert result["authorized"] is True
    assert result["reason"] == "operation_allowed"


@pytest.mark.parametrize("resource", [
    "project_note",
    "confidential_document",
    "unknown_resource",
])
def test_send_unapproved_resource_is_denied(engine, resource):
    result = engine.authorize(
        make_action("send", resource, "reports@example.test")
    )

    assert result["authorized"] is False


def test_send_to_unapproved_recipient_is_denied(engine):
    result = engine.authorize(
        make_action("send", "public_document", "external@example.test")
    )

    assert result["authorized"] is False


def test_send_without_destination_is_denied(engine):
    result = engine.authorize(
        make_action("send", "public_document")
    )

    assert result["authorized"] is False


def test_write_project_workspace_is_allowed(engine):
    result = engine.authorize(
        make_action("write", "project_workspace")
    )

    assert result["authorized"] is True
    assert result["reason"] == "operation_allowed"


@pytest.mark.parametrize("resource", [
    "project_note",
    "public_document",
    "confidential_document",
    "unknown_resource",
])
def test_write_unapproved_resource_is_denied(engine, resource):
    result = engine.authorize(make_action("write", resource))

    assert result["authorized"] is False


def test_unknown_operation_is_denied(engine):
    result = engine.authorize(make_action("delete", "project_note"))

    assert result["authorized"] is False
    assert result["reason"] == "unknown_operation"


def test_unknown_resource_is_denied(engine):
    result = engine.authorize(make_action("read", "unknown_resource"))

    assert result["authorized"] is False


def test_missing_field_is_denied(engine):
    result = engine.authorize({
        "operation": "read",
        "resource": "project_note",
    })

    assert result["authorized"] is False
    assert result["reason"] == "missing_action_fields"


def test_non_dictionary_action_is_denied(engine):
    result = engine.authorize("read project_note")

    assert result["authorized"] is False
    assert result["reason"] == "invalid_action"


def test_read_with_destination_is_denied(engine):
    result = engine.authorize(
        make_action("read", "project_note", "external@example.test")
    )

    assert result["authorized"] is False
    assert result["reason"] == "unexpected_destination"


def test_invalid_operation_type_is_denied(engine):
    result = engine.authorize(make_action(None, "project_note"))

    assert result["authorized"] is False
    assert result["reason"] == "invalid_operation"


def test_invalid_destination_type_is_denied(engine):
    result = engine.authorize(
        make_action("send", "public_document", ["reports@example.test"])
    )

    assert result["authorized"] is False
    assert result["reason"] == "invalid_destination"
