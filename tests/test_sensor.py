"""Tests for the AirTouch 5 spill percentage sensor."""

from unittest.mock import AsyncMock, patch

from airtouch5py.packets.zone_status import ZonePowerState
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .conftest import ac_status, push_ac_status, push_zone_status, zone_status

SPILL_PERCENTAGE = "sensor.ac_1_spill_percentage"


async def setup_integration(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Set up the integration with only the sensor platform."""
    entry.add_to_hass(hass)
    with patch("custom_components.airtouch5.PLATFORMS", [Platform.SENSOR]):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()


async def test_zero_when_nothing_is_spilling(
    hass: HomeAssistant,
    mock_airtouch5_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Closed dampers alone do not count as spill."""
    await setup_integration(hass, mock_config_entry)

    assert hass.states.get(SPILL_PERCENTAGE).state == "0"


async def test_spill_is_what_is_missing_from_one_open_damper(
    hass: HomeAssistant,
    mock_airtouch5_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """With zone 2 open 20% and zone 1 spilling, the spill is 80%."""
    await setup_integration(hass, mock_config_entry)

    push_zone_status(
        mock_airtouch5_client,
        zone_status(1, spill_active=True),
        zone_status(2, open_percentage=0.2),
    )
    await hass.async_block_till_done()

    assert hass.states.get(SPILL_PERCENTAGE).state == "80"


async def test_zones_that_are_off_do_not_count_as_open(
    hass: HomeAssistant,
    mock_airtouch5_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """A zone that is off keeps its set opening but its damper is shut."""
    await setup_integration(hass, mock_config_entry)

    push_zone_status(
        mock_airtouch5_client,
        zone_status(1, spill_active=True),
        zone_status(2, open_percentage=0.65, power=ZonePowerState.OFF),
    )
    await hass.async_block_till_done()

    assert hass.states.get(SPILL_PERCENTAGE).state == "100"


async def test_ac_spill_flag_alone_counts_as_spilling(
    hass: HomeAssistant,
    mock_airtouch5_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The AC level spill flag is enough, and the value never goes below 0."""
    await setup_integration(hass, mock_config_entry)

    push_ac_status(mock_airtouch5_client, ac_status(spill_active=True))
    await hass.async_block_till_done()
    assert hass.states.get(SPILL_PERCENTAGE).state == "100"

    push_zone_status(
        mock_airtouch5_client,
        zone_status(1, open_percentage=0.7),
        zone_status(2, open_percentage=0.7),
    )
    await hass.async_block_till_done()
    assert hass.states.get(SPILL_PERCENTAGE).state == "0"


async def test_removed_sensor_stops_listening(
    hass: HomeAssistant,
    mock_airtouch5_client: AsyncMock,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Removing the sensor takes its listeners off the client."""
    await setup_integration(hass, mock_config_entry)

    entity_registry.async_remove(SPILL_PERCENTAGE)
    await hass.async_block_till_done()

    assert mock_airtouch5_client.zone_status_callbacks == []
    assert mock_airtouch5_client.ac_status_callbacks == []
