"""Entità update: firmware del gateway EP Cube, con installazione da Home Assistant.

La versione installata arriva da queryFirmwareInfo (firmwareVersion), quella
disponibile da checkUpgrade (newSoftWareVersion), entrambe già lette negli extras.

L'installazione usa le stesse chiamate dell'app EU (menu installatore, traffico
catturato il 2026-10-24, vedi docs/APPUNTI.md):
- POST /device/submitUpgrade {devId, type "2", forcedUpgrade "1", createSource "2"}
  avvia l'OTA: il cloud spinge il firmware al gateway via MQTT;
- GET /device/checkUpgradeResult?devId=&type=2 risponde status "0" finché
  l'aggiornamento è in corso e "1" quando è finito (circa 15 minuti);
- durante l'OTA checkUpgrade risponde status "2" con startTime.

L'aggiornamento non si annulla e il gateway deve restare in rete e alimentato:
prima di avviarlo si controllano gateway online, assenza di guasti, SoC minimo e
che la versione offerta sia davvero più recente di quella installata.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time

from homeassistant.components.update import UpdateEntity, UpdateEntityFeature
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import async_get, async_submit_upgrade
from .const import DOMAIN
from .entity import bind_entities_to_entry

_LOGGER = logging.getLogger(__name__)

# SoC minimo per avviare l'aggiornamento: l'OTA dura fino a 50 minuti e il
# gateway non deve spegnersi a metà se manca la rete
MIN_INSTALL_SOC = 30
# Controllo dell'avanzamento e tempo massimo di attesa
PROGRESS_INTERVAL = 30  # seconds
PROGRESS_TIMEOUT = 90 * 60  # seconds
# systemStatus del gateway: 1 = guasto, 7 = protezione
FAULT_SYSTEM_STATUS = {"1", "7"}
# checkUpgrade: status "2" = aggiornamento in corso
UPGRADE_RUNNING = "2"
# checkUpgradeResult: "0" = in corso, "1" = completato
RESULT_RUNNING = "0"
RESULT_DONE = "1"


def _version_key(version):
    """"V1.3.8" -> (1, 3, 8); None se non contiene numeri."""
    numbers = re.findall(r"\d+", str(version or ""))
    return tuple(int(n) for n in numbers) if numbers else None


def is_newer(candidate, installed):
    """True solo se candidate è una versione più recente di installed."""
    new, old = _version_key(candidate), _version_key(installed)
    if new is None:
        return False
    if old is None:
        return True
    return new > old


def install_blockers(data):
    """Motivi per cui non è sicuro avviare l'aggiornamento (lista vuota = si può).

    data: dati live del coordinator (chiavi minuscole). Un dato assente non
    blocca: solo un valore letto e sfavorevole.
    """
    reasons = []
    if str(data.get("isonline")) == "0":
        reasons.append("il gateway non è collegato al cloud")
    if str(data.get("isfault")) == "1" or str(data.get("systemstatus")) in FAULT_SYSTEM_STATUS:
        reasons.append("il gateway segnala un guasto o una protezione")
    try:
        soc = float(data.get("batterysoc"))
    except (TypeError, ValueError):
        soc = None
    if soc is not None and soc < MIN_INSTALL_SOC:
        reasons.append(f"batteria al {soc:g}%, serve almeno il {MIN_INSTALL_SOC}%")
    return reasons


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    entities = [EpCubeFirmwareUpdate(coordinator, entry)]
    bind_entities_to_entry(entities, entry)
    async_add_entities(entities)


class EpCubeFirmwareUpdate(CoordinatorEntity, UpdateEntity):
    """Firmware del gateway EP Cube: installato vs disponibile, con installazione."""

    _attr_has_entity_name = True
    _attr_translation_key = "firmware"
    _attr_device_class = None
    _attr_supported_features = UpdateEntityFeature.INSTALL
    _attr_icon = "mdi:cube-outline"

    def __init__(self, coordinator, entry):
        super().__init__(coordinator)
        self.entry = entry
        self._attr_unique_id = "epcube_firmware_update"
        self._attr_device_info = {
            "identifiers": {("epcube", "epcube_device")},
            "name": "EPCUBE",
            "manufacturer": "CanadianSolar",
            "model": "EPCUBE",
        }
        self._installing = False
        self._watch_task = None

    async def async_will_remove_from_hass(self):
        if self._watch_task is not None:
            self._watch_task.cancel()
        await super().async_will_remove_from_hass()

    async def async_update(self):
        """"Controlla aggiornamenti" di Home Assistant: rilegge subito, senza cache."""
        self._state_obj.extras_at = 0.0
        await self.coordinator.async_refresh()

    @property
    def _state_obj(self):
        return self.hass.data[DOMAIN][self.entry.entry_id]["state"]

    def _extras(self):
        return (self.coordinator.data or {}).get("extras") or {}

    def _data(self):
        return (self.coordinator.data or {}).get("data") or {}

    @property
    def installed_version(self):
        firmware = self._extras().get("firmware") or {}
        return firmware.get("firmwareVersion")

    @property
    def latest_version(self):
        """Versione disponibile; se il server non ne propone una più recente, resta l'installata.

        checkUpgrade può restituire un firmware più vecchio di quello installato
        (es. V1.3.0 con V1.3.8 installato, aggiornato fuori dal canale installatore):
        in quel caso non è un aggiornamento.
        """
        upgrade = self._extras().get("upgrade") or {}
        new = upgrade.get("newSoftWareVersion")
        installed = self.installed_version
        return new if is_newer(new, installed) else installed

    @property
    def in_progress(self):
        upgrade = self._extras().get("upgrade") or {}
        return self._installing or str(upgrade.get("status")) == UPGRADE_RUNNING

    @property
    def release_summary(self):
        if self.in_progress:
            return ("Aggiornamento in corso: il gateway deve restare acceso e in rete "
                    "fino alla fine (15-50 minuti).")
        if is_newer(self.latest_version, self.installed_version):
            blockers = install_blockers(self._data())
            text = ("Aggiornamento firmware disponibile. Dura 15-50 minuti e non si "
                    "annulla: il gateway deve restare acceso e in rete.")
            if blockers:
                text += " Ora non si può installare: " + "; ".join(blockers) + "."
            return text
        return None

    async def async_install(self, version, backup, **kwargs):
        if self.in_progress:
            raise HomeAssistantError("Un aggiornamento firmware è già in corso")

        dev_id = self._data().get("devid")
        if not dev_id:
            raise HomeAssistantError("Dati EP Cube non ancora disponibili, riprova tra poco")

        # Stato aggiornato prima di decidere: dati live e offerta del server
        await self.coordinator.async_refresh()
        blockers = install_blockers(self._data())
        if blockers:
            raise HomeAssistantError(
                "Aggiornamento firmware non avviato: " + "; ".join(blockers)
            )

        offer = await async_get(
            self.hass, self.entry,
            f"/device/checkUpgrade?devId={dev_id}&type=2&forcedUpgrade=0",
        )
        if not isinstance(offer, dict):
            raise HomeAssistantError("Il cloud EP Cube non risponde, riprova più tardi")
        if str(offer.get("status")) == UPGRADE_RUNNING:
            raise HomeAssistantError("Un aggiornamento firmware è già in corso")
        target = offer.get("newSoftWareVersion")
        if not is_newer(target, self.installed_version):
            raise HomeAssistantError(
                f"Nessun firmware più recente di {self.installed_version} disponibile"
            )
        if version and version != target:
            raise HomeAssistantError(
                f"Il cloud ora offre {target}, non {version}: ricontrolla e riprova"
            )

        _LOGGER.warning(
            "Avvio aggiornamento firmware EP Cube da %s a %s", self.installed_version, target
        )
        if not await async_submit_upgrade(self.hass, self.entry, dev_id):
            raise HomeAssistantError("Il cloud EP Cube ha rifiutato l'aggiornamento (vedi log)")

        self._installing = True
        self.async_write_ha_state()
        self._watch_task = self.hass.async_create_background_task(
            self._async_watch(dev_id, target), "epcube firmware upgrade"
        )

    async def _async_watch(self, dev_id, target):
        """Segue l'aggiornamento finché il gateway non lo dà per completato."""
        deadline = time.monotonic() + PROGRESS_TIMEOUT
        result = None
        try:
            while time.monotonic() < deadline:
                await asyncio.sleep(PROGRESS_INTERVAL)
                data = await async_get(
                    self.hass, self.entry, f"/device/checkUpgradeResult?devId={dev_id}&type=2"
                )
                result = str((data or {}).get("status")) if isinstance(data, dict) else None
                if result is None or result == RESULT_RUNNING:
                    continue
                break
            if result == RESULT_DONE:
                _LOGGER.warning("Aggiornamento firmware EP Cube a %s completato", target)
            elif result is None or result == RESULT_RUNNING:
                _LOGGER.error(
                    "Aggiornamento firmware EP Cube a %s: nessuna conferma dopo %d minuti, "
                    "controlla nell'app", target, PROGRESS_TIMEOUT // 60,
                )
            else:
                _LOGGER.error(
                    "Aggiornamento firmware EP Cube a %s terminato con stato %s", target, result
                )
        except asyncio.CancelledError:
            # Integrazione scaricata: l'aggiornamento continua sul gateway e
            # dopo il riavvio lo segnala checkUpgrade (status "2")
            self._installing = False
            self._watch_task = None
            raise
        self._installing = False
        self._watch_task = None
        # Rilegge subito firmware e offerta invece di aspettare la cache degli extras
        self._state_obj.extras_at = 0.0
        await self.coordinator.async_refresh()
        self.async_write_ha_state()
