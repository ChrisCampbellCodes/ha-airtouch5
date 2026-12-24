"""Sensors for AirTouch 5 air conditioners."""

from typing import override

from airtouch5py.airtouch5_simple_client import Airtouch5SimpleClient
from airtouch5py.packets.ac_ability import AcAbility
from airtouch5py.packets.zone_status import ZonePowerState

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE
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
    """Set up the Airtouch 5 sensors."""
    client = config_entry.runtime_data

    async_add_entities(Airtouch5AcSpillPercentage(client, ac) for ac in client.ac)


class Airtouch5AcSpillPercentage(SensorEntity, Airtouch5Entity):
    """Estimate of how far the AirTouch has opened the spill zone.

    The console reports that a zone is spilling but not by how much. While the
    air conditioner runs it keeps the dampers of the zones that are on adding
    up to at least one fully open damper, so the spill is whatever is missing
    from 100%. Systems with more than one spill zone keep more than that open,
    and this estimate reads low for them.
    """

    _attr_translation_key = "spill_percentage"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, client: Airtouch5SimpleClient, ability: AcAbility) -> None:
        """Initialise the spill percentage sensor."""
        super().__init__(client)
        self._ability = ability
        self._zone_numbers = range(
            ability.start_zone_number, ability.start_zone_number + ability.zone_count
        )

        self._attr_unique_id = f"ac_{ability.ac_number}_spill_percentage"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"ac_{ability.ac_number}")},
            name=f"AC {ability.ac_number}",
            manufacturer="Polyaire",
            model="AirTouch 5",
        )

    @callback
    def _async_update_attrs(self, _data: object = None) -> None:
        zones = [
            status
            for number, status in self._client.latest_zone_status.items()
            if number in self._zone_numbers
        ]
        ac = self._client.latest_ac_status.get(self._ability.ac_number)
        spilling = (ac is not None and ac.spill_active) or any(
            zone.spill_active for zone in zones
        )
        if spilling:
            open_dampers = sum(
                zone.open_percentage
                for zone in zones
                if zone.zone_power_state is not ZonePowerState.OFF
            )
            self._attr_native_value = max(0, round((1 - open_dampers) * 100))
        else:
            self._attr_native_value = 0
        self.async_write_ha_state()

    @override
    async def async_added_to_hass(self) -> None:
        """Add data updated listeners after this object has been initialized."""
        await super().async_added_to_hass()
        self._client.ac_status_callbacks.append(self._async_update_attrs)
        self._client.zone_status_callbacks.append(self._async_update_attrs)
        self._async_update_attrs()

    @override
    async def async_will_remove_from_hass(self) -> None:
        """Remove data updated listeners when entity is removed from homeassistant."""
        await super().async_will_remove_from_hass()
        self._client.ac_status_callbacks.remove(self._async_update_attrs)
        self._client.zone_status_callbacks.remove(self._async_update_attrs)
