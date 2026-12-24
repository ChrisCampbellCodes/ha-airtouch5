"""Binary sensors for AirTouch 5 zones and air conditioners."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, override

from airtouch5py.airtouch5_simple_client import Airtouch5SimpleClient
from airtouch5py.packets.ac_ability import AcAbility
from airtouch5py.packets.ac_status import AcStatus
from airtouch5py.packets.zone_name import ZoneName
from airtouch5py.packets.zone_status import ZoneStatusZone

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import Airtouch5ConfigEntry
from .const import DOMAIN
from .entity import Airtouch5Entity


@dataclass(frozen=True, kw_only=True)
class Airtouch5ZoneBinarySensorDescription(BinarySensorEntityDescription):
    """Describes a binary sensor read from a zone's status."""

    is_on: Callable[[ZoneStatusZone], bool]
    needs_temperature_sensor: bool = False


ZONE_SENSORS = (
    Airtouch5ZoneBinarySensorDescription(
        key="spill",
        translation_key="spill",
        is_on=lambda status: status.spill_active,
    ),
    Airtouch5ZoneBinarySensorDescription(
        key="battery",
        device_class=BinarySensorDeviceClass.BATTERY,
        entity_category=EntityCategory.DIAGNOSTIC,
        is_on=lambda status: status.is_low_battery,
        needs_temperature_sensor=True,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: Airtouch5ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Airtouch 5 binary sensors."""
    client = config_entry.runtime_data

    entities: list[BinarySensorEntity] = [
        Airtouch5ZoneBinarySensor(client, zone, description)
        for zone in client.zones
        for description in ZONE_SENSORS
        if not description.needs_temperature_sensor
        or client.latest_zone_status[zone.zone_number].has_sensor
    ]
    entities.extend(Airtouch5AcProblem(client, ac) for ac in client.ac)

    async_add_entities(entities)


class Airtouch5ZoneBinarySensor(BinarySensorEntity, Airtouch5Entity):
    """A binary sensor read from a zone's status."""

    entity_description: Airtouch5ZoneBinarySensorDescription

    def __init__(
        self,
        client: Airtouch5SimpleClient,
        zone_name: ZoneName,
        description: Airtouch5ZoneBinarySensorDescription,
    ) -> None:
        """Initialise the zone binary sensor."""
        super().__init__(client)
        self.entity_description = description
        self._zone_name = zone_name

        self._attr_unique_id = f"zone_{zone_name.zone_number}_{description.key}"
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
        self._attr_is_on = self.entity_description.is_on(
            data[self._zone_name.zone_number]
        )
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


class Airtouch5AcProblem(BinarySensorEntity, Airtouch5Entity):
    """Whether the air conditioner is reporting an error code."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, client: Airtouch5SimpleClient, ability: AcAbility) -> None:
        """Initialise the AC problem sensor."""
        super().__init__(client)
        self._ability = ability

        self._attr_unique_id = f"ac_{ability.ac_number}_problem"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"ac_{ability.ac_number}")},
            name=f"AC {ability.ac_number}",
            manufacturer="Polyaire",
            model="AirTouch 5",
        )
        self._attr_extra_state_attributes: dict[str, Any] = {}

    @callback
    def _async_update_attrs(self, data: dict[int, AcStatus]) -> None:
        if self._ability.ac_number not in data:
            return
        error_code = data[self._ability.ac_number].error_code
        self._attr_is_on = error_code != 0
        self._attr_extra_state_attributes = {"error_code": error_code}
        self.async_write_ha_state()

    @override
    async def async_added_to_hass(self) -> None:
        """Add data updated listener after this object has been initialized."""
        await super().async_added_to_hass()
        self._client.ac_status_callbacks.append(self._async_update_attrs)
        self._async_update_attrs(self._client.latest_ac_status)

    @override
    async def async_will_remove_from_hass(self) -> None:
        """Remove data updated listener when entity is removed from homeassistant."""
        await super().async_will_remove_from_hass()
        self._client.ac_status_callbacks.remove(self._async_update_attrs)
