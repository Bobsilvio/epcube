"""Carica o scarica forzata temporanea tramite le fasce forzate della TOU.

Firmware V1.3.8: il piano della Tariffazione ha fasce di carica forzata (anche
dalla rete) e di scarica forzata (anche verso la rete), che l'app imposta a
orari fissi. Qui una forzatura "da adesso per N minuti" diventa una fascia
forzata di oggi, dall'ora attuale alla fine, con la modalità Tariffazione
attiva. Alla scadenza tornano il piano TOU e la modalità di prima.

Dove la nuova fascia si sovrappone ad altre fasce di oggi (di prezzo o
forzate), quelle vengono tolte per la durata della forzatura: la parte già
passata non conta più e quella successiva torna col ripristino.

La forzatura è salvata su disco: se Home Assistant era spento alla scadenza,
il ripristino avviene al riavvio; se fallisce si riprova dopo RESTORE_RETRY.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import logging

from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .api import async_post_switch_mode, async_read_switch_mode_field
from .const import DOMAIN
from .payload import (
    FORCED_CHARGE, FORCED_DISCHARGE, FORCED_FLAT_KEYS, SCHEDULE_BLOCKS,
    build_switch_mode_payload, forced_entry, forced_supported, read_forced_lists,
)

_LOGGER = logging.getLogger(__name__)

STORE_VERSION = 1
RESTORE_RETRY = timedelta(minutes=5)
TOU = "2"
# Come l'editor dell'app (e MAX_TOU_SLOTS in tou.py)
MAX_FORCED_SLOTS = 3


@dataclass(slots=True)
class TouForce:
    kind: str
    start: str
    end: str
    soc: int
    power: float
    ends_at: datetime
    # Liste piatte da rimandare alla fine, modalità e touType di prima
    restore: dict
    work_status: str
    tou_type: str

    def as_dict(self):
        return {
            "kind": self.kind,
            "start": self.start,
            "end": self.end,
            "soc": self.soc,
            "power": self.power,
            "ends_at": self.ends_at.isoformat(),
            "restore": self.restore,
            "work_status": self.work_status,
            "tou_type": self.tou_type,
        }

    @classmethod
    def from_dict(cls, raw):
        if not raw or not raw.get("kind") or not raw.get("ends_at"):
            return None
        return cls(
            kind=raw["kind"],
            start=raw.get("start", ""),
            end=raw.get("end", ""),
            soc=raw.get("soc", 0),
            power=raw.get("power", 0),
            ends_at=dt_util.parse_datetime(raw["ends_at"]),
            restore=raw.get("restore") or {},
            work_status=str(raw.get("work_status", "1")),
            tou_type=str(raw.get("tou_type", "0")),
        )


def _minutes(value):
    hours, minutes = str(value).split(":")[:2]
    return int(hours) * 60 + int(minutes)


def _overlaps(entry, start, end):
    """True se la fascia piatta "HH:MM_HH:MM_..." si sovrappone a start-end."""
    fields = str(entry).split("_", 2)
    try:
        slot_start, slot_end = _minutes(fields[0]), _minutes(fields[1])
    except (IndexError, ValueError):
        return False
    if slot_start == slot_end:
        return False  # segnaposto "00:00_00:00"
    if slot_end < slot_start:
        slot_end += 24 * 60
    return slot_start < _minutes(end) and _minutes(start) < slot_end


def _today_blocks(current, weekday):
    """Blocchi del piano che valgono oggi (giorni della settimana 1-7)."""
    blocks = [
        block
        for block in FORCED_FLAT_KEYS
        if isinstance(current.get(block), dict)
        and weekday in [int(d) for d in current[block].get("activeWeek") or [] if str(d).isdigit()]
    ]
    # Giorni non assegnati a nessun piano: la fascia va in tutti
    return blocks or [block for block in FORCED_FLAT_KEYS if isinstance(current.get(block), dict)]


class TouForceManager:
    def __init__(self, hass, entry, coordinator):
        self.hass = hass
        self.entry = entry
        self.coordinator = coordinator
        self._store = Store(hass, STORE_VERSION, f"{DOMAIN}.{entry.entry_id}.tou_force")
        self.active = None
        self._cancel_timer = None

    async def async_load(self):
        """Riprende una forzatura salvata; se è già scaduta ripristina subito."""
        self.active = TouForce.from_dict(await self._store.async_load())
        if self.active is None:
            return
        if self.active.ends_at <= dt_util.utcnow():
            _LOGGER.info("Forzatura TOU scaduta mentre HA era spento: ripristino")
            try:
                await self.async_stop()
            except HomeAssistantError as err:
                _LOGGER.warning("Ripristino del piano TOU non riuscito: %s", err)
        else:
            self._arm(self.active.ends_at)

    @callback
    def async_unload(self):
        self._disarm()

    async def async_start(self, kind, duration, soc, power):
        data = self._data()
        current = self.coordinator.data.get("switch_mode") or {}
        if not data.get("devid"):
            raise HomeAssistantError("Dati EP Cube non ancora disponibili, riprova tra poco")
        if not forced_supported(current):
            raise ServiceValidationError(
                "Questo EP Cube non ha le fasce di carica/scarica forzata (servono il "
                "firmware V1.3.8 o successivo e la Tariffazione dell'app EU)"
            )
        override = self.hass.data[DOMAIN][self.entry.entry_id].get("override")
        if override is not None and override.active is not None:
            raise ServiceValidationError(
                "C'è un override della riserva attivo: annullalo prima con clear_battery_override"
            )

        now = dt_util.now()
        start = now.strftime("%H:%M")
        end_local = now + duration
        if end_local.date() != now.date() or end_local.strftime("%H:%M") > "23:59":
            end_local = now.replace(hour=23, minute=59, second=0, microsecond=0)
            _LOGGER.warning(
                "La forzatura TOU non può passare la mezzanotte: finisce alle 23:59"
            )
        end = end_local.strftime("%H:%M")
        if _minutes(end) <= _minutes(start):
            raise ServiceValidationError("La forzatura deve durare almeno un minuto prima di mezzanotte")

        if self.active is not None:
            # Nuova forzatura sopra una in corso: si ripristina comunque il piano
            # di prima della prima, non quello con la fascia temporanea
            restore = self.active.restore
            work_status, tou_type = self.active.work_status, self.active.tou_type
            base = self._apply(dict(current), restore)
        else:
            work_status = str(current.get("workStatus", data.get("workstatus", "1")))
            tou_type = str(current.get("touType", data.get("toutype", "0")))
            base = current
            restore = {}

        overrides = {}
        for block in _today_blocks(base, now.isoweekday()):
            band_keys, _ = SCHEDULE_BLOCKS[block]
            forced_now = read_forced_lists(base, block)
            if self.active is None:
                for other in (FORCED_CHARGE, FORCED_DISCHARGE):
                    restore[FORCED_FLAT_KEYS[block][other]] = forced_now[other]
                for key in band_keys:
                    if key in current:
                        restore[key] = list(base.get(key) or [])
            for other in (FORCED_CHARGE, FORCED_DISCHARGE):
                entries = [e for e in forced_now[other] if not _overlaps(e, start, end)]
                if other == kind:
                    if len(entries) >= MAX_FORCED_SLOTS:
                        raise ServiceValidationError(
                            f"Ci sono già {MAX_FORCED_SLOTS} fasce forzate di questo tipo oggi: "
                            "il piano non ne accetta altre, togline una"
                        )
                    entries.append(forced_entry(start, end, soc, power))
                overrides[FORCED_FLAT_KEYS[block][other]] = entries
            for key in band_keys:
                if key in current:
                    overrides[key] = [e for e in base.get(key) or [] if not _overlaps(e, start, end)]

        payload = build_switch_mode_payload(
            data, work_status=TOU, only_save="0", current=current, touType="0", **overrides,
        )
        label = f"forzatura {kind} {start}-{end} {soc}% {power}kW"
        if not await async_post_switch_mode(self.hass, self.entry, payload, label):
            raise HomeAssistantError("Il server EP Cube ha rifiutato la fascia forzata (vedi log)")

        self.active = TouForce(
            kind, start, end, int(soc), float(power),
            dt_util.as_utc(end_local.replace(second=0, microsecond=0) + timedelta(minutes=1)),
            restore, work_status, tou_type,
        )
        await self._store.async_save(self.active.as_dict())
        self._arm(self.active.ends_at)
        self.coordinator.async_update_listeners()
        _LOGGER.info("Forzatura TOU %s %s-%s (SoC %s%%, %s kW)", kind, start, end, soc, power)

        try:
            await self._async_verify(_today_blocks(base, now.isoweekday())[0], kind, start)
        except HomeAssistantError:
            # Fascia non presa: non lasciare il dispositivo in Tariffazione
            try:
                await self.async_stop()
            except HomeAssistantError as err:
                _LOGGER.warning("Ripristino dopo forzatura non applicata: %s", err)
            raise

    async def async_stop(self):
        """Termina la forzatura: rimette piano TOU, modalità e touType di prima."""
        force = self.active
        if force is None:
            return
        self._disarm()
        data = self._data()
        current = (self.coordinator.data or {}).get("switch_mode") or {}
        try:
            if not data.get("devid"):
                raise HomeAssistantError("Dati EP Cube non ancora disponibili")
            payload = build_switch_mode_payload(
                data, work_status=force.work_status, only_save="0", current=current,
                touType=force.tou_type, **force.restore,
            )
            if not await async_post_switch_mode(self.hass, self.entry, payload, "fine forzatura TOU"):
                raise HomeAssistantError("Il server EP Cube ha rifiutato il ripristino (vedi log)")
        except HomeAssistantError:
            _LOGGER.warning("Ripristino del piano TOU non riuscito, riprovo tra %s", RESTORE_RETRY)
            self._arm(dt_util.utcnow() + RESTORE_RETRY)
            raise
        self.active = None
        await self._store.async_remove()
        await self.coordinator.async_request_refresh()
        self.coordinator.async_update_listeners()
        _LOGGER.info("Forzatura TOU %s terminata, piano e modalità %s ripristinati",
                     force.kind, force.work_status)

    def _data(self):
        return (self.coordinator.data or {}).get("data") or {}

    @staticmethod
    def _apply(current, restore):
        """getSwitchMode come sarebbe con le liste di restore (per leggere le fasce di prima)."""
        result = dict(current)
        for block, flat_keys in FORCED_FLAT_KEYS.items():
            if not isinstance(result.get(block), dict):
                continue
            structured = dict(result[block])
            for kind, flat_key in flat_keys.items():
                if flat_key in restore:
                    slots = []
                    for entry in restore[flat_key]:
                        fields = str(entry).split("_", 2)
                        parts = (fields[2] if len(fields) > 2 else "").split("|")
                        slots.append({
                            "startTime": fields[0], "endTime": fields[1],
                            "soc": float(parts[1]) if len(parts) > 1 else 0,
                            "power": float(parts[2]) if len(parts) > 2 else 0,
                        })
                    key = "forcedChargeList" if kind == FORCED_CHARGE else "forcedDischargeList"
                    structured[key] = slots
            result[block] = structured
        for key, value in restore.items():
            if key in current:
                result[key] = value
        return result

    async def _async_verify(self, block, kind, start):
        """Il server dice "Success" anche a ciò che il gateway ignora: rileggo."""
        key = "forcedChargeList" if kind == FORCED_CHARGE else "forcedDischargeList"
        applied = await async_read_switch_mode_field(
            self.hass, self.entry, self._data()["devid"], block,
        )
        await self.coordinator.async_request_refresh()
        if not isinstance(applied, dict):
            return
        if not any(
            isinstance(slot, dict) and slot.get("startTime") == start
            for slot in applied.get(key) or []
        ):
            _LOGGER.warning(
                "Forzatura TOU: il gateway ha accettato la richiesta ma %s.%s non contiene "
                "la fascia delle %s (letto: %s)", block, key, start, applied.get(key),
            )
            raise HomeAssistantError(
                "Il gateway ha accettato la richiesta ma la fascia forzata non risulta salvata"
            )

    @callback
    def _arm(self, ends_at):
        self._disarm()

        async def _expired(_now):
            try:
                await self.async_stop()
            except HomeAssistantError as err:
                _LOGGER.warning("Fine forzatura TOU: %s", err)

        self._cancel_timer = async_track_point_in_utc_time(self.hass, _expired, ends_at)

    @callback
    def _disarm(self):
        if self._cancel_timer is not None:
            self._cancel_timer()
            self._cancel_timer = None
