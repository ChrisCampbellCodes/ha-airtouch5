# AirTouch 5 with spill sensors

A copy of Home Assistant's built in [AirTouch 5](https://www.home-assistant.io/integrations/airtouch5) integration with one addition: a spill sensor for each zone.

The AirTouch opens a spill zone by itself when too few dampers are open for the fan. The built in integration only reports the opening each zone is set to, so a zone can show 0% while air is coming out of it. This version adds a `binary_sensor` per zone that is on while the AirTouch is spilling into that zone.

| Entity | Example | Meaning |
|---|---|---|
| `binary_sensor.<zone>_spill` | `binary_sensor.living_spill` | on while the AirTouch has forced the zone open for spill |

Everything else behaves the same as the built in integration, and existing AirTouch 5 entities, devices and settings are kept.

## Install

1. In Home Assistant, open **Settings > Marketplace** (HACS on older versions).
2. Choose **Add from link** (custom repository) and enter `https://github.com/ChrisCampbellCodes/ha-airtouch5`, type Integration.
3. Download **AirTouch 5 with spill sensors**.
4. Restart Home Assistant.

It uses the same `airtouch5` domain as the built in integration, so it takes over from it after the restart. Removing it and restarting goes back to the built in one.

## Upstream

Based on `homeassistant/components/airtouch5` from Home Assistant 2026.12.2 ([9bb855bb](https://github.com/home-assistant/core/tree/9bb855bb1b7c3ac0427c71e3f6a77af9b6a27dcd/homeassistant/components/airtouch5)). Because it replaces the built in integration, it does not pick up later Home Assistant changes to it until they are copied across here.

Licensed under Apache 2.0, the same as Home Assistant.

## Tests

```
uv venv && uv pip install pytest-homeassistant-custom-component
uv run pytest
```
