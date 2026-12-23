"""Tests for the AirTouch 5 spill sensors."""

from unittest.mock import AsyncMock, patch

from airtouch5py.airtouch5_client import Airtouch5ConnectionStateChange
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .conftest import zone_status

ZONE_1 = "binary_sensor.zone_1_spill"
ZONE_2 = "binary_sensor.zone_2_spill"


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

    assert hass.states.get(ZONE_1).state == STATE_OFF
    assert hass.states.get(ZONE_2).state == STATE_ON
    assert hass.states.get(ZONE_1).name == "Zone 1 Spill"
    assert entity_registry.async_get(ZONE_1).unique_id == "zone_1_spill"


async def test_spill_follows_zone_status_updates(
    hass: HomeAssistant,
    mock_airtouch5_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """A zone status update changes only the zones it mentions."""
    await setup_integration(hass, mock_config_entry)

    def push(spill_active: bool) -> None:
        for callback in mock_airtouch5_client.zone_status_callbacks:
            callback({1: zone_status(1, spill_active=spill_active)})

    push(True)
    await hass.async_block_till_done()
    assert hass.states.get(ZONE_1).state == STATE_ON
    assert hass.states.get(ZONE_2).state == STATE_OFF

    push(False)
    await hass.async_block_till_done()
    assert hass.states.get(ZONE_1).state == STATE_OFF


async def test_unavailable_while_disconnected(
    hass: HomeAssistant,
    mock_airtouch5_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The sensor is unavailable while the console connection is down."""
    await setup_integration(hass, mock_config_entry)

    for callback in mock_airtouch5_client.connection_state_callbacks:
        callback(Airtouch5ConnectionStateChange.DISCONNECTED)
    await hass.async_block_till_done()

    assert hass.states.get(ZONE_1).state == STATE_UNAVAILABLE


async def test_removed_sensor_stops_listening(
    hass: HomeAssistant,
    mock_airtouch5_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Removing a spill sensor takes its listeners off the client."""
    await setup_integration(hass, mock_config_entry)
    assert len(mock_airtouch5_client.zone_status_callbacks) == 2
    assert len(mock_airtouch5_client.connection_state_callbacks) == 2

    entity_registry.async_remove(ZONE_1)
    entity_registry.async_remove(ZONE_2)
    await hass.async_block_till_done()

    assert mock_airtouch5_client.zone_status_callbacks == []
    assert mock_airtouch5_client.connection_state_callbacks == []
