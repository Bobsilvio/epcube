"""Fasce orarie della Tariffazione (TOU): formato dell'API e testo per l'utente.

L'API vuole liste di "HH:MM_HH:MM_prezzo". In Home Assistant gli orari si
scrivono come testo, "08:00-13:00, 20:00-23:00", e il prezzo a parte: tutte le
fasce di un tipo hanno lo stesso prezzo. Qui vengono convertiti e controllati
come fa l'editor dell'app.
"""

import re

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from .api import async_post_switch_mode
from .const import DOMAIN
from .payload import (
    FORCED_FLAT_KEYS, build_switch_mode_payload, forced_entry, forced_supported,
    parse_forced_entry, read_forced_lists,
)

# L'editor TOU dell'app accetta fino a 3 fasce per tipo
MAX_TOU_SLOTS = 3

_TOU_ENTRY = re.compile(r"^(\d{1,2}):(\d{2})_(\d{1,2}):(\d{2})(?:_(.*))?$")


def normalize_tou_list(name, entries):
    """Fasce "HH:MM_HH:MM_prezzo" nel formato dell'app.

    Come l'app: orari a due cifre, prezzo col punto decimale e senza punto
    finale ("0,30" -> "0.30", "1." -> "1"), prezzo vuoto ammesso.
    """
    entries = list(entries or [])
    if len(entries) > MAX_TOU_SLOTS:
        raise ServiceValidationError(
            f"{name}: al massimo {MAX_TOU_SLOTS} fasce, come nell'app EP Cube"
        )
    normalized = []
    for entry in entries:
        match = _TOU_ENTRY.match(str(entry).strip())
        if not match:
            raise ServiceValidationError(
                f"Fascia TOU non valida in {name}: '{entry}'. "
                "Formato richiesto: 'HH:MM_HH:MM_prezzo' (es. '08:00_12:00_0.31')"
            )
        h1, m1, h2, m2, price = match.groups()
        if int(h1) > 24 or int(h2) > 24 or int(m1) > 59 or int(m2) > 59:
            raise ServiceValidationError(f"Orario non valido in {name}: '{entry}'")
        price = (price or "").strip().replace(",", ".").rstrip(".")
        if "|" in price:
            # Firmware recenti: "prezzo|soc|potenza" (issue #36)
            parts = price.split("|")
            try:
                [float(part or 0) for part in parts]
            except ValueError as err:
                raise ServiceValidationError(
                    f"Prezzo non valido in {name}: '{entry}'"
                ) from err
        elif price:
            try:
                float(price)
            except ValueError as err:
                raise ServiceValidationError(
                    f"Prezzo non valido in {name}: '{entry}'"
                ) from err
        normalized.append(f"{int(h1):02d}:{m1}_{int(h2):02d}:{m2}_{price}")
    return normalized


# Formato delle caselle di testo, controllato già dal frontend di Home
# Assistant: fino a MAX_TOU_SLOTS fasce "HH:MM-HH:MM" separate da virgola
_WINDOW = r"\s*\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2}\s*"
TOU_TEXT_PATTERN = rf"^(|{_WINDOW}(,{_WINDOW}){{0,{MAX_TOU_SLOTS - 1}}})$"


def _real_slots(entries):
    """(inizio, fine, prezzo) delle fasce vere; "00:00_00:00" è un segnaposto vuoto."""
    for entry in entries or []:
        fields = str(entry).split("_", 2)
        if len(fields) < 2 or not fields[0] or not fields[1]:
            continue
        if fields[0] == fields[1] == "00:00":
            continue
        yield fields[0], fields[1], fields[2] if len(fields) > 2 else ""


def tou_list_to_text(entries):
    """["08:00_13:00_0.31", "20:00_23:00_0.31"] -> "08:00-13:00, 20:00-23:00"."""
    return ", ".join(f"{start}-{end}" for start, end, _ in _real_slots(entries))


def tou_list_price(entries):
    """Prezzo delle fasce (quello della prima), None se non c'è."""
    for _, _, price in _real_slots(entries):
        try:
            # Firmware recenti: "prezzo|soc|potenza"
            return float(price.split("|")[0].replace(",", "."))
        except ValueError:
            return None
    return None


def format_price(price):
    return "" if price is None else f"{price:g}"


def text_to_tou_list(name, text, price=None):
    """Orari scritti dall'utente + prezzo -> lista per l'API. Testo vuoto = nessuna fascia."""
    entries = []
    for chunk in (text or "").split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        match = re.fullmatch(r"(\d{1,2}:\d{2})\s*-\s*(\d{1,2}:\d{2})", chunk)
        if not match:
            raise ServiceValidationError(
                f"{name}: non capisco '{chunk}'. Scrivi gli orari così: 08:00-13:00, 20:00-23:00"
            )
        start, end = match.groups()
        if start == end:
            raise ServiceValidationError(f"{name}: la fascia {start}-{end} dura zero minuti")
        entries.append(f"{start}_{end}_{format_price(price)}")
    return normalize_tou_list(name, entries)


def with_price(name, entries, price):
    """Le stesse fasce con un nuovo prezzo."""
    return normalize_tou_list(
        name, [f"{start}_{end}_{format_price(price)}" for start, end, _ in _real_slots(entries)]
    )


# Tipi di fascia modificabili da Home Assistant (giorni feriali) -> lista di switchMode
TOU_BANDS = {
    "peak": "peakTimeList",
    "midpeak": "midPeakTimeList",
    "offpeak": "offPeakTimeList",
}


def band_slots(coordinator, band):
    data = (coordinator.data or {}).get("data") or {}
    return data.get(TOU_BANDS[band].lower()) or []


def pending_prices(hass, entry):
    """Prezzi scelti per tipi di fascia ancora senza orari: si applicano col primo orario."""
    return hass.data[DOMAIN][entry.entry_id].setdefault("tou_prices", {})


async def async_save_band(hass, entry, coordinator, band, slots):
    """Salva le fasce di un tipo senza cambiare modalità (onlySave=1)."""
    field = TOU_BANDS[band]
    payload = build_switch_mode_payload(
        coordinator.data.get("data", {}),
        only_save="1",
        current=coordinator.data.get("switch_mode"),
        **{field: slots},
    )
    if not await async_post_switch_mode(hass, entry, payload, f"{field}={slots}"):
        raise HomeAssistantError("Il server EP Cube ha rifiutato le fasce orarie (vedi log)")
    await coordinator.async_request_refresh()


# Fasce di carica/scarica forzata (firmware V1.3.8): orari, SoC a cui la fascia
# si ferma e potenza in kW. In Home Assistant si scrivono così:
# "22:30-23:30 10% 7.6kW, 02:00-04:00 100% 3kW"; nel servizio valgono anche
# "22:30_23:30_10|7.6", "22:30_23:30_0|10|7.6" (come lo rilegge il gateway) e
# "22:30_23:30_10_7.6". Al massimo 3 fasce per tipo, come le altre.
# Il formato dell'API è in payload.py.
MAX_FORCED_POWER = 20  # kW, solo per scartare errori di battitura (W invece di kW)

_FORCED_TEXT = re.compile(
    r"(\d{1,2}:\d{2})\s*[-_]\s*(\d{1,2}:\d{2})\s*[\s_]\s*(\d{1,3})\s*%?\s*[\s_]\s*"
    r"(\d+(?:[.,]\d+)?)\s*(?:kw)?",
    re.IGNORECASE,
)
_FORCED_WINDOW = r"\s*\d{1,2}:\d{2}\s*-\s*\d{1,2}:\d{2}\s+\d{1,3}\s*%\s+\d+(?:[.,]\d+)?\s*[kK][wW]\s*"
FORCED_TEXT_PATTERN = rf"^(|{_FORCED_WINDOW}(,{_FORCED_WINDOW}){{0,{MAX_TOU_SLOTS - 1}}})$"


def _minutes(value):
    hours, minutes = value.split(":")
    return int(hours) * 60 + int(minutes)


def _pipe_to_text(chunk):
    """"HH:MM_HH:MM_soc|potenza" o, come lo rilegge il gateway,
    "HH:MM_HH:MM_prezzo|soc|potenza" -> "HH:MM-HH:MM soc% potenzakW"."""
    fields = chunk.strip().split("_", 2)
    if len(fields) != 3 or "|" not in fields[2]:
        return chunk
    parts = [part.strip() for part in fields[2].split("|")]
    if len(parts) == 3:
        parts = parts[1:]
    if len(parts) != 2:
        return chunk
    return f"{fields[0]}-{fields[1]} {parts[0]}% {parts[1]}kW"


def _forced_slot(name, chunk):
    match = _FORCED_TEXT.fullmatch(_pipe_to_text(chunk).strip())
    if not match:
        raise ServiceValidationError(
            f"{name}: non capisco '{chunk}'. Scrivi le fasce così: "
            "22:30-23:30 10% 7.6kW (orari, SoC a cui fermarsi, potenza) "
            "oppure 22:30_23:30_10|7.6"
        )
    start, end, soc, power = match.groups()
    start = f"{int(start.split(':')[0]):02d}:{start.split(':')[1]}"
    end = f"{int(end.split(':')[0]):02d}:{end.split(':')[1]}"
    for value in (start, end):
        hours, minutes = (int(part) for part in value.split(":"))
        if hours > 24 or minutes > 59 or (hours == 24 and minutes):
            raise ServiceValidationError(f"{name}: orario non valido '{value}'")
    if end in ("00:00", "24:00"):
        end = "23:59"
    if _minutes(end) <= _minutes(start):
        raise ServiceValidationError(
            f"{name}: la fascia {start}-{end} deve finire dopo l'inizio, nello stesso giorno"
        )
    soc = int(soc)
    if soc > 100:
        raise ServiceValidationError(f"{name}: il SoC deve essere tra 0 e 100 ({soc}%)")
    power = float(power.replace(",", "."))
    if not 0 < power <= MAX_FORCED_POWER:
        raise ServiceValidationError(
            f"{name}: la potenza è in kW, tra 0 e {MAX_FORCED_POWER} ({power:g})"
        )
    return start, end, soc, power


def _check_count(name, slots):
    if len(slots) > MAX_TOU_SLOTS:
        raise ServiceValidationError(
            f"{name}: al massimo {MAX_TOU_SLOTS} fasce, come nell'app EP Cube"
        )


def _check_overlaps(name, slots):
    ordered = sorted(slots, key=lambda slot: _minutes(slot[0]))
    for before, after in zip(ordered, ordered[1:]):
        if _minutes(after[0]) < _minutes(before[1]):
            raise ServiceValidationError(
                f"{name}: le fasce {before[0]}-{before[1]} e {after[0]}-{after[1]} si sovrappongono"
            )


def text_to_forced_list(name, text):
    """Fasce forzate scritte dall'utente -> lista canonica per payload.py."""
    # Virgola fra le fasce, ma anche virgola decimale nella potenza ("2,5kW")
    chunks = re.split(r",\s*(?=\d{1,2}:\d{2})", text or "")
    slots = [_forced_slot(name, chunk) for chunk in chunks if chunk.strip()]
    _check_count(name, slots)
    _check_overlaps(name, slots)
    return [forced_entry(*slot) for slot in slots]


def normalize_forced_list(name, entries):
    """Parametro del servizio: lista di "22:30-23:30 10% 7.6kW", "22:30_23:30_10|7.6",
    "22:30_23:30_0|10|7.6", "22:30_23:30_10_7.6" o di oggetti {start, end, soc, power}."""
    if isinstance(entries, str):
        return text_to_forced_list(name, entries)
    chunks = []
    for entry in entries or []:
        if isinstance(entry, dict):
            try:
                entry = f"{entry['start']}-{entry['end']} {entry['soc']}% {entry['power']}kW"
            except KeyError as err:
                raise ServiceValidationError(
                    f"{name}: ogni fascia vuole start, end, soc e power ({entry})"
                ) from err
        chunks.append(str(entry))
    slots = [_forced_slot(name, chunk) for chunk in chunks]
    _check_count(name, slots)
    _check_overlaps(name, slots)
    return [forced_entry(*slot) for slot in slots]


def forced_list_to_text(entries):
    """["22:30_23:29_0|10|7.6"] -> "22:30-23:29 10% 7.6kW"."""
    texts = []
    for entry in entries or []:
        parsed = parse_forced_entry(entry)
        if parsed:
            start, end, soc, power = parsed
            texts.append(f"{start}-{end} {soc:g}% {power:g}kW")
    return ", ".join(texts)


def forced_slots(coordinator, block="weekdaySchedule"):
    """Fasce forzate di un blocco lette da getSwitchMode: {"charge": [...], "discharge": [...]}."""
    return read_forced_lists((coordinator.data or {}).get("switch_mode"), block)


def forced_available(coordinator):
    return forced_supported((coordinator.data or {}).get("switch_mode"))


async def async_save_forced(hass, entry, coordinator, kind, entries, block="weekdaySchedule"):
    """Salva le fasce forzate di un tipo senza cambiare modalità (onlySave=1)."""
    current = coordinator.data.get("switch_mode")
    if not forced_supported(current):
        raise ServiceValidationError(
            "Questo EP Cube non ha le fasce di carica/scarica forzata (servono il "
            "firmware V1.3.8 o successivo e la Tariffazione dell'app EU)"
        )
    field = FORCED_FLAT_KEYS[block][kind]
    payload = build_switch_mode_payload(
        coordinator.data.get("data", {}), only_save="1", current=current, **{field: entries},
    )
    if not await async_post_switch_mode(hass, entry, payload, f"{field}={entries}"):
        raise HomeAssistantError("Il server EP Cube ha rifiutato le fasce forzate (vedi log)")
    await coordinator.async_request_refresh()
