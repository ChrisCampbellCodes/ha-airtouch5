"""Spill sensors for AirTouch 5 zones."""

from typing import override

from airtouch5py.airtouch5_simple_client import Airtouch5SimpleClient
from airtouch5py.packets.zone_name import ZoneName
from airtouch5py.packets.zone_status import ZoneStatusZone

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import Airtouch5ConfigEntry
from .const import DOMAIN
from .entity import Airtouch5Entity


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: Airtouch5ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Airtouch 5 spill sensors."""
    client = config_entry.runtime_data

    async_add_entities(Airtouch5ZoneSpill(client, zone) for zone in client.zones)


class Airtouch5ZoneSpill(BinarySensorEntity, Airtouch5Entity):
    """Whether the AirTouch has forced the zone open for spill."""

    _attr_translation_key = "spill"

    def __init__(self, client: Airtouch5SimpleClient, zone_name: ZoneName) -> None:
        """Initialise the spill sensor."""
        super().__init__(client)
        self._zone_name = zone_name

        self._attr_unique_id = f"zone_{zone_name.zone_number}_spill"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"zone_{zone_name.zone_number}")},
            name=zone_name.zone_name,
            manufacturer="Polyaire",
            model="AirTouch 5",
        )

    @callback
    def _async_update_attrs(self, data: dict[int, ZoneStatusZone]) -> None:
        if self._zone_name.zone_number not in data:
            return
        self._attr_is_on = data[self._zone_name.zone_number].spill_active
        self.async_write_ha_state()

    @override
    async def async_added_to_hass(self) -> None:
        """Add data updated listener after this object has been initialized."""
        await super().async_added_to_hass()
        self._client.zone_status_callbacks.append(self._async_update_attrs)
        self._async_update_attrs(self._client.latest_zone_status)

    @override
    async def async_will_remove_from_hass(self) -> None:
        """Remove data updated listener when entity is removed from homeassistant."""
        await super().async_will_remove_from_hass()
        self._client.zone_status_callbacks.remove(self._async_update_attrs)
