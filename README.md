# EP Cube for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5?style=flat-square&logo=homeassistantcommunitystore&logoColor=white)](https://hacs.xyz/)
[![Release](https://img.shields.io/github/v/release/Bobsilvio/epcube?style=flat-square)](https://github.com/Bobsilvio/epcube/releases)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.8%2B-18BCF2?style=flat-square&logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![Issues](https://img.shields.io/github/issues/Bobsilvio/epcube?style=flat-square)](https://github.com/Bobsilvio/epcube/issues)

🇮🇹 [Versione italiana](README_IT.md)

Brings your **EP Cube** storage system (Canadian Solar) into Home Assistant: battery, solar, grid and house consumption, with the same controls as the official app. It talks to the same cloud the app uses, so nothing has to be installed on the gateway.

---

## Contents

- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Controls](#controls)
  - [Time of use (tariff windows)](#time-of-use-tariff-windows)
  - [Dynamic tariff](#dynamic-tariff)
  - [Battery override](#battery-override)
  - [Firmware update](#firmware-update)
- [Energy dashboard](#energy-dashboard)
- [Automations and actions](#automations-and-actions)
- [Sensors](#sensors)
- [Compatibility notes](#compatibility-notes)
- [Troubleshooting](#troubleshooting)
- [Support the project](#support-the-project)

---

## Features

- 📊 **Live data every 5 seconds**: solar, grid, battery and house power, SoC, grid presence
- 🔋 **Measured battery energy**: charge and discharge today and in total, ready for the Energy dashboard
- 🎛️ **Full control without YAML**: operating mode, reserves, grid charging, winter mode, weather watch
- 🕒 **Time of use windows** editable as plain text (`08:00-13:00, 20:00-23:00`)
- ⚡ **Battery override**: force charge, force discharge or hold for a while, with automatic restore
- 💶 **Dynamic tariff** with buy and sell target prices (EU / UK accounts that have it)
- 🛰️ **Firmware updates installed from Home Assistant**, with safety checks
- 🩺 **Diagnostics**: warnings and faults, outages, Wi-Fi, weather
- 🌍 EU (UK included), US and JP servers, English and Italian translations

---

## Requirements

- Home Assistant **2024.8** or later
- An **EP Cube app account** (email and password) with the system already set up in the app
- The **region** of your account: EU (Europe and UK), US or JP. An account exists on one region only

---

## Installation

### HACS (recommended)

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bobsilvio&repository=epcube&category=integration)

1. In HACS add the custom repository `https://github.com/Bobsilvio/epcube` (type *Integration*)
2. Install **EPCube** and restart Home Assistant

### Manual

Copy `custom_components/epcube` into the `custom_components` folder of your Home Assistant configuration and restart.

---

## Configuration

1. **Settings → Devices & services → Add integration → EP Cube**
2. Pick the region and enter the **email and password of the EP Cube app**

The login renews itself, so you never have to paste a token.

From **⋮ → Options** you can change the read interval (default 5 seconds) and turn on the annual, monthly and total counters.

### How often values update

| Data | How often |
|---|---|
| Power (solar, grid, house, battery), SoC, grid presence | every 5 s (or what you set) |
| Today's and yesterday's energy, mode, reserves, tariff windows | every 5 s |
| **Battery charge and discharge** | every 10 minutes |
| Firmware, warnings and faults, outages, weather, Wi-Fi | every 15 minutes, or right away with **Check for updates** |

---

## Controls

All controls are on the device page (**Settings → Devices & services → EP Cube**, *Configuration* section) and can be put on any dashboard.

| Entity | What it does |
|---|---|
| **Operating mode** | Self-consumption, Time of use, Backup, and Dynamic tariff when your account has it |
| **Self-consumption reserve SoC** | In Self-consumption the battery never goes below this level |
| **Backup reserve SoC** | In Backup the battery keeps this much charge for outages |
| **Allow charging via grid** | Lets the battery charge from the grid (Time of use and Backup) |
| **Peak-rate / Mid-rate / Off-peak hours** and **… price** | The Time of use windows, [see below](#time-of-use-tariff-windows) |
| **Dynamic tariff target price / target sell price** | Thresholds of the dynamic tariff, [see below](#dynamic-tariff) |
| **Battery override** | Force charge, force discharge or hold, [see below](#battery-override) |
| **Winter mode**, **Weather watch**, **Indicator light**, … | The same switches as in the app settings |
| **Firmware update** | Shows installed and available firmware and installs it, [see below](#firmware-update) |
| **Check for updates** | Reads firmware, warnings and outages right away |

Changing one value never resets the others: every write sends back the full configuration, as the app does. If the installer locked a feature (for example grid charging), the entity reports an error instead of pretending it worked.

### Time of use (tariff windows)

The battery charges when energy is cheap and powers the house when it is expensive.

1. For each window type (peak, mid, off-peak) write the hours in **… hours**, separated by commas:

   ```
   08:00-13:00, 20:00-23:00
   ```

   Up to 3 windows per type. To remove every window of a type, empty the box. A window that ends at midnight can be written as `23:00-00:00`: it is sent as `23:00-23:59`, as the app does.
2. Optionally set the price in **… price** (it applies to every window of that type).
3. Choose **Operating mode → Time of use**.

Saving hours and prices does **not** change mode: prepare them first and switch when you want.

These entities cover weekdays (Monday–Friday). Weekend and daylight-saving windows are set from the app or with the `epcube.set_tou_schedule` action ([examples](ESEMPI_TOU_SERVICE.md)).

> If your EP Cube uses the app's **seasonal plans** (firmware 4.0.8 or later), these entities show as unavailable and Time of use can only be configured in the app.

### Dynamic tariff

Available when the EP Cube app offers it for your account (UK and some EU markets).

1. Set the tariff up once in the EP Cube app
2. Optionally adjust **Dynamic tariff target price** (buy) and **target sell price** from Home Assistant
3. Choose **Operating mode → Dynamic tariff**

If the cloud does not report the target price, Home Assistant tries the switch anyway and shows a clear error only if the server refuses it.

### Battery override

Forces the battery for a while, for example to keep it full before a storm.

1. Set **Override target SoC** and **Override duration** (minutes; 0 = until you cancel)
2. Pick an action in **Battery override**:

| Choice | What happens |
|---|---|
| **Force charge** | Stops discharging and charges from solar up to the target SoC (not from the grid) |
| **Force discharge** | Lets the battery power the house down to the target SoC |
| **Hold** | Keeps the battery at its current level |
| **None** | Cancels right away |

Works in **Self-consumption** mode. When it ends, the previous reserve comes back by itself, even across a Home Assistant restart.

### Firmware update

When the EP Cube cloud offers a newer firmware, the **Firmware update** entity shows it and an **Install** button appears, also among Home Assistant's updates. No installer is needed: it sends the same request as the app's installer menu.

Before starting, Home Assistant checks that:

- the gateway is connected to the cloud;
- there is no fault or protection;
- the battery is at least at **30%**, so the gateway stays on even if the grid drops;
- the cloud still offers a version **newer** than the installed one.

If one check fails, nothing is sent and the message says why. During the update the entity shows *in progress* until the gateway confirms the end.

> ⚠️ The update **cannot be cancelled** and takes 15–50 minutes. Keep the gateway powered and online, and don't switch it off until it has finished.

---

## Energy dashboard

In **Settings → Dashboards → Energy**:

| Entry | Sensor |
|---|---|
| Solar production | **Solar Energy (Daily)** |
| Grid consumption | **Energy from Grid** |
| Return to grid | **Energy to Grid** |
| Energy into the battery | **Total Energy Stored** |
| Energy out of the battery | **Total Energy Discharged** |

---

## Automations and actions

Every control works in automations like any entity (`select.select_option`, `number.set_value`, `text.set_value`). The **Operating mode** options are `self_consumption`, `time_of_use`, `backup` and `dynamic_tariff`.

Dedicated actions:

| Action | What it does |
|---|---|
| `epcube.force_charge`, `epcube.force_discharge`, `epcube.hold_battery` | Battery override with SoC and duration in the automation |
| `epcube.clear_battery_override` | Ends the override and restores the reserve |
| `epcube.set_operating_mode` | Changes mode and reserve in one call |
| `epcube.set_tou_schedule` | Sets every window, weekend and daylight saving included ([examples](ESEMPI_TOU_SERVICE.md)). With `switch_to_mode: false` it only saves the windows and keeps the current mode |
| `epcube.check_wallbox_support` | Checks whether the gateway firmware really implements the wallbox function |

```yaml
# At 18:00 keep the battery charged for 2 hours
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

Seen from the cloud, a power cut and a tripped breaker between the grid and EP Cube look the same.

---

## Sensors

| Group | Sensors |
|---|---|
| **Battery** | SoC, power, status (charging / discharging / idle), stored energy, charge and discharge today and in total |
| **Solar** | Power and daily energy, voltage and current of each string |
| **Grid** | Power (per phase on three-phase systems), energy imported and exported, grid presence, outages |
| **House** | Total consumption, backup and non-backup loads, EV / large appliance |
| **Yesterday** | Energy produced, imported, exported and consumed, earnings |
| **Diagnostics** | Firmware, Wi-Fi, last warning and fault, last outage, weather, serials |

The battery sensors carry a `source` attribute: `measured` when they come from the gateway's 5-minute power series, `estimated` when the cloud does not provide it and the value is derived from changes in stored energy.

<details>
<summary>What the numeric codes mean</summary>

| Field | Value | Meaning |
|---|---|---|
| Operating mode (`workStatus`) | 1 / 2 / 3 | Self-consumption / Time of use / Backup |
| | 6 | Utility program, cannot be changed |
| System status (`systemStatus`) | 2 | Idle (a minute while waking up) |
| | 4 | Running |
| | 6 | Low power: at night, battery at minimum |
| | 1 / 7 | Fault / Protection |
| `status` | 0 / 1 | Power cut / Connected to the grid |
| `isOnline` | 0 / 1 | Gateway offline / connected to the cloud |
| `isAlert`, `isFault` | 0 / 1 | Nothing / Warning or fault present |
| `gridLight` | 0 / 1 | Grid absent / present |
| `backupLoadsMode` | 0 / 1 | Partial backup / Whole-home backup |
| `networking` | 1 / 3 | Wi-Fi / 4G |
| Winter mode (`winterProtect`) | 85 / 170 | Off / On |
| Grid outages (`gridPowerFailureNum`) | counter | Goes up by one when the grid comes back |

</details>

---

## Compatibility notes

| Situation | Behaviour |
|---|---|
| Firmware **V1.3.x** with structured TOU plans | Windows are written both as flat lists and as the structured plan the cloud applies, keeping the gateway's price format |
| Installer channel offering an older firmware than the installed one | Not shown as an update |
| Firmware **4.0.8+** with seasonal plans | Time of use windows are read-only; configure them in the app |
| Server that does not send the battery power series (some **JP** systems) | Battery charge/discharge fall back to the estimate (`source: estimated`) |
| Backend that ignores "save only" | Saving windows without switching sends the current mode, so the mode never changes by surprise |

---

## Troubleshooting

| Problem | What to do |
|---|---|
| "Token expired" right after setup | Almost always the wrong region: try EU, US and JP |
| A control reports an error | Read the message: it usually says why (wrong mode, feature locked by the installer, missing target price) |
| Tariff windows are accepted but nothing changes | Update to the latest version (fix for firmware V1.3.x) and check the windows in the app |
| Battery charge/discharge stay at 0 | Update to the latest version; the sensors switch to the estimate when the cloud has no measured series |
| Something else | Open an [issue](https://github.com/Bobsilvio/epcube/issues) with the diagnostics file |

**Diagnostics file**: **Settings → Devices & services → EP Cube → ⋮ → Download diagnostics**. Credentials, serial numbers and location are redacted.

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
