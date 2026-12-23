"""Fixtures for the AirTouch 5 tests."""

from collections.abc import Generator
from unittest.mock import AsyncMock, patch

from airtouch5py.packets.zone_name import ZoneName
from airtouch5py.packets.zone_status import (
    ControlMethod,
    ZonePowerState,
    ZoneStatusZone,
)
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.airtouch5.const import DOMAIN
from homeassistant.const import CONF_HOST


def zone_status(zone_number: int, *, spill_active: bool) -> ZoneStatusZone:
    """Build a zone status with the given spill state."""
    return ZoneStatusZone(
        zone_power_state=ZonePowerState.ON,
        zone_number=zone_number,
        control_method=ControlMethod.TEMPERATURE_CONTROL,
        open_percentage=0.0,
        set_point=23,
        has_sensor=True,
        temperature=22,
        spill_active=spill_active,
        is_low_battery=False,
    )


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load the integration from custom_components."""


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Mock the config entry."""
    return MockConfigEntry(
        domain=DOMAIN, unique_id="1.1.1.1", data={CONF_HOST: "1.1.1.1"}
    )


@pytest.fixture
def mock_airtouch5_client() -> Generator[AsyncMock]:
    """Mock an AirTouch 5 client with two zones, neither spilling."""
    with patch(
        "custom_components.airtouch5.Airtouch5SimpleClient", autospec=True
    ) as mock_client:
        client = mock_client.return_value
        client.zones = [ZoneName(1, "Zone 1"), ZoneName(2, "Zone 2")]
        client.latest_zone_status = {
            1: zone_status(1, spill_active=False),
            2: zone_status(2, spill_active=False),
        }
        client.connection_state_callbacks = []
        client.zone_status_callbacks = []
        client.ac_status_callbacks = []
        client.data_packet_callbacks = []
        yield client
