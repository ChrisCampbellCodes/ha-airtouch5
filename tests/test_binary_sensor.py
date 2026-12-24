"""Tests for the AirTouch 5 binary sensors."""

from unittest.mock import AsyncMock, patch

from airtouch5py.airtouch5_client import Airtouch5ConnectionStateChange
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .conftest import ac_status, push_ac_status, push_zone_status, zone_status

ZONE_1_SPILL = "binary_sensor.zone_1_spill"
ZONE_2_SPILL = "binary_sensor.zone_2_spill"
ZONE_1_BATTERY = "binary_sensor.zone_1_battery"
ZONE_2_BATTERY = "binary_sensor.zone_2_battery"
AC_PROBLEM = "binary_sensor.ac_1_problem"


async def setup_integration(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Set up the integration with only the binary sensor platform."""
    entry.add_to_hass(hass)
    with patch("custom_components.airtouch5.PLATFORMS", [Platform.BINARY_SENSOR]):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()


async def test_one_spill_sensor_per_zone(
    hass: HomeAssistant,
    mock_airtouch5_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Each zone gets a spill sensor that starts from the latest zone status."""
    mock_airtouch5_client.latest_zone_status[2] = zone_status(2, spill_active=True)

    await setup_integration(hass, mock_config_entry)

    assert hass.states.get(ZONE_1_SPILL).state == STATE_OFF
    assert hass.states.get(ZONE_2_SPILL).state == STATE_ON
    assert hass.states.get(ZONE_1_SPILL).name == "Zone 1 Spill"
    assert entity_registry.async_get(ZONE_1_SPILL).unique_id == "zone_1_spill"


async def test_spill_follows_zone_status_updates(
    hass: HomeAssistant,
    mock_airtouch5_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """A zone status update changes only the zones it mentions."""
    await setup_integration(hass, mock_config_entry)

    push_zone_status(mock_airtouch5_client, zone_status(1, spill_active=True))
    await hass.async_block_till_done()
    assert hass.states.get(ZONE_1_SPILL).state == STATE_ON
    assert hass.states.get(ZONE_2_SPILL).state == STATE_OFF

    push_zone_status(mock_airtouch5_client, zone_status(1, spill_active=False))
    await hass.async_block_till_done()
    assert hass.states.get(ZONE_1_SPILL).state == STATE_OFF


async def test_battery_sensor_only_for_zones_with_a_temperature_sensor(
    hass: HomeAssistant,
    mock_airtouch5_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The battery sensor turns on when the zone's sensor battery is low."""
    await setup_integration(hass, mock_config_entry)

    assert hass.states.get(ZONE_1_BATTERY).state == STATE_OFF
    assert hass.states.get(ZONE_2_BATTERY) is None

    push_zone_status(mock_airtouch5_client, zone_status(1, is_low_battery=True))
    await hass.async_block_till_done()
    assert hass.states.get(ZONE_1_BATTERY).state == STATE_ON
    assert hass.states.get(ZONE_1_SPILL).state == STATE_OFF


async def test_ac_problem_follows_error_code(
    hass: HomeAssistant,
    mock_airtouch5_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The AC problem sensor is on while the AC reports an error code."""
    await setup_integration(hass, mock_config_entry)

    state = hass.states.get(AC_PROBLEM)
    assert state.state == STATE_OFF
    assert state.attributes["error_code"] == 0

    push_ac_status(mock_airtouch5_client, ac_status(error_code=42))
    await hass.async_block_till_done()
    state = hass.states.get(AC_PROBLEM)
    assert state.state == STATE_ON
    assert state.attributes["error_code"] == 42


async def test_unavailable_while_disconnected(
    hass: HomeAssistant,
    mock_airtouch5_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The sensors are unavailable while the console connection is down."""
    await setup_integration(hass, mock_config_entry)

    for callback in mock_airtouch5_client.connection_state_callbacks:
        callback(Airtouch5ConnectionStateChange.DISCONNECTED)
    await hass.async_block_till_done()

    assert hass.states.get(ZONE_1_SPILL).state == STATE_UNAVAILABLE
    assert hass.states.get(AC_PROBLEM).state == STATE_UNAVAILABLE


async def test_removed_sensors_stop_listening(
    hass: HomeAssistant,
    mock_airtouch5_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Removing the sensors takes their listeners off the client."""
    await setup_integration(hass, mock_config_entry)
    assert len(mock_airtouch5_client.zone_status_callbacks) == 3
    assert len(mock_airtouch5_client.ac_status_callbacks) == 1

    for entity_id in (ZONE_1_SPILL, ZONE_2_SPILL, ZONE_1_BATTERY, AC_PROBLEM):
        entity_registry.async_remove(entity_id)
    await hass.async_block_till_done()

    assert mock_airtouch5_client.zone_status_callbacks == []
    assert mock_airtouch5_client.ac_status_callbacks == []
    assert mock_airtouch5_client.connection_state_callbacks == []
