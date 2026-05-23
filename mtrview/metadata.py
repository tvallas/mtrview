from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml

from mtrview.models import ReadingView

LOGGER = logging.getLogger(__name__)


def configured_sensor_readings(path: str) -> list[ReadingView]:
    metadata_path = Path(path)
    if not metadata_path.exists():
        return []

    try:
        data = yaml.safe_load(metadata_path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        LOGGER.exception("Failed to load sensor metadata from %s", metadata_path)
        return []

    raw_sensors = data.get("sensors") if isinstance(data, dict) else data
    if not isinstance(raw_sensors, list):
        LOGGER.warning(
            "Sensor metadata in %s must be a list or contain a sensors list",
            metadata_path,
        )
        return []

    readings: list[ReadingView] = []
    for raw_sensor in raw_sensors:
        if not isinstance(raw_sensor, dict):
            LOGGER.warning("Skipping malformed sensor metadata entry in %s", metadata_path)
            continue
        reading = _configured_sensor_reading(raw_sensor)
        if reading is not None:
            readings.append(reading)
    return readings


def _configured_sensor_reading(raw: dict[str, Any]) -> ReadingView | None:
    transmitter_id = _clean(raw.get("transmitter_id") or raw.get("id"), "")
    if not transmitter_id:
        LOGGER.warning("Skipping configured sensor without transmitter_id")
        return None

    receiver = _clean(raw.get("receiver"), "configured")
    location = _clean(raw.get("location"), "Unknown location")
    zone = _clean(raw.get("zone"), "Unknown zone")
    quantity = _clean(raw.get("quantity"), "Unknown measurement")
    description = _clean(raw.get("description"), "")
    unit = _clean(raw.get("unit"), "")
    display_name = _display_name(location, quantity, description, transmitter_id)
    sort_key = "|".join(
        [
            "0",
            zone.casefold(),
            location.casefold(),
            quantity.casefold(),
            transmitter_id,
        ]
    )

    return ReadingView(
        receiver=receiver,
        transmitter_id=transmitter_id,
        display_name=display_name,
        location=location,
        zone=zone,
        quantity=quantity,
        description=description,
        value=None,
        unit=unit,
        measured_at=None,
        updated_at=None,
        status="missing",
        status_code=None,
        battery=None,
        age_seconds=None,
        problem=True,
        status_label="missing",
        sort_key=sort_key,
    )


def _display_name(location: str, quantity: str, description: str, transmitter_id: str) -> str:
    if location != "Unknown location" and quantity != "Unknown measurement":
        return f"{location} {quantity}"
    if description:
        return description
    if location != "Unknown location":
        return location
    if quantity != "Unknown measurement":
        return quantity
    return f"Transmitter {transmitter_id}"


def _clean(value: Any, default: str) -> str:
    if value is None:
        return default
    text = str(value).strip()
    return text or default
