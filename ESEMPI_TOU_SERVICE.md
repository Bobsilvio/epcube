# Esempi delle azioni EP Cube

Esempi pronti da incollare in **Strumenti per sviluppatori → Azioni** (modalità YAML) o in un'automazione.
Per orari feriali e prezzi semplici bastano le entità **Orari costo alto / normale / basso** e **Prezzo …**: vedi il [README](README_IT.md#tariffazione-fasce-orarie).

Tutte le azioni accettano `entry_id` (facoltativo): serve solo se hai più account EP Cube configurati.

---

## Indice

1. [Regole del formato fasce](#regole-del-formato-fasce)
2. [set_tou_schedule — Tariffazione](#set_tou_schedule--tariffazione)
3. [set_operating_mode — Autoconsumo e Backup](#set_operating_mode--autoconsumo-e-backup)
4. [Override batteria](#override-batteria)
5. [Carica e scarica forzata (firmware V1.3.8)](#carica-e-scarica-forzata-firmware-v138)
6. [Automazioni](#automazioni)

---

## Regole del formato fasce

| Regola | Dettaglio |
|---|---|
| Formato | `"HH:MM_HH:MM_prezzo"`, es. `"08:00_13:00_0.31"` (prezzo facoltativo: `"08:00_13:00_"`) |
| Quante | Al massimo **3 fasce** per tipo, come nell'app |
| Mezzanotte | `"23:00_24:00_0.15"` o `"23:00_00:00_0.15"` vengono inviate come `23:59` |
| Prezzo | Punto o virgola decimale (`0.31` / `0,31`) |
| Giorni | `1`=Lun … `7`=Dom. Predefiniti: feriali `[1,2,3,4,5]`, festivi `[6,7]` |
| Campi omessi | Restano come sono sul dispositivo |
| `switch_to_mode` | `true` = passa a Tariffazione · `false` = salva soltanto, modalità invariata |

---

## set_tou_schedule — Tariffazione

### 1. Fasce feriali e passaggio a Tariffazione

```yaml
action: epcube.set_tou_schedule
data:
  peak_times:
    - "08:00_13:00_0.31"
    - "20:00_23:00_0.31"
  mid_peak_times:
    - "13:00_20:00_0.25"
  off_peak_times:
    - "00:00_08:00_0.15"
    - "23:00_24:00_0.15"
  switch_to_mode: true
```

### 2. Salvare senza cambiare modalità

Prepara le fasce mentre resti in Autoconsumo; passi a Tariffazione quando vuoi dal menu **Modalità**.

```yaml
action: epcube.set_tou_schedule
data:
  off_peak_times:
    - "00:00_07:00_0.12"
  switch_to_mode: false
```

### 3. Feriali e weekend diversi

```yaml
action: epcube.set_tou_schedule
data:
  # Lunedì-venerdì
  peak_times:
    - "08:00_12:00_0.31"
    - "15:00_18:00_0.31"
    - "20:00_23:00_0.31"
  off_peak_times:
    - "00:00_08:00_0.15"
    - "12:00_15:00_0.15"
    - "23:00_24:00_0.15"
  active_week: [1, 2, 3, 4, 5]
  # Sabato e domenica: tutto a costo basso
  off_peak_times_non_workday:
    - "00:00_24:00_0.15"
  active_week_non_workday: [6, 7]
  switch_to_mode: true
```

### 4. Orari diversi con l'ora legale

```yaml
action: epcube.set_tou_schedule
data:
  # Ora solare
  peak_times:
    - "08:00_13:00_0.31"
    - "20:00_23:00_0.31"
  off_peak_times:
    - "00:00_08:00_0.15"
    - "23:00_24:00_0.15"
  # Ora legale
  daylight_peak_times:
    - "09:00_14:00_0.31"
    - "21:00_24:00_0.31"
  daylight_off_peak_times:
    - "00:00_09:00_0.15"
  daylight_active_week: [1, 2, 3, 4, 5]
  daylight_saving_time: true
  switch_to_mode: true
```

### 5. Tariffazione con ricarica da rete e riserva

```yaml
action: epcube.set_tou_schedule
data:
  off_peak_times:
    - "01:00_06:00_0.10"
  allow_charging_from_grid: 1   # 1 = sì, 0 = no
  self_consumption_reserve_soc: 10
  switch_to_mode: true
```

<details>
<summary>Tutti i campi</summary>

| Campo | Contenuto |
|---|---|
| `peak_times`, `mid_peak_times`, `off_peak_times` | Fasce dei giorni feriali |
| `peak_times_non_workday`, `mid_peak_times_non_workday`, `off_peak_times_non_workday` | Fasce dei giorni festivi |
| `active_week`, `active_week_non_workday` | Giorni a cui si applicano |
| `daylight_peak_times`, `daylight_mid_peak_times`, `daylight_off_peak_times` | Fasce feriali con l'ora legale |
| `daylight_active_week`, `daylight_active_week_non_workday` | Giorni con l'ora legale |
| `daylight_saving_time` | Attiva le fasce dell'ora legale |
| `tou_type` | Tipo di tariffazione (omesso = invariato) |
| `self_consumption_reserve_soc` | Riserva di Autoconsumo (%) |
| `allow_charging_from_grid` | `1` / `0` |
| `switch_to_mode` | Passa a Tariffazione dopo aver salvato |

</details>

---

## set_operating_mode — Autoconsumo e Backup

`mode`: `"1"` = Autoconsumo, `"3"` = Backup. Per la Tariffazione usa `set_tou_schedule` o il menu **Modalità**.

### 6. Backup con riserva

```yaml
action: epcube.set_operating_mode
data:
  mode: "3"
  backup_power_reserve_soc: 60
```

### 7. Autoconsumo con riserva

```yaml
action: epcube.set_operating_mode
data:
  mode: "1"
  self_consumption_reserve_soc: 5
```

In alternativa, con l'entità **Modalità** (`self_consumption`, `time_of_use`, `backup`, `dynamic_tariff`):

```yaml
action: select.select_option
target:
  entity_id: select.epcube_operating_mode
data:
  option: time_of_use
```

> L'`entity_id` può essere diverso sul tuo sistema: controllalo nella pagina del dispositivo.

---

## Override batteria

Funzionano in modalità **Autoconsumo**. `duration` in minuti (1–1440); se lo ometti l'override resta finché non lo annulli. Alla fine torna da sola la riserva di prima.

### 8. Forza carica dal solare fino all'80% per 2 ore

```yaml
action: epcube.force_charge
data:
  target_soc: 80
  duration: 120
```

### 9. Lascia scaricare fino al 20%

```yaml
action: epcube.force_discharge
data:
  target_soc: 20
  duration: 180
```

### 10. Mantieni il livello attuale per un'ora

```yaml
action: epcube.hold_battery
data:
  duration: 60
```

### 11. Annulla subito

```yaml
action: epcube.clear_battery_override
```

---

## Carica e scarica forzata (firmware V1.3.8)

Fasce del piano della Tariffazione in cui la batteria carica (anche dalla rete) o scarica (anche verso la rete) fino a un SoC, a una potenza in kW. Formato: `"HH:MM-HH:MM SoC% potenzakW"`, oppure `"HH:MM_HH:MM_soc|potenza"` (anche `"HH:MM_HH:MM_prezzo|soc|potenza"`, come lo rilegge il gateway). Al massimo 3 fasce per tipo. La potenza è l'uscita totale della batteria: in scarica prima la casa, il resto in rete. Valgono solo in modalità Tariffazione.

### Fasce fisse nel piano

```yaml
action: epcube.set_tou_schedule
data:
  off_peak_times: ["00:00_07:00_0.15"]
  forced_charge_times: ["02:00-05:00 100% 3kW"]
  forced_discharge_times: ["18:00-19:00 20% 5kW"]
  forced_discharge_times_non_workday: []   # cancella quelle del weekend
  switch_to_mode: true
```

Le fasce forzate che non nomini restano come sono.

### Scarica in rete adesso per un'ora

```yaml
action: epcube.tou_force_discharge
data:
  duration: 60
  target_soc: 20
  power: 5
```

### Carica dalla rete fino al 100% per due ore

```yaml
action: epcube.tou_force_charge
data:
  duration: 120
  target_soc: 100
  power: 3
```

Alla scadenza tornano piano TOU e modalità di prima. Per terminare prima:

```yaml
action: epcube.tou_force_stop
```

---

## Automazioni

### 12. Fasce invernali ed estive a cambio stagione

```yaml
alias: EP Cube - fasce invernali
triggers:
  - trigger: time
    at: "03:00:00"
conditions:
  - condition: template
    value_template: "{{ now().month == 11 and now().day == 1 }}"
actions:
  - action: epcube.set_tou_schedule
    data:
      peak_times:
        - "08:00_13:00_0.31"
        - "17:00_22:00_0.31"
      off_peak_times:
        - "00:00_08:00_0.15"
        - "22:00_24:00_0.15"
      switch_to_mode: false
mode: single
```

Duplicala con `now().month == 4` e gli orari estivi. Con `switch_to_mode: false` la modalità attiva non cambia.

### 13. Backup di notte, Autoconsumo di giorno

```yaml
alias: EP Cube - Backup di notte
triggers:
  - trigger: time
    at: "22:00:00"
    id: notte
  - trigger: time
    at: "06:00:00"
    id: giorno
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: notte
        sequence:
          - action: epcube.set_operating_mode
            data:
              mode: "3"
              backup_power_reserve_soc: 60
      - conditions:
          - condition: trigger
            id: giorno
        sequence:
          - action: epcube.set_operating_mode
            data:
              mode: "1"
              self_consumption_reserve_soc: 5
mode: single
```

### 14. Batteria carica prima di un temporale

```yaml
alias: EP Cube - carica prima del temporale
triggers:
  - trigger: state
    entity_id: weather.casa
    to: lightning-rainy
actions:
  - action: epcube.force_charge
    data:
      target_soc: 100
      duration: 240
mode: single
```

> Sostituisci `weather.casa` con la tua entità meteo.
