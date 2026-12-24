"""Fixtures for the AirTouch 5 tests."""

from collections.abc import Generator
from unittest.mock import AsyncMock, patch

from airtouch5py.packets.ac_ability import AcAbility
from airtouch5py.packets.ac_status import AcFanSpeed, AcMode, AcPowerState, AcStatus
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


def zone_status(
    zone_number: int,
    *,
    spill_active: bool = False,
    is_low_battery: bool = False,
    has_sensor: bool = True,
    open_percentage: float = 0.0,
    power: ZonePowerState = ZonePowerState.ON,
) -> ZoneStatusZone:
    """Build a zone status."""
    return ZoneStatusZone(
        zone_power_state=power,
        zone_number=zone_number,
        control_method=ControlMethod.TEMPERATURE_CONTROL,
        open_percentage=open_percentage,
        set_point=23,
        has_sensor=has_sensor,
        temperature=22,
        spill_active=spill_active,
        is_low_battery=is_low_battery,
    )


def ac_status(*, spill_active: bool = False, error_code: int = 0) -> AcStatus:
    """Build the status of AC 1."""
    return AcStatus(
        ac_power_state=AcPowerState.ON,
        ac_number=1,
        ac_mode=AcMode.COOL,
        ac_fan_speed=AcFanSpeed.LOW,
        ac_setpoint=23,
        turbo_active=False,
        bypass_active=False,
        spill_active=spill_active,
        timer_set=False,
        temperature=24,
        error_code=error_code,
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
    """Mock an AirTouch 5 client with one AC and two zones, nothing spilling.

    Zone 1 has a temperature sensor and zone 2 does not.
    """
    with patch(
        "custom_components.airtouch5.Airtouch5SimpleClient", autospec=True
    ) as mock_client:
        client = mock_client.return_value
        client.ac = [
            AcAbility(
                ac_number=1,
                ac_name="AC 1",
                start_zone_number=1,
                zone_count=2,
                supports_mode_cool=True,
                supports_mode_fan=True,
                supports_mode_dry=True,
                supports_mode_heat=True,
                supports_mode_auto=True,
                supports_fan_speed_intelligent_auto=True,
                supports_fan_speed_turbo=True,
                supports_fan_speed_powerful=True,
                supports_fan_speed_high=True,
                supports_fan_speed_medium=True,
                supports_fan_speed_low=True,
                supports_fan_speed_quiet=True,
                supports_fan_speed_auto=True,
                min_cool_set_point=15,
                max_cool_set_point=25,
                min_heat_set_point=20,
                max_heat_set_point=30,
            )
        ]
        client.latest_ac_status = {1: ac_status()}
        client.zones = [ZoneName(1, "Zone 1"), ZoneName(2, "Zone 2")]
        client.latest_zone_status = {
            1: zone_status(1),
            2: zone_status(2, has_sensor=False),
        }
        client.connection_state_callbacks = []
        client.zone_status_callbacks = []
        client.ac_status_callbacks = []
        client.data_packet_callbacks = []
        yield client


def push_zone_status(client: AsyncMock, *zones: ZoneStatusZone) -> None:
    """Deliver a zone status update the way the real client does."""
    client.latest_zone_status = {
        **client.latest_zone_status,
        **{zone.zone_number: zone for zone in zones},
    }
    for callback in list(client.zone_status_callbacks):
        callback(client.latest_zone_status)


def push_ac_status(client: AsyncMock, status: AcStatus) -> None:
    """Deliver an AC status update the way the real client does."""
    client.latest_ac_status = {status.ac_number: status}
    for callback in list(client.ac_status_callbacks):
        callback(client.latest_ac_status)
