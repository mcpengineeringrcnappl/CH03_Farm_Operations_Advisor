from datetime import datetime, timezone

from .models import AppError, FarmField

PROTOCOL_VERSION = "2026-07-28"
FIXTURE_UPDATED_AT = "2026-11-07T06:00:00Z"

WORKSPACES = {
    "north-acre": {"id": "north-acre", "name": "North Acre Cooperative", "region": "Northern valley"},
    "willow-creek": {"id": "willow-creek", "name": "Willow Creek Farm", "region": "River plain"},
}

IDENTITIES = {
    "demo-farmer": {"id": "farmer-01", "name": "Avery Brooks", "role": "farmer", "workspaces": ["north-acre"]},
    "demo-agronomist": {"id": "agronomist-01", "name": "Morgan Lee", "role": "agronomist", "workspaces": ["north-acre", "willow-creek"]},
    "demo-cooperative": {"id": "analyst-01", "name": "Sam Rivera", "role": "cooperative analyst", "workspaces": ["north-acre", "willow-creek"]},
    "demo-admin": {"id": "admin-01", "name": "Taylor Quinn", "role": "administrator", "workspaces": ["north-acre", "willow-creek"]},
}

FIELDS = {
    "north-field-1": {
        "id": "north-field-1", "name": "River Bend / Field 01", "workspace_id": "north-acre",
        "crop": "Sweet corn", "crop_cycle_id": "cycle-corn-26", "area_hectares": 18.4,
        "soil_moisture_percent": 21.0, "moisture_target_percent": 34.0,
        "ph": 6.4, "sensor_id": "soil-n1", "equipment_id": "pump-n1",
    },
    "north-field-2": {
        "id": "north-field-2", "name": "Orchard East / Field 02", "workspace_id": "north-acre",
        "crop": "Apples", "crop_cycle_id": "cycle-apple-26", "area_hectares": 9.2,
        "soil_moisture_percent": 37.0, "moisture_target_percent": 31.0,
        "ph": 6.8, "sensor_id": "soil-n2", "equipment_id": "pump-n2",
    },
    "willow-field-1": {
        "id": "willow-field-1", "name": "Willow South / Field 03", "workspace_id": "willow-creek",
        "crop": "Tomatoes", "crop_cycle_id": "cycle-tomato-26", "area_hectares": 6.7,
        "soil_moisture_percent": 24.0, "moisture_target_percent": 32.0,
        "ph": 6.2, "sensor_id": "soil-w1", "equipment_id": "pump-w1",
    },
}

FORECASTS = {
    "north-field-1": {"rain_probability_percent": 15, "rainfall_next_24h_mm": 1.2, "temperature_c": 28.0, "wind_kph": 11.0},
    "north-field-2": {"rain_probability_percent": 72, "rainfall_next_24h_mm": 11.0, "temperature_c": 23.0, "wind_kph": 8.0},
    "willow-field-1": {"rain_probability_percent": 25, "rainfall_next_24h_mm": 2.4, "temperature_c": 30.0, "wind_kph": 14.0},
}

EQUIPMENT = {
    "pump-n1": {"id": "pump-n1", "name": "North pump A", "status": "available", "last_inspection": "2026-10-28"},
    "pump-n2": {"id": "pump-n2", "name": "Orchard pump B", "status": "maintenance-review", "last_inspection": "2026-10-12"},
    "pump-w1": {"id": "pump-w1", "name": "Willow pump C", "status": "available", "last_inspection": "2026-10-30"},
}

CAPABILITY_NAMES = {
    "farm_catalogue": "tool",
    "field_conditions": "tool",
    "weather_forecast": "tool",
    "equipment_status": "tool",
    "irrigation_recommendation": "tool",
    "field_context": "resource",
    "crop_calendar": "prompt",
}


def authorize(actor: str, workspace_id: str) -> dict:
    identity = IDENTITIES.get(actor)
    if not identity or workspace_id not in identity["workspaces"]:
        raise AppError("permission_denied", "This identity is not authorized for the selected farm workspace.", 403)
    return identity


def get_field(field_id: str, workspace_id: str) -> dict:
    field = FIELDS.get(field_id)
    if not field:
        raise AppError("not_found", "Field is not in the synthetic catalogue.", 404)
    if field["workspace_id"] != workspace_id:
        raise AppError("permission_denied", "This field belongs to another workspace.", 403)
    return field


def source(label: str, uri: str) -> dict:
    return {"provider": "farm-operations", "label": label, "uri": uri,
            "updated_at": FIXTURE_UPDATED_AT, "classification": "synthetic"}


def field_conditions(field_id: str, workspace_id: str) -> dict:
    field = get_field(field_id, workspace_id)
    return {
        "field_id": field_id,
        "soil_moisture_percent": field["soil_moisture_percent"],
        "moisture_target_percent": field["moisture_target_percent"],
        "ph": field["ph"], "sensor_id": field["sensor_id"],
        "source": source("Synthetic soil sensor reading", f"farm://{workspace_id}/fields/{field_id}/soil"),
    }


def weather_forecast(field_id: str, workspace_id: str) -> dict:
    get_field(field_id, workspace_id)
    return {**FORECASTS[field_id],
            "source": source("Synthetic local weather forecast", f"farm://{workspace_id}/fields/{field_id}/forecast")}


def equipment_status(field_id: str, workspace_id: str) -> dict:
    field = get_field(field_id, workspace_id)
    item = EQUIPMENT[field["equipment_id"]]
    return {**item,
            "source": source("Synthetic equipment registry", f"farm://{workspace_id}/equipment/{item['id']}")}


def irrigation_recommendation(field_id: str, workspace_id: str) -> dict:
    field = get_field(field_id, workspace_id)
    weather = FORECASTS[field_id]
    equipment = EQUIPMENT[field["equipment_id"]]
    gap = max(0.0, field["moisture_target_percent"] - field["soil_moisture_percent"])
    reasons = [f"Soil moisture is {field['soil_moisture_percent']:.0f}% against a synthetic review threshold of {field['moisture_target_percent']:.0f}%."]
    if weather["rainfall_next_24h_mm"] >= 8:
        priority = "monitor"
        advice = "Review the forecast before scheduling any irrigation; expected rainfall may address the moisture gap."
        reasons.append(f"The synthetic forecast expects {weather['rainfall_next_24h_mm']:.1f} mm of rain in 24 hours.")
    elif gap >= 10 and equipment["status"] == "available":
        priority = "timely-review"
        advice = "Ask the farm operator to review an irrigation plan soon; this system does not control equipment."
        reasons.append("Registered equipment is marked available, but its status is not a safety inspection.")
    elif gap > 0:
        priority = "review"
        advice = "Review soil and local conditions with an agronomist before changing the irrigation schedule."
    else:
        priority = "monitor"
        advice = "Continue monitoring; the synthetic soil reading is at or above the review threshold."
    if equipment["status"] != "available":
        reasons.append("Equipment needs maintenance review; do not infer that it is safe to operate.")
        priority = "monitor"
    return {
        "field_id": field_id, "priority": priority, "recommendation": advice,
        "moisture_gap_percentage_points": round(gap, 1), "rationale": reasons,
        "disclaimer": "Synthetic educational guidance, not an agronomic prescription. No equipment command is sent.",
        "source": source("Bounded irrigation review rule v1", f"farm://{workspace_id}/rules/irrigation-review-v1"),
    }


def field_context(field_id: str, workspace_id: str) -> dict:
    field = get_field(field_id, workspace_id)
    return {
        "field": {key: field[key] for key in ("id", "name", "workspace_id", "crop", "crop_cycle_id", "area_hectares")},
        "soil": field_conditions(field_id, workspace_id),
        "weather": weather_forecast(field_id, workspace_id),
        "equipment": equipment_status(field_id, workspace_id),
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": source("Synthetic field context bundle", f"farm://{workspace_id}/fields/{field_id}/context"),
    }


def as_field(field_id: str, workspace_id: str) -> FarmField:
    field = get_field(field_id, workspace_id)
    return FarmField.model_validate({key: field[key] for key in FarmField.model_fields})


class FarmDomain:
    def __init__(self, store, actor: str, workspace_id: str, trace: str):
        authorize(actor, workspace_id)
        self.store = store
        self.actor = actor
        self.workspace_id = workspace_id
        self.trace = trace

    def catalogue(self) -> dict:
        self.store.guard(self.actor, self.workspace_id, "farm_catalogue")
        return {
            "workspace": WORKSPACES[self.workspace_id],
            "fields": [{key: value[key] for key in ("id", "name", "crop", "crop_cycle_id", "area_hectares")}
                       for value in FIELDS.values() if value["workspace_id"] == self.workspace_id],
            "source": source("Synthetic farm and field catalogue", f"farm://{self.workspace_id}/catalogue"),
        }

    def field_conditions(self, field_id: str) -> dict:
        return field_conditions(field_id, self.workspace_id)

    def weather_forecast(self, field_id: str) -> dict:
        return weather_forecast(field_id, self.workspace_id)

    def equipment_status(self, field_id: str) -> dict:
        return equipment_status(field_id, self.workspace_id)

    def irrigation_recommendation(self, field_id: str) -> dict:
        return irrigation_recommendation(field_id, self.workspace_id)

    def field_context(self, field_id: str) -> dict:
        return field_context(field_id, self.workspace_id)