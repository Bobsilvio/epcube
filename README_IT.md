# EP Cube per Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5?style=flat-square&logo=homeassistantcommunitystore&logoColor=white)](https://hacs.xyz/)
[![Release](https://img.shields.io/github/v/release/Bobsilvio/epcube?style=flat-square)](https://github.com/Bobsilvio/epcube/releases)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.8%2B-18BCF2?style=flat-square&logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![Issues](https://img.shields.io/github/issues/Bobsilvio/epcube?style=flat-square)](https://github.com/Bobsilvio/epcube/issues)

🇬🇧 [English version](README.md)

Porta in Home Assistant il tuo accumulo **EP Cube** (Canadian Solar): batteria, fotovoltaico, rete e consumi di casa, con gli stessi comandi dell'app ufficiale. Usa il cloud dell'app, quindi sul gateway non va installato nulla.

---

## Indice

1. [Funzionalità](#funzionalità)
2. [Requisiti](#requisiti)
3. [Installazione](#installazione)
4. [Configurazione](#configurazione)
5. [Comandi](#comandi)
6. [Tariffazione (fasce orarie)](#tariffazione-fasce-orarie)
7. [Tariffa dinamica](#tariffa-dinamica)
8. [Override batteria](#override-batteria)
9. [Aggiornamento firmware](#aggiornamento-firmware)
10. [Dashboard Energia](#dashboard-energia)
11. [Azioni e automazioni](#azioni-e-automazioni)
12. [Sensori](#sensori)
13. [Compatibilità](#compatibilità)
14. [Risoluzione problemi](#risoluzione-problemi)
15. [Sostieni il progetto](#sostieni-il-progetto)

---

## Funzionalità

| | |
|---|---|
| 📊 **Dati live** | Potenza di fotovoltaico, rete, batteria e casa, SoC, presenza rete, ogni 5 s |
| 🔋 **Energia batteria misurata** | Carica e scarica di oggi e totali, pronte per la dashboard Energia |
| 🎛️ **Impostazioni dell'app** | Modalità, riserve, ricarica da rete, modalità invernale, vigilanza meteo, luce indicatore… |
| 🕒 **Tariffazione** | Fasce feriali scritte come testo (`08:00-13:00, 20:00-23:00`) più un prezzo per tipo; weekend e ora legale via azione |
| ⚡ **Override batteria** | Forza carica, forza scarica o mantieni per un certo tempo, con ripristino automatico |
| 💶 **Tariffa dinamica** | Prezzo target di acquisto e di vendita (account che la prevedono) |
| 🛰️ **Firmware** | Vedi e installa gli aggiornamenti da Home Assistant, con controlli di sicurezza |
| 🩺 **Diagnostica** | Avvisi, guasti, blackout, Wi-Fi, meteo, file diagnostico scaricabile |
| 🌍 **Regioni** | EU (compreso UK), US, JP · italiano e inglese |

---

## Requisiti

- Home Assistant **2024.8** o successivo
- Un **account dell'app EP Cube** con l'impianto già configurato nell'app
- La **regione** dell'account: EU (Europa e UK), US o JP. Un account esiste in una sola regione

---

## Installazione

**HACS (consigliato)**

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bobsilvio&repository=epcube&category=integration)

1. HACS → repository personalizzati → `https://github.com/Bobsilvio/epcube` (tipo *Integrazione*)
2. Installa **EPCube** e riavvia Home Assistant

**Manuale**: copia `custom_components/epcube` in `config/custom_components` e riavvia.

---

## Configurazione

1. **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → EP Cube**
2. Scegli **Email e password** (consigliato), la regione e inserisci le credenziali dell'app

Home Assistant accede da solo e rinnova il token quando scade. Resta disponibile *Incolla un token*, ma un token incollato non si rinnova: quando scade, Home Assistant chiede email e password.

**Opzioni** (**⋮ → Opzioni**): intervallo di lettura (predefinito 5 s), credenziali e contatori annuali / mensili / totali (spenti di default).

| Dato | Aggiornamento |
|---|---|
| Potenze, SoC, presenza rete, energia di oggi, modalità, riserve, fasce orarie | ogni 5 s (o l'intervallo scelto) |
| Carica / scarica batteria | ogni 10 min |
| Firmware, avvisi, guasti, blackout, meteo, Wi-Fi | ogni 15 min, o subito con **Controlla aggiornamenti** |

---

## Comandi

Nella pagina del dispositivo (**Impostazioni → Dispositivi e servizi → EP Cube**, sezione *Configurazione*). Le impostazioni che il tuo impianto non ha non vengono create o risultano non disponibili, come nell'app.

| Entità | Cosa fa |
|---|---|
| **Modalità** | Autoconsumo · Tariffazione · Backup · Tariffa dinamica (se l'account la prevede) |
| **Riserva SOC autoconsumo** / **Riserva SOC back-up** | Livello minimo della batteria in ciascuna modalità |
| **SOC dinamico** | La riserva della modalità attiva |
| **Consentire la ricarica tramite rete** | La batteria può caricarsi dalla rete (Tariffazione, Backup) |
| **Orari costo alto / normale / basso** e **Prezzo …** | Fasce della [Tariffazione](#tariffazione-fasce-orarie) |
| **Prezzo target** / **Prezzo target di vendita** | Soglie della [Tariffa dinamica](#tariffa-dinamica) |
| **Override batteria**, **SoC obiettivo override**, **Durata override** | [Override batteria](#override-batteria) |
| **Modalità invernale** + **SoC obiettivo modalità invernale** | Protegge la batteria d'inverno (solo dove l'app la mostra) |
| **SoC sleep mode** | Livello a cui il sistema va in basso consumo |
| **Notifica off-grid** + **SoC notifica off-grid** | Notifica dell'app durante i blackout |
| **SoC riserva EV/grandi carichi** | Riserva per l'uscita EV / grandi carichi |
| **Vigilanza meteo**, **Luce indicatore**, **Aggiornamento remoto del firmware** | Gli stessi interruttori dell'app |
| **Aggiornamento firmware** | Firmware installato / disponibile, [installazione](#aggiornamento-firmware) |
| **Controlla aggiornamenti** | Legge subito firmware, avvisi e blackout |

Ogni scrittura rimanda la configurazione completa, come fa l'app: cambiare un valore non azzera gli altri. Se l'installatore ha bloccato una funzione, l'entità mostra un errore invece di fingere che abbia funzionato.

---

## Tariffazione (fasce orarie)

La batteria si carica quando l'energia costa poco e alimenta la casa quando costa tanto.

### Dall'interfaccia (giorni feriali)

| Entità | Contenuto |
|---|---|
| **Orari costo alto**, **Orari costo normale**, **Orari costo basso** | Le fasce, es. `08:00-13:00, 20:00-23:00` |
| **Prezzo costo alto**, **Prezzo costo normale**, **Prezzo costo basso** | Prezzo al kWh, uguale per tutte le fasce di quel tipo |

1. Scrivi gli orari di ogni tipo: fino a **3 fasce**, separate da virgola. Casella vuota = nessuna fascia di quel tipo
2. Imposta i prezzi (facoltativo). Un prezzo scelto prima degli orari viene ricordato e applicato alla prima fascia
3. **Modalità → Tariffazione**

Salvare fasce o prezzi **non cambia mai modalità**: preparali e passa alla Tariffazione quando vuoi. Una fascia che finisce a mezzanotte si scrive `23:00-00:00` (viene inviata come `23:59`, come fa l'app).

### Weekend, ora legale, giorni attivi

Non sono nell'interfaccia: usa l'azione `epcube.set_tou_schedule`. Qui ogni fascia è `"HH:MM_HH:MM_prezzo"`:

```yaml
action: epcube.set_tou_schedule
data:
  peak_times: ["08:00_13:00_0.31", "20:00_23:00_0.31"]
  off_peak_times: ["00:00_08:00_0.15", "23:00_24:00_0.15"]
  active_week: [1, 2, 3, 4, 5]
  off_peak_times_non_workday: ["00:00_24:00_0.15"]
  active_week_non_workday: [6, 7]
  switch_to_mode: false   # salva soltanto, la modalità resta quella attuale
```

Altri campi: `mid_peak_times(_non_workday)`, `daylight_*_times`, `daylight_active_week(_non_workday)`, `daylight_saving_time`, `self_consumption_reserve_soc`, `allow_charging_from_grid`. Altri esempi in [ESEMPI_TOU_SERVICE.md](ESEMPI_TOU_SERVICE.md).

### Fasce di carica e scarica forzata

Il firmware V1.3.8 aggiunge due tipi di fascia al piano della Tariffazione: **carica forzata** (la batteria si carica, anche dalla rete, fino a un SoC) e **scarica forzata** (la batteria si scarica, anche verso la rete, fino a un SoC). Valgono solo in modalità **Tariffazione**, come nell'app.

| Entità | Contenuto |
|---|---|
| **Orari carica forzata**, **Orari scarica forzata** | Fasce dei giorni feriali, es. `02:00-05:00 100% 3kW, 13:00-14:00 80% 2kW`: orari, SoC a cui la fascia si ferma, potenza |

La potenza è l'uscita **totale** della batteria: in scarica forzata prima si alimenta la casa, il resto va in rete.

Per weekend e ora legale usa `epcube.set_tou_schedule` con `forced_charge_times`, `forced_discharge_times` e le varianti `_non_workday` / `daylight_`: stesso formato, oppure `"17:00_18:00_20|2.0"` (SoC|potenza; va bene anche `"17:00_18:00_0|20|2.0"`, come lo rilegge il gateway). Al massimo **3 fasce** per tipo. I campi omessi tengono le fasce attuali; `[]` le cancella. Sui gateway senza queste fasce le entità sono non disponibili.

### Leggere la programmazione

I sensori **Fascia costo alto / normale / basso** (giorni lavorativi, fine settimana, ora legale) e **Giorni lavorativi TOU** mostrano cosa c'è davvero sul cloud, comprese le fasce impostate dall'app. Le copie JSON grezze del nuovo editor dell'app (`weekdaySchedule`…) esistono ma sono disattivate di default.

### Da sapere

- Le scritture aggiornano sia le liste piatte delle fasce sia il **piano strutturato** che il firmware V1.3.x applica davvero, mantenendo il formato prezzo usato dal gateway
- Le scritture che non riguardano le **fasce di carica/scarica forzata** le lasciano come sono, comprese quelle impostate dall'app
- **Account US con piani stagionali** (app US, firmware 4.0.8+ o trifase): le entità delle fasce sono non disponibili e la Tariffazione si configura dall'app. Le app EU e JP usano sempre le fasce

---

## Tariffa dinamica

Per gli account a cui l'app EP Cube la offre (UK e alcuni mercati EU).

1. Configura la tariffa una volta nell'app
2. Se vuoi, regola **Prezzo target** (acquisto) e **Prezzo target di vendita**
3. **Modalità → Tariffa dinamica**

Se il cloud non riporta il prezzo target, Home Assistant prova comunque e mostra un errore solo se il server rifiuta.

---

## Override batteria

Forza la batteria per un certo tempo, ad esempio per tenerla carica prima di un temporale. Funziona in modalità **Autoconsumo**.

1. Imposta **SoC obiettivo override** e **Durata override** (minuti, 0 = finché non annulli)
2. Scegli un'azione in **Override batteria**:

| Scelta | Effetto |
|---|---|
| **Forza carica** | Smette di scaricare e carica dal fotovoltaico (non dalla rete) fino all'obiettivo |
| **Forza scarica** | Alimenta la casa fino all'obiettivo |
| **Mantieni** | Tiene il livello attuale |
| **Nessuno** | Annulla subito |

Alla fine la riserva precedente torna da sola, anche dopo un riavvio.

### Carica/scarica forzata adesso (anche con la rete)

L'override qui sopra sposta solo la riserva di Autoconsumo: non carica mai dalla rete e non immette. Con il firmware V1.3.8 le azioni `epcube.tou_force_charge` e `epcube.tou_force_discharge` usano invece le fasce forzate della Tariffazione:

```yaml
action: epcube.tou_force_discharge
data:
  duration: 60      # minuti, da adesso
  target_soc: 20    # si ferma al 20%
  power: 5          # kW
```

Home Assistant aggiunge al piano di oggi una fascia forzata da adesso per la durata, passa in **Tariffazione** e alla fine rimette il piano e la modalità di prima (anche dopo un riavvio). Le fasce di oggi che si sovrappongono vengono tolte per quel tempo. La fascia non può passare la mezzanotte: si ferma alle 23:59. `epcube.tou_force_stop` la termina prima; il sensore **Carica/scarica forzata TOU** mostra quella in corso.

---

## Aggiornamento firmware

Quando il cloud offre un firmware più recente, **Aggiornamento firmware** lo mostra con il pulsante **Installa** (anche tra gli aggiornamenti di Home Assistant). Invia la stessa richiesta del menu installatore dell'app.

Prima di partire Home Assistant verifica che il gateway sia online, senza guasti o protezioni, con batteria almeno al **30%**, e che la versione offerta sia davvero **più recente** di quella installata. Se un controllo fallisce non viene inviato nulla e il messaggio spiega perché.

> ⚠️ L'aggiornamento **non si può annullare** e dura 15–50 minuti. Tieni il gateway alimentato e online finché non ha finito.

---

## Dashboard Energia

**Impostazioni → Dashboard → Energia**:

| Voce | Sensore |
|---|---|
| Produzione solare | **Energia Fotovoltaico Giornaliera** |
| Consumo dalla rete | **Energia Prelevata da Rete** |
| Immissione in rete | **Energia Immessa in Rete** |
| Batteria in / out | **Totale Energia Accumulata** / **Totale Energia Erogata** |

---

## Azioni e automazioni

Tutti i comandi funzionano con le azioni standard (`select.select_option`, `number.set_value`, `text.set_value`, `switch.turn_on`). Opzioni di **Modalità**: `self_consumption`, `time_of_use`, `backup`, `dynamic_tariff`.

| Azione | Cosa fa |
|---|---|
| `epcube.set_operating_mode` | Modalità e riserva in una sola chiamata |
| `epcube.set_tou_schedule` | Tutte le fasce, weekend e ora legale compresi ([sopra](#weekend-ora-legale-giorni-attivi)) |
| `epcube.force_charge` / `force_discharge` / `hold_battery` | Override batteria con SoC e durata |
| `epcube.clear_battery_override` | Termina l'override e ripristina la riserva |
| `epcube.tou_force_charge` / `tou_force_discharge` | Carica/scarica forzata da adesso, anche con la rete, tramite una fascia forzata TOU (firmware V1.3.8) |
| `epcube.tou_force_stop` | Termina la fascia forzata e ripristina piano e modalità |
| `epcube.check_wallbox_support` | Verifica se il firmware del gateway implementa la funzione wallbox |

```yaml
# Alle 18:00 tieni la batteria carica per 2 ore
triggers:
  - trigger: time
    at: "18:00:00"
actions:
  - action: epcube.hold_battery
    data:
      duration: 120
```

```yaml
# Notifica in caso di blackout
triggers:
  - trigger: state
    entity_id: binary_sensor.epcube_off_grid
    to: "on"
actions:
  - action: notify.notify
    data:
      message: "Blackout: EP Cube sta andando a batteria"
```

Dal cloud, un blackout e un interruttore scattato tra rete ed EP Cube sembrano la stessa cosa.

---

## Sensori

| Gruppo | Sensori principali |
|---|---|
| **Batteria** | SoC, potenza, stato, energia accumulata, carica / scarica di oggi e totali |
| **Fotovoltaico** | Potenza, energia giornaliera, tensione / corrente / potenza per stringa |
| **Rete** | Potenza (per fase sui trifase), energia prelevata / immessa, blackout |
| **Casa** | Carico totale, carichi backup e principali, EV / grandi carichi |
| **Ieri e guadagni** | Prodotta, prelevata, immessa, consumata; guadagno di oggi / mese / ieri |
| **Tariffazione** | Fasce per tipo (feriali, fine settimana, ora legale), giorni attivi |
| **Diagnostica** | Firmware, Wi-Fi, ultimo avviso / guasto / blackout, meteo, seriali |
| **Binary sensor** | Rete, Off-grid (blackout), Modalità invernale attiva |

I sensori di carica/scarica batteria hanno l'attributo `source`: `measured` (serie di potenza a 5 minuti del gateway) o `estimated` (ricavata dall'energia accumulata quando la serie manca).

<details>
<summary>Codici numerici</summary>

| Campo | Valore | Significato |
|---|---|---|
| `workStatus` | 1 / 2 / 3 | Autoconsumo / Tariffazione / Backup |
| | 6 | Programma del gestore (sola lettura) |
| `systemStatus` | 2 / 4 / 6 | Inattivo / In funzione / Basso consumo |
| | 1 / 7 | Guasto / Protezione |
| `status` | 0 / 1 | Blackout / Collegato alla rete |
| `isOnline` | 0 / 1 | Gateway offline / online |
| `isAlert`, `isFault` | 0 / 1 | Nessuno / Presente |
| `backupLoadsMode` | 0 / 1 | Backup parziale / Tutta la casa |
| `networking` | 1 / 3 | Wi-Fi / 4G |
| `winterProtect` | 85 / 170 | Spenta / Accesa |
| `gridPowerFailureNum` | contatore | +1 ogni volta che la rete ritorna |

</details>

---

## Compatibilità

| Situazione | Comportamento |
|---|---|
| Firmware **V1.3.x** (piano TOU strutturato) | Fasce scritte come liste piatte **e** come piano strutturato, formato prezzo del gateway mantenuto |
| Account **US** con piani TOU stagionali | Entità delle fasce non disponibili; si configura dall'app |
| Canale installatore che offre un firmware più vecchio | Non mostrato come aggiornamento |
| Nessuna serie di potenza batteria (alcuni sistemi **JP**) | Carica/scarica usano la stima (`source: estimated`) |
| Backend che ignora "solo salva" | Salvare le fasce invia la modalità attuale, quindi la modalità non cambia mai a sorpresa |

---

## Risoluzione problemi

| Problema | Soluzione |
|---|---|
| Accesso rifiutato / "Token scaduto" subito dopo la configurazione | Quasi sempre la regione sbagliata: prova EU, US, JP |
| Un comando mostra un errore | Leggi il messaggio: modalità sbagliata, funzione bloccata dall'installatore, prezzo target mancante… |
| Fasce accettate ma non applicate | Aggiorna all'ultima versione e controlla le fasce nell'app |
| Entità della Tariffazione non disponibili | Account US con piani stagionali: usa l'app |
| Carica/scarica batteria ferme a 0 | Aggiorna: i sensori passano alla stima |
| Altro | Apri una [issue](https://github.com/Bobsilvio/epcube/issues) allegando il file diagnostico |

**File diagnostico**: **EP Cube → ⋮ → Scarica dati diagnostici** (credenziali, seriali e posizione oscurati).

**Log di debug**:

```yaml
logger:
  logs:
    custom_components.epcube: debug
```

---

## Sostieni il progetto

Se questa integrazione ti è utile, puoi offrirmi un caffè ☕

[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=for-the-badge&logo=kofi&logoColor=white)](https://ko-fi.com/silviosmart)
[![PayPal](https://img.shields.io/badge/Donate-PayPal-%2300457C?style=for-the-badge&logo=paypal&logoColor=white)](https://www.paypal.com/donate/?hosted_button_id=Z6KY9V6BBZ4BN)

[![TikTok](https://img.shields.io/badge/TikTok-%23000000?style=for-the-badge&logo=tiktok&logoColor=white)](https://www.tiktok.com/@silviosmartalexa)
[![Instagram](https://img.shields.io/badge/Instagram-%23E1306C?style=for-the-badge&logo=instagram&logoColor=white)](https://www.instagram.com/silviosmartalexa)
[![YouTube](https://img.shields.io/badge/YouTube-%23FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://www.youtube.com/@silviosmartalexa)

---

## Disclaimer

Non affiliato né approvato da EP Cube o Canadian Solar. L'API cloud non è documentata e può cambiare senza preavviso: usala a tuo rischio.
