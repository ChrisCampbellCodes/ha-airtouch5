# AirTouch 5 with spill sensors

A copy of Home Assistant's built in [AirTouch 5](https://www.home-assistant.io/integrations/airtouch5) integration with a few extra sensors.

The AirTouch opens a spill zone by itself when too few dampers are open for the fan. The built in integration only reports the opening each zone is set to, so a zone can show 0% while air is coming out of it. This version shows when that is happening, and adds two fault sensors.

| Entity | Example | Meaning |
|---|---|---|
| `binary_sensor.<zone>_spill` | `binary_sensor.living_spill` | on while the AirTouch has forced the zone open for spill |
| `sensor.<ac>_spill_percentage` | `sensor.ac_1_spill_percentage` | estimate of how far the spill zone is open, 0 when nothing is spilling |
| `binary_sensor.<zone>_battery` | `binary_sensor.master_battery` | on when the zone's temperature sensor battery is low (zones with a sensor only) |
| `binary_sensor.<ac>_problem` | `binary_sensor.ac_1_problem` | on while the air conditioner reports an error, with the code in the `error_code` attribute |

The spill percentage is worked out, since the console does not report it. While the air conditioner runs, the AirTouch keeps the dampers of the zones that are on adding up to at least one fully open damper, so the spill is whatever is missing from 100%. That holds for systems with one spill zone. With more than one spill zone the estimate reads low.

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
