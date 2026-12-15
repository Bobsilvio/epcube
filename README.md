# EP Cube for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5?style=flat-square&logo=homeassistantcommunitystore&logoColor=white)](https://hacs.xyz/)
[![Release](https://img.shields.io/github/v/release/Bobsilvio/epcube?style=flat-square)](https://github.com/Bobsilvio/epcube/releases)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.8%2B-18BCF2?style=flat-square&logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![Issues](https://img.shields.io/github/issues/Bobsilvio/epcube?style=flat-square)](https://github.com/Bobsilvio/epcube/issues)

🇮🇹 [Versione italiana](README_IT.md)

Brings your **EP Cube** storage system (Canadian Solar) into Home Assistant: battery, solar, grid and house consumption, with the same controls as the official app. It uses the app's cloud, so nothing is installed on the gateway.

---

## Contents

1. [Features](#features)
2. [Requirements](#requirements)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Controls](#controls)
6. [Time of use (tariff windows)](#time-of-use-tariff-windows)
7. [Dynamic tariff](#dynamic-tariff)
8. [Battery override](#battery-override)
9. [Firmware update](#firmware-update)
10. [Energy dashboard](#energy-dashboard)
11. [Actions and automations](#actions-and-automations)
12. [Sensors](#sensors)
13. [Compatibility](#compatibility)
14. [Troubleshooting](#troubleshooting)
15. [Support the project](#support-the-project)

---

## Features

| | |
|---|---|
| 📊 **Live data** | Solar, grid, battery and house power, SoC, grid presence, every 5 s |
| 🔋 **Measured battery energy** | Charge and discharge today and in total, ready for the Energy dashboard |
| 🎛️ **App settings** | Operating mode, reserves, grid charging, winter mode, weather watch, indicator light… |
| 🕒 **Time of use** | Weekday windows as plain text (`08:00-13:00, 20:00-23:00`) plus one price per band; weekend and DST via action |
| ⚡ **Battery override** | Force charge, force discharge or hold for a while, with automatic restore |
| 💶 **Dynamic tariff** | Buy and sell target prices (accounts that have it) |
| 🛰️ **Firmware** | See and install updates from Home Assistant, with safety checks |
| 🩺 **Diagnostics** | Warnings, faults, outages, Wi-Fi, weather, downloadable diagnostics file |
| 🌍 **Regions** | EU (UK included), US, JP · English and Italian |

---

## Requirements

- Home Assistant **2024.8** or later
- An **EP Cube app account** with the system already set up in the app
- Your account's **region**: EU (Europe and UK), US or JP. An account lives in one region only

---

## Installation

**HACS (recommended)**

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bobsilvio&repository=epcube&category=integration)

1. HACS → custom repositories → `https://github.com/Bobsilvio/epcube` (type *Integration*)
2. Install **EPCube** and restart Home Assistant

**Manual**: copy `custom_components/epcube` into your `config/custom_components` folder and restart.

---

## Configuration

1. **Settings → Devices & services → Add integration → EP Cube**
2. Choose **Email and password** (recommended), pick the region and enter the app credentials

Home Assistant signs in by itself and renews the token when it expires. *Paste a token* is still available, but a pasted token is not renewed: when it expires, Home Assistant asks for email and password.

**Options** (**⋮ → Options**): read interval (default 5 s), credentials, and the yearly / monthly / total counters (off by default).

| Data | Refresh |
|---|---|
| Power, SoC, grid presence, today's energy, mode, reserves, tariff windows | every 5 s (or your interval) |
| Battery charge / discharge | every 10 min |
| Firmware, warnings, faults, outages, weather, Wi-Fi | every 15 min, or now with **Check for updates** |

---

## Controls

On the device page (**Settings → Devices & services → EP Cube**, *Configuration* section). Settings your system does not have are not created or show as unavailable, as in the app.

| Entity | What it does |
|---|---|
| **Operating mode** | Self-consumption · Time of use · Backup · Dynamic tariff (if your account has it) |
| **Self-consumption reserve SoC** / **Backup reserve SoC** | Minimum battery level in each mode |
| **Reserve SoC (active mode)** | The reserve of whichever mode is active |
| **Allow charging via grid** | Battery may charge from the grid (Time of use, Backup) |
| **Peak-rate / Mid-rate / Off-peak hours** and **… price** | [Time of use](#time-of-use-tariff-windows) windows |
| **Dynamic tariff target price / target sell price** | [Dynamic tariff](#dynamic-tariff) thresholds |
| **Battery override**, **Override target SoC**, **Override duration** | [Battery override](#battery-override) |
| **Winter mode** + **Winter mode target SoC** | Keeps the battery warm/charged in winter (only where the app offers it) |
| **Sleep mode SoC** | Level at which the system goes to low-power mode |
| **Off-grid notification** + **SoC** | App notification during outages |
| **EV/Large appliance reserve SoC** | Reserve for the EV / large appliance output |
| **Weather watch**, **Indicator light**, **Remote firmware update** | Same switches as the app |
| **Firmware update** | Installed / available firmware, [install](#firmware-update) |
| **Check for updates** | Reads firmware, warnings and outages now |

Every write sends back the full configuration, as the app does, so changing one value never resets the others. If the installer locked a feature, the entity shows an error instead of pretending it worked.

---

## Time of use (tariff windows)

The battery charges when energy is cheap and powers the house when it is expensive.

### From the UI (weekdays)

| Entity | Content |
|---|---|
| **Peak-rate hours**, **Mid-rate hours**, **Off-peak hours** | The windows, e.g. `08:00-13:00, 20:00-23:00` |
| **Peak-rate price**, **Mid-rate price**, **Off-peak price** | Price per kWh, same for every window of that band |

1. Write the hours of each band: up to **3 windows**, comma-separated. Empty box = no windows for that band
2. Set the prices (optional). A price set before any hours is remembered and applied with the first window
3. **Operating mode → Time of use**

Saving windows or prices **never changes the mode**: prepare them and switch when you want. A window ending at midnight can be written `23:00-00:00` (sent as `23:59`, like the app).

### Weekend, daylight saving, active days

Not in the UI: use the `epcube.set_tou_schedule` action. Here each window is `"HH:MM_HH:MM_price"`:

```yaml
action: epcube.set_tou_schedule
data:
  peak_times: ["08:00_13:00_0.31", "20:00_23:00_0.31"]
  off_peak_times: ["00:00_08:00_0.15", "23:00_24:00_0.15"]
  active_week: [1, 2, 3, 4, 5]
  off_peak_times_non_workday: ["00:00_24:00_0.15"]
  active_week_non_workday: [6, 7]
  switch_to_mode: false   # only save, keep the current mode
```

Other fields: `mid_peak_times(_non_workday)`, `daylight_*_times`, `daylight_active_week(_non_workday)`, `daylight_saving_time`, `self_consumption_reserve_soc`, `allow_charging_from_grid`. More examples in [ESEMPI_TOU_SERVICE.md](ESEMPI_TOU_SERVICE.md).

### Forced charge and discharge windows

Firmware V1.3.8 adds two window types to the Time of use plan: **forced charge** (the battery charges, from the grid too, up to a SoC) and **forced discharge** (the battery discharges, to the grid too, down to a SoC). They work only in **Time of use** mode, like in the app.

| Entity | Content |
|---|---|
| **Forced charge hours**, **Forced discharge hours** | Weekday windows, e.g. `02:00-05:00 100% 3kW, 13:00-14:00 80% 2kW`: hours, SoC where the window stops, power |

The power is the battery's **total** output: in a forced discharge the house is supplied first and the rest goes to the grid.

For weekend and DST plans use `epcube.set_tou_schedule` with `forced_charge_times`, `forced_discharge_times` and their `_non_workday` / `daylight_` variants: same format, or `"17:00_18:00_20|2.0"` (SoC|power; the gateway's read-back `"17:00_18:00_0|20|2.0"` works too). Up to **3 windows** per type. Fields you leave out keep their current windows; `[]` clears them. The entities are unavailable on gateways without these windows.

### Reading the schedule

Sensors **Peak / Mid-Peak / Off-Peak Time Schedule**, their *Non-workdays* and *DST* variants, and **TOU active days** show what the cloud really has, including windows set in the app. The raw JSON copies of the new app editor (`weekdaySchedule`…) exist but are disabled by default.

### Good to know

- Writes update both the flat window lists and the **structured plan** that firmware V1.3.x actually applies, keeping the price format the gateway uses
- Writes that don't mention **forced charge/discharge windows** leave them as they are, including the ones set in the app
- **US accounts with seasonal plans** (US app, firmware 4.0.8+ or three-phase): window entities are unavailable, Time of use is configured in the app. EU and JP apps always use windows

---

## Dynamic tariff

For accounts where the EP Cube app offers it (UK and some EU markets).

1. Set the tariff up once in the app
2. Optionally adjust **Dynamic tariff target price** (buy) and **target sell price**
3. **Operating mode → Dynamic tariff**

If the cloud does not report the target price, Home Assistant tries anyway and shows an error only if the server refuses.

---

## Battery override

Forces the battery for a while, e.g. to keep it full before a storm. Works in **Self-consumption** mode.

1. Set **Override target SoC** and **Override duration** (minutes, 0 = until cancelled)
2. Pick an action in **Battery override**:

| Choice | Effect |
|---|---|
| **Force charge** | Stops discharging and charges from solar (not grid) up to the target |
| **Force discharge** | Powers the house down to the target |
| **Hold** | Keeps the current level |
| **None** | Cancels now |

When it ends, the previous reserve comes back by itself, even across a restart.

### Forced charge/discharge now (grid included)

The override above only moves the Self-consumption reserve, so it never charges from the grid or exports. On firmware V1.3.8 the `epcube.tou_force_charge` and `epcube.tou_force_discharge` actions use the forced windows of the Time of use plan instead:

```yaml
action: epcube.tou_force_discharge
data:
  duration: 60      # minutes, from now
  target_soc: 20    # stop at 20%
  power: 5          # kW
```

Home Assistant adds a forced window from now for the duration to today's plan, switches to **Time of use** and, when it ends, puts back the previous plan and mode (even across a restart). Today's windows that overlap it are removed for that time. The window cannot cross midnight: it stops at 23:59. `epcube.tou_force_stop` ends it early; the **TOU forced charge/discharge** sensor shows the one in progress.

---

## Firmware update

When the cloud offers a newer firmware, **Firmware update** shows it with an **Install** button (also in Home Assistant's updates). It sends the same request as the installer menu of the app.

Before starting, Home Assistant checks that the gateway is online, has no fault or protection, the battery is at least **30%**, and the offered version is really **newer** than the installed one. If a check fails nothing is sent and the message says why.

> ⚠️ The update **cannot be cancelled** and takes 15–50 minutes. Keep the gateway powered and online until it finishes.

---

## Energy dashboard

**Settings → Dashboards → Energy**:

| Entry | Sensor |
|---|---|
| Solar production | **Solar Energy (Daily)** |
| Grid consumption | **Energy from Grid** |
| Return to grid | **Energy to Grid** |
| Battery in / out | **Total Energy Stored** / **Total Energy Discharged** |

---

## Actions and automations

All controls work with the standard actions (`select.select_option`, `number.set_value`, `text.set_value`, `switch.turn_on`). **Operating mode** options: `self_consumption`, `time_of_use`, `backup`, `dynamic_tariff`.

| Action | What it does |
|---|---|
| `epcube.set_operating_mode` | Mode and reserve in one call |
| `epcube.set_tou_schedule` | All TOU windows, weekend and DST included ([above](#weekend-daylight-saving-active-days)) |
| `epcube.force_charge` / `force_discharge` / `hold_battery` | Battery override with SoC and duration |
| `epcube.clear_battery_override` | Ends the override and restores the reserve |
| `epcube.tou_force_charge` / `tou_force_discharge` | Forced charge/discharge from now, grid included, via a TOU forced window (firmware V1.3.8) |
| `epcube.tou_force_stop` | Ends the forced window and restores plan and mode |
| `epcube.check_wallbox_support` | Checks whether the gateway firmware implements the wallbox function |

```yaml
# 18:00: keep the battery charged for 2 hours
triggers:
  - trigger: time
    at: "18:00:00"
actions:
  - action: epcube.hold_battery
    data:
      duration: 120
```

```yaml
# Notify on a power cut
triggers:
  - trigger: state
    entity_id: binary_sensor.epcube_off_grid
    to: "on"
actions:
  - action: notify.notify
    data:
      message: "Grid outage: EP Cube is running on battery"
```

From the cloud, a power cut and a tripped breaker between grid and EP Cube look the same.

---

## Sensors

| Group | Main sensors |
|---|---|
| **Battery** | SoC, power, status, stored energy, charge / discharge today and total |
| **Solar** | Power, daily energy, voltage / current / power per string |
| **Grid** | Power (per phase on three-phase), imported / exported energy, outages |
| **House** | Total load, backup and main loads, EV / large appliance |
| **Yesterday & revenue** | Produced, imported, exported, consumed; revenue today / month / yesterday |
| **Time of use** | Windows per band (weekday, non-workday, DST), active days |
| **Diagnostics** | Firmware, Wi-Fi, last warning / fault / power cut, weather, serials |
| **Binary sensors** | Grid, Off-grid (outage), Winter mode active |

Battery charge/discharge sensors have a `source` attribute: `measured` (gateway 5-minute power series) or `estimated` (derived from stored energy when the series is missing).

<details>
<summary>Numeric codes</summary>

| Field | Value | Meaning |
|---|---|---|
| `workStatus` | 1 / 2 / 3 | Self-consumption / Time of use / Backup |
| | 6 | Utility program (read-only) |
| `systemStatus` | 2 / 4 / 6 | Idle / Running / Low power |
| | 1 / 7 | Fault / Protection |
| `status` | 0 / 1 | Power cut / On grid |
| `isOnline` | 0 / 1 | Gateway offline / online |
| `isAlert`, `isFault` | 0 / 1 | None / Present |
| `backupLoadsMode` | 0 / 1 | Partial / Whole-home backup |
| `networking` | 1 / 3 | Wi-Fi / 4G |
| `winterProtect` | 85 / 170 | Off / On |
| `gridPowerFailureNum` | counter | +1 each time the grid comes back |

</details>

---

## Compatibility

| Situation | Behaviour |
|---|---|
| Firmware **V1.3.x** (structured TOU plan) | Windows written as flat lists **and** structured plan, gateway price format kept |
| **US** account with seasonal TOU plans | Window entities unavailable; configure in the app |
| Installer channel offering an older firmware | Not shown as an update |
| No battery power series (some **JP** systems) | Charge/discharge use the estimate (`source: estimated`) |
| Backend ignoring "save only" | Saving windows sends the current mode, so the mode never changes by surprise |

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Login rejected / "Token expired" right after setup | Almost always the wrong region: try EU, US, JP |
| A control shows an error | Read the message: wrong mode, feature locked by installer, missing target price… |
| TOU windows accepted but not applied | Update to the latest version and check the windows in the app |
| TOU entities unavailable | US account with seasonal plans: use the app |
| Battery charge/discharge stuck at 0 | Update: sensors fall back to the estimate |
| Anything else | Open an [issue](https://github.com/Bobsilvio/epcube/issues) with the diagnostics file |

**Diagnostics file**: **EP Cube → ⋮ → Download diagnostics** (credentials, serials and location redacted).

**Debug log**:

```yaml
logger:
  logs:
    custom_components.epcube: debug
```

---

## Support the project

If this integration is useful to you, you can buy me a coffee ☕

[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=for-the-badge&logo=kofi&logoColor=white)](https://ko-fi.com/silviosmart)
[![PayPal](https://img.shields.io/badge/Donate-PayPal-%2300457C?style=for-the-badge&logo=paypal&logoColor=white)](https://www.paypal.com/donate/?hosted_button_id=Z6KY9V6BBZ4BN)

[![TikTok](https://img.shields.io/badge/TikTok-%23000000?style=for-the-badge&logo=tiktok&logoColor=white)](https://www.tiktok.com/@silviosmartalexa)
[![Instagram](https://img.shields.io/badge/Instagram-%23E1306C?style=for-the-badge&logo=instagram&logoColor=white)](https://www.instagram.com/silviosmartalexa)
[![YouTube](https://img.shields.io/badge/YouTube-%23FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://www.youtube.com/@silviosmartalexa)

---

## Disclaimer

Not affiliated with or endorsed by EP Cube or Canadian Solar. The cloud API is undocumented and may change without notice: use at your own risk.
