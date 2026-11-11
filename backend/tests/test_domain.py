import pytest
from pydantic import ValidationError

from app.domain import FIELDS, as_field, authorize, get_field, irrigation_recommendation
from app.models import AppError, RequestInput
from app.store import fingerprint


def test_authorized_workspace_and_field_scoping():
    assert authorize("demo-farmer", "north-acre")["role"] == "farmer"
    with pytest.raises(AppError) as error:
        authorize("demo-farmer", "willow-creek")
    assert error.value.status == 403
    with pytest.raises(AppError) as error:
        get_field("willow-field-1", "north-acre")
    assert error.value.status == 403


def test_irrigation_advisory_uses_rain_and_equipment_context():
    dry = irrigation_recommendation("north-field-1", "north-acre")
    assert dry["priority"] == "timely-review"
    assert dry["moisture_gap_percentage_points"] == 13
    assert dry["source"]["classification"] == "synthetic"
    assert "No equipment command" in dry["disclaimer"]

    rainy = irrigation_recommendation("north-field-2", "north-acre")
    assert rainy["priority"] == "monitor"
    assert any("rain" in reason.lower() for reason in rainy["rationale"])
    assert any("maintenance" in reason.lower() for reason in rainy["rationale"])


def test_typed_field_and_request_reject_invalid_values():
    assert as_field("north-field-1", "north-acre").crop == "Sweet corn"
    with pytest.raises(ValidationError):
        RequestInput(workspace_id="north-acre", field_id="unknown-field", extra="ignored")
    with pytest.raises(AppError):
        irrigation_recommendation("unknown-field", "north-acre")


def test_idempotency_fingerprint_is_stable():
    assert fingerprint({"field": "a", "workspace": "b"}) == fingerprint({"workspace": "b", "field": "a"})
    assert fingerprint({"field": "a"}) != fingerprint({"field": "b"})


@pytest.mark.parametrize("field_id", FIELDS)
def test_every_fixture_has_an_advisory_source(field_id):
    workspace = FIELDS[field_id]["workspace_id"]
    output = irrigation_recommendation(field_id, workspace)
    assert output["priority"] in {"monitor", "review", "timely-review"}
    assert output["source"]["provider"] == "farm-operations"