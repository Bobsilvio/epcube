"""Costruzione del payload per /device/switchMode.

L'API EP Cube tratta i campi ASSENTI dal payload come "riporta al valore di
default": un payload parziale azzera silenziosamente le fasce TOU e i SoC di
riserva (issue #18 e #31). L'unico modo sicuro di cambiare un singolo valore è
rispedire l'intera configurazione corrente con quel campo sostituito.

Questo modulo è l'unica definizione del payload completo: select, switch e
number la riusano passando solo i campi da cambiare. Non importa nulla di Home
Assistant di proposito, così resta verificabile in isolamento.
"""

# Campi di getSwitchMode che sono solo informativi: non si rispediscono
READ_ONLY_FIELDS = {
    "devId", "dynamicPriceTips", "hasEvse", "evseOnline", "isDayLightSaving", "dayType",
}

# Giorni di default se il coordinator non ha ancora la configurazione
DEFAULT_ACTIVE_WEEK = ["1", "2", "3", "4", "5"]
DEFAULT_ACTIVE_WEEK_NON_WORKDAY = ["6", "7"]


def build_switch_mode_payload(data, work_status=None, only_save="0", current=None, **overrides):
    """Payload switchMode completo a partire dai dati del coordinator.

    data: dizionario del coordinator (chiavi minuscole)
    work_status: modalità da impostare; se None resta quella corrente
    only_save: "1" salva senza cambiare modalità, "0" applica la modalità
    current: risposta di getSwitchMode con le chiavi originali. Come fa l'app,
        che rimanda l'intera configurazione letta, ogni campo viene rispedito
        col suo valore: anche quelli che questo modulo non conosce (riserva EV,
        winter mode, limite di carica sul backend EU) restano invariati
    overrides: campi da sostituire, con i nomi camelCase attesi dall'API
    """
    if work_status is None:
        work_status = data.get("workstatus", "1")

    payload = {
        key: value
        for key, value in (current or {}).items()
        if key not in READ_ONLY_FIELDS and value is not None
    }

    payload |= {
        "devId": data.get("devid"),
        "workStatus": str(work_status),
        "weatherWatch": str(data.get("weatherwatch", "0")),
        "onlySave": str(only_save),
        # Fasce TOU: vanno rispedite sempre, anche cambiando modalità
        "touType": data.get("toutype", 0),
        "peakTimeList": data.get("peaktimelist", []),
        "midPeakTimeList": data.get("midpeaktimelist", []),
        "offPeakTimeList": data.get("offpeaktimelist", []),
        "peakTimeListNonWorkDay": data.get("peaktimelistnonworkday", []),
        "midPeakTimeListNonWorkDay": data.get("midpeaktimelistnonworkday", []),
        "offPeakTimeListNonWorkDay": data.get("offpeaktimelistnonworkday", []),
        "dayLightPeakTimeList": data.get("daylightpeaktimelist", []),
        "dayLightMidPeakTimeList": data.get("daylightmidpeaktimelist", []),
        "dayLightOffPeakTimeList": data.get("daylightoffpeaktimelist", []),
        # L'API richiede array di stringhe; il coordinator può restituire interi
        "activeWeek": [str(d) for d in data.get("activeweek") or DEFAULT_ACTIVE_WEEK],
        "activeWeekNonWorkDay": [
            str(d) for d in data.get("activeweeknonworkday") or DEFAULT_ACTIVE_WEEK_NON_WORKDAY
        ],
        "dayLightActiveWeek": [
            str(d) for d in data.get("daylightactiveweek") or DEFAULT_ACTIVE_WEEK
        ],
        "dayLightActiveWeekNonWorkDay": [
            str(d)
            for d in data.get("daylightactiveweeknonworkday") or DEFAULT_ACTIVE_WEEK_NON_WORKDAY
        ],
        "dayLightSavingTime": data.get("daylightsavingtime", False),
        # SoC di riserva e carica da rete: senza questi il server li riazzera
        "selfConsumptioinReserveSoc": str(data.get("selfconsumptioinreservesoc", 5)),
        "backupPowerReserveSoc": str(data.get("backuppowerreservesoc", 50)),
        "allowChargingXiaGrid": str(data.get("allowchargingxiagrid", "1")),
    }

    payload.update(overrides)
    if any(isinstance(payload.get(block), dict) for block in SCHEDULE_BLOCKS):
        _sync_schedule_blocks(payload, _uses_pipe_format(current or {}))
        _sync_forced_lists(payload, current or {}, overrides)
    return payload


# Firmware recenti (V1.3.x, issue #36): getSwitchMode restituisce, accanto alle
# liste piatte, una copia strutturata di ogni piano TOU. Il cloud applica i
# blocchi strutturati, quindi vanno ricostruiti dalle liste piatte finali:
# rispediti come letti riporterebbero il piano vecchio.
# blocco -> (liste piatte picco/semi-picco/fuori picco, giorni attivi)
SCHEDULE_BLOCKS = {
    "weekdaySchedule": (
        ("peakTimeList", "midPeakTimeList", "offPeakTimeList"), "activeWeek",
    ),
    "weekendSchedule": (
        ("peakTimeListNonWorkDay", "midPeakTimeListNonWorkDay", "offPeakTimeListNonWorkDay"),
        "activeWeekNonWorkDay",
    ),
    "weekdayScheduleDaylight": (
        ("dayLightPeakTimeList", "dayLightMidPeakTimeList", "dayLightOffPeakTimeList"),
        "dayLightActiveWeek",
    ),
    "weekendScheduleDaylight": (
        ("dayLightPeakTimeListNonWorkDay", "dayLightMidPeakTimeListNonWorkDay",
         "dayLightOffPeakTimeListNonWorkDay"),
        "dayLightActiveWeekNonWorkDay",
    ),
}
BLOCK_LISTS = ("peakTimeList", "midPeakTimeList", "offPeakTimeList")


def _end_time(start, end):
    """Il server rifiuta una fascia che finisce a mezzanotte ("00:00" o "24:00"
    dopo un inizio diverso): "fine prima dell'inizio". L'app usa 23:59."""
    if end in ("00:00", "24:00") and start != "00:00":
        return "23:59"
    return end


def _uses_pipe_format(current):
    """True se il gateway scrive le fasce piatte come "prezzo|soc|potenza".

    Dipende dal firmware: alcuni V1.3.x (UK) rispondono "HH:MM_HH:MM_0|0|0",
    altri (V1.3.8 EU) tengono il prezzo semplice "HH:MM_HH:MM_0.30".
    """
    for flat_keys, _ in SCHEDULE_BLOCKS.values():
        for key in flat_keys:
            if any("|" in str(entry) for entry in current.get(key) or []):
                return True
    return False


def _price(value):
    try:
        return float(str(value).split("|")[0].replace(",", ".") or 0)
    except ValueError:
        return 0


def _flat_slots(entries, pipe_format, with_price):
    """Fasce piatte nel formato del gateway e fasce strutturate corrispondenti.

    pipe_format: scrive "prezzo|soc|potenza" invece del solo prezzo.
    with_price: le fasce strutturate del gateway hanno anche "price".
    "00:00_00:00" è un segnaposto vuoto.
    """
    flat, slots = [], []
    for entry in entries or []:
        fields = str(entry).split("_", 2)
        if len(fields) < 2 or not fields[0] or not fields[1]:
            continue
        start, end = fields[0], fields[1]
        if start == end == "00:00":
            continue
        end = _end_time(start, end)
        value = fields[2] if len(fields) > 2 else ""
        if pipe_format and "|" not in value:
            value = f"{value or 0}|0|0"
        flat.append(f"{start}_{end}_{value}")
        slot = {"startTime": start, "endTime": end}
        if with_price:
            slot["price"] = _price(value)
        slots.append(slot)
    return flat, slots


def _has_price(block):
    return any(
        isinstance(slot, dict) and "price" in slot
        for key in BLOCK_LISTS
        for slot in block.get(key) or []
    )


def _sync_schedule_blocks(payload, pipe_format):
    for block, (flat_keys, week_key) in SCHEDULE_BLOCKS.items():
        current = payload.get(block)
        if not isinstance(current, dict):
            continue
        rebuilt = dict(current)
        with_price = _has_price(current)
        for flat_key, block_key in zip(flat_keys, BLOCK_LISTS):
            if flat_key not in payload:
                # Lista piatta sconosciuta: la fascia resta com'era, sistemando la mezzanotte
                rebuilt[block_key] = [
                    {**slot, "endTime": _end_time(slot.get("startTime"), slot.get("endTime"))}
                    if isinstance(slot, dict) else slot
                    for slot in current.get(block_key) or []
                ]
                continue
            payload[flat_key], rebuilt[block_key] = _flat_slots(
                payload[flat_key], pipe_format, with_price
            )
        if week_key in payload:
            rebuilt["activeWeek"] = [int(d) for d in payload[week_key] if str(d).isdigit()]
        # forcedChargeList/forcedDischargeList: restano invariate, salvo che il
        # chiamante le cambi (vedi _sync_forced_lists)
        payload[block] = rebuilt


# Firmware V1.3.8: carica e scarica forzata nel piano TOU. Ogni blocco
# strutturato ha forcedChargeList/forcedDischargeList con fasce
# {startTime, endTime, soc, power}: soc è il livello a cui la fascia si ferma
# (carica fino a / scarica fino a), power i kW. Alcuni gateway (UK) hanno anche
# le liste piatte "HH:MM_HH:MM_prezzo|soc|potenza", altri (EU) solo i blocchi.
# Il chiamante passa sempre le liste piatte nel formato canonico
# "HH:MM_HH:MM_0|soc|potenza": qui diventano blocchi strutturati e, solo se il
# gateway le usa, liste piatte.
FORCED_CHARGE = "charge"
FORCED_DISCHARGE = "discharge"
FORCED_BLOCK_KEYS = {
    FORCED_CHARGE: "forcedChargeList",
    FORCED_DISCHARGE: "forcedDischargeList",
}
# blocco -> lista piatta per tipo
FORCED_FLAT_KEYS = {
    "weekdaySchedule": {
        FORCED_CHARGE: "forcedChargeTimeList",
        FORCED_DISCHARGE: "forcedDischargeTimeList",
    },
    "weekendSchedule": {
        FORCED_CHARGE: "forcedChargeTimeListNonWorkDay",
        FORCED_DISCHARGE: "forcedDischargeTimeListNonWorkDay",
    },
    "weekdayScheduleDaylight": {
        FORCED_CHARGE: "dayLightForcedChargeTimeList",
        FORCED_DISCHARGE: "dayLightForcedDischargeTimeList",
    },
    "weekendScheduleDaylight": {
        FORCED_CHARGE: "dayLightForcedChargeTimeListNonWorkDay",
        FORCED_DISCHARGE: "dayLightForcedDischargeTimeListNonWorkDay",
    },
}


def forced_supported(current):
    """True se il gateway ha le fasce di carica/scarica forzata (firmware V1.3.8+)."""
    return any(
        isinstance((current or {}).get(block), dict)
        and FORCED_BLOCK_KEYS[FORCED_CHARGE] in current[block]
        for block in FORCED_FLAT_KEYS
    )


def _number(value):
    try:
        number = float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return 0
    return int(number) if number.is_integer() else number


def forced_entry(start, end, soc, power):
    """Fascia forzata nel formato canonico "HH:MM_HH:MM_0|soc|potenza"."""
    return f"{start}_{end}_0|{_number(soc)}|{_number(power)}"


def parse_forced_entry(entry):
    """"HH:MM_HH:MM_prezzo|soc|potenza" -> (inizio, fine, soc, potenza), None se vuota."""
    fields = str(entry).split("_", 2)
    if len(fields) < 2 or not fields[0] or not fields[1]:
        return None
    if fields[0] == fields[1] == "00:00":
        return None
    parts = (fields[2] if len(fields) > 2 else "").split("|")
    soc = _number(parts[1]) if len(parts) > 1 else 0
    power = _number(parts[2]) if len(parts) > 2 else 0
    return fields[0], fields[1], soc, power


def read_forced_lists(current, block):
    """Fasce forzate di un blocco come liste canoniche {tipo: [...]}, lette dal blocco strutturato."""
    data = (current or {}).get(block)
    result = {}
    for kind, block_key in FORCED_BLOCK_KEYS.items():
        entries = []
        if isinstance(data, dict):
            for slot in data.get(block_key) or []:
                if isinstance(slot, dict) and slot.get("startTime") and slot.get("endTime"):
                    entries.append(forced_entry(
                        slot["startTime"], slot["endTime"], slot.get("soc", 0), slot.get("power", 0),
                    ))
        result[kind] = entries
    return result


def _sync_forced_lists(payload, current, overrides):
    """Riporta nei blocchi strutturati le liste forzate passate in overrides."""
    for block, flat_keys in FORCED_FLAT_KEYS.items():
        structured = payload.get(block)
        if not isinstance(structured, dict):
            continue
        with_price = _has_price(structured)
        for kind, flat_key in flat_keys.items():
            if flat_key not in overrides:
                continue
            flat, slots = [], []
            for entry in overrides[flat_key] or []:
                parsed = parse_forced_entry(entry)
                if parsed is None:
                    continue
                start, end, soc, power = parsed
                end = _end_time(start, end)
                flat.append(forced_entry(start, end, soc, power))
                slot = {"startTime": start, "endTime": end, "soc": soc, "power": power}
                if with_price:
                    slot["price"] = 0
                slots.append(slot)
            structured[FORCED_BLOCK_KEYS[kind]] = slots
            if flat_key in current:
                payload[flat_key] = flat
            else:
                # Questo gateway non ha la lista piatta: basta il blocco
                payload.pop(flat_key, None)
