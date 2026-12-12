# EP Cube per Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5?style=flat-square&logo=homeassistantcommunitystore&logoColor=white)](https://hacs.xyz/)
[![Release](https://img.shields.io/github/v/release/Bobsilvio/epcube?style=flat-square)](https://github.com/Bobsilvio/epcube/releases)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.8%2B-18BCF2?style=flat-square&logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![Issues](https://img.shields.io/github/issues/Bobsilvio/epcube?style=flat-square)](https://github.com/Bobsilvio/epcube/issues)

🇬🇧 [English version](README.md)

Porta in Home Assistant il tuo accumulo **EP Cube** (Canadian Solar): batteria, fotovoltaico, rete e consumi di casa, con gli stessi comandi dell'app ufficiale. Usa lo stesso cloud dell'app, quindi sul gateway non va installato nulla.

---

## Indice

- [Funzionalità](#funzionalità)
- [Requisiti](#requisiti)
- [Installazione](#installazione)
- [Configurazione](#configurazione)
- [Comandi](#comandi)
  - [Tariffazione (fasce orarie)](#tariffazione-fasce-orarie)
  - [Tariffa dinamica](#tariffa-dinamica)
  - [Override batteria](#override-batteria)
  - [Aggiornamento firmware](#aggiornamento-firmware)
- [Dashboard Energia](#dashboard-energia)
- [Automazioni e azioni](#automazioni-e-azioni)
- [Sensori](#sensori)
- [Note di compatibilità](#note-di-compatibilità)
- [Risoluzione problemi](#risoluzione-problemi)
- [Sostieni il progetto](#sostieni-il-progetto)

---

## Funzionalità

- 📊 **Dati live ogni 5 secondi**: potenza di fotovoltaico, rete, batteria e casa, SoC, presenza rete
- 🔋 **Energia batteria misurata**: carica e scarica di oggi e totali, pronte per la dashboard Energia
- 🎛️ **Controllo completo senza YAML**: modalità, riserve, ricarica da rete, modalità invernale, vigilanza meteo
- 🕒 **Fasce della Tariffazione** scritte come testo (`08:00-13:00, 20:00-23:00`)
- ⚡ **Override batteria**: forza carica, forza scarica o mantieni per un certo tempo, con ripristino automatico
- 💶 **Tariffa dinamica** con prezzo target di acquisto e di vendita (account EU / UK che la prevedono)
- 🛰️ **Aggiornamenti firmware installati da Home Assistant**, con controlli di sicurezza
- 🩺 **Diagnostica**: avvisi e guasti, blackout, Wi-Fi, meteo
- 🌍 Server EU (compreso UK), US e JP, traduzioni italiano e inglese

---

## Requisiti

- Home Assistant **2024.8** o successivo
- Un **account dell'app EP Cube** (email e password) con l'impianto già configurato nell'app
- La **regione** dell'account: EU (Europa e UK), US o JP. Un account esiste in una sola regione

---

## Installazione

### HACS (consigliato)

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bobsilvio&repository=epcube&category=integration)

1. In HACS aggiungi il repository personalizzato `https://github.com/Bobsilvio/epcube` (tipo *Integrazione*)
2. Installa **EPCube** e riavvia Home Assistant

### Manuale

Copia `custom_components/epcube` nella cartella `custom_components` della configurazione di Home Assistant e riavvia.

---

## Configurazione

1. **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → EP Cube**
2. Scegli la regione e inserisci **email e password dell'app EP Cube**

L'accesso si rinnova da solo: non serve mai incollare un token.

Da **⋮ → Opzioni** puoi cambiare l'intervallo di lettura (predefinito 5 secondi) e attivare i contatori annuali, mensili e totali.

### Ogni quanto si aggiornano i valori

| Dato | Frequenza |
|---|---|
| Potenze (fotovoltaico, rete, casa, batteria), SoC, presenza rete | ogni 5 s (o quanto impostato) |
| Energia di oggi e di ieri, modalità, riserve, fasce orarie | ogni 5 s |
| **Carica e scarica batteria** | ogni 10 minuti |
| Firmware, avvisi e guasti, blackout, meteo, Wi-Fi | ogni 15 minuti, o subito con **Controlla aggiornamenti** |

---

## Comandi

Tutti i comandi sono nella pagina del dispositivo (**Impostazioni → Dispositivi e servizi → EP Cube**, sezione *Configurazione*) e si possono mettere in qualsiasi dashboard.

| Entità | Cosa fa |
|---|---|
| **Modalità** | Autoconsumo, Tariffazione, Backup, e Tariffa dinamica se l'account la prevede |
| **Riserva SOC autoconsumo** | In Autoconsumo la batteria non scende mai sotto questo livello |
| **Riserva SOC back-up** | In Backup la batteria tiene questa carica per i blackout |
| **Consentire la ricarica tramite rete** | Permette di caricare la batteria dalla rete (Tariffazione e Backup) |
| **Orari costo alto / normale / basso** e **Prezzo …** | Le fasce della Tariffazione, [vedi sotto](#tariffazione-fasce-orarie) |
| **Prezzo target / Prezzo target di vendita** | Soglie della tariffa dinamica, [vedi sotto](#tariffa-dinamica) |
| **Override batteria** | Forza carica, forza scarica o mantieni, [vedi sotto](#override-batteria) |
| **Modalità invernale**, **Vigilanza meteo**, **Luce indicatore**, … | Gli stessi interruttori delle impostazioni dell'app |
| **Aggiornamento firmware** | Mostra il firmware installato e quello disponibile e lo installa, [vedi sotto](#aggiornamento-firmware) |
| **Controlla aggiornamenti** | Rilegge subito firmware, avvisi e blackout |

Cambiare un valore non azzera mai gli altri: ogni scrittura rimanda l'intera configurazione, come fa l'app. Se l'installatore ha bloccato una funzione (ad esempio la ricarica da rete), l'entità segnala l'errore invece di fingere che abbia funzionato.

### Tariffazione (fasce orarie)

La batteria si carica quando l'energia costa poco e alimenta la casa quando costa tanto.

1. Per ogni tipo di fascia (costo alto, normale, basso) scrivi gli orari in **Orari …**, separati da virgola:

   ```
   08:00-13:00, 20:00-23:00
   ```

   Al massimo 3 fasce per tipo. Per togliere tutte le fasce di un tipo, svuota la casella. Una fascia che finisce a mezzanotte si può scrivere `23:00-00:00`: viene inviata come `23:00-23:59`, come fa l'app.
2. Se vuoi, imposta il prezzo in **Prezzo …** (vale per tutte le fasce di quel tipo).
3. Scegli **Modalità → Tariffazione**.

Salvare orari e prezzi **non** cambia modalità: puoi prepararli prima e passare alla Tariffazione quando vuoi.

Queste entità riguardano i giorni feriali (lunedì–venerdì). Le fasce del fine settimana e dell'ora legale si impostano dall'app o con l'azione `epcube.set_tou_schedule` ([esempi](ESEMPI_TOU_SERVICE.md)).

> Se il tuo EP Cube usa i **piani stagionali** dell'app (firmware 4.0.8 o successivo), queste entità risultano non disponibili e la Tariffazione si configura solo dall'app.

### Tariffa dinamica

Disponibile quando l'app EP Cube la offre per il tuo account (UK e alcuni mercati EU).

1. Configura la tariffa una volta nell'app EP Cube
2. Se vuoi, regola **Prezzo target** (acquisto) e **Prezzo target di vendita** da Home Assistant
3. Scegli **Modalità → Tariffa dinamica**

Se il cloud non riporta il prezzo target, Home Assistant prova comunque il cambio e mostra un errore chiaro solo se il server lo rifiuta.

### Override batteria

Forza la batteria per un certo tempo, ad esempio per tenerla carica prima di un temporale.

1. Imposta **SoC obiettivo override** e **Durata override** (minuti; 0 = finché non annulli)
2. Scegli cosa fare in **Override batteria**:

| Scelta | Cosa succede |
|---|---|
| **Forza carica** | Smette di scaricare e carica dal fotovoltaico fino al SoC obiettivo (non dalla rete) |
| **Forza scarica** | La batteria può alimentare la casa fino al SoC obiettivo |
| **Mantieni** | La batteria resta al livello attuale |
| **Nessuno** | Annulla subito |

Funziona in modalità **Autoconsumo**. Quando finisce torna da sola la riserva precedente, anche se nel frattempo Home Assistant si riavvia.

### Aggiornamento firmware

Quando il cloud EP Cube offre un firmware più recente, l'entità **Aggiornamento firmware** lo mostra e compare il pulsante **Installa**, anche tra gli aggiornamenti di Home Assistant. Non serve l'installatore: viene inviata la stessa richiesta del menu installatore dell'app.

Prima di partire Home Assistant controlla che:

- il gateway sia collegato al cloud;
- non ci siano guasti o protezioni attive;
- la batteria sia almeno al **30%**, così il gateway resta acceso anche se manca la rete;
- il cloud offra ancora una versione **più recente** di quella installata.

Se un controllo non passa non viene inviato nulla e il messaggio dice perché. Durante l'aggiornamento l'entità risulta *in corso* finché il gateway non ne conferma la fine.

> ⚠️ L'aggiornamento **non si può annullare** e dura 15–50 minuti. Tieni il gateway acceso e in rete e non spegnerlo finché non ha finito.

---

## Dashboard Energia

In **Impostazioni → Dashboard → Energia**:

| Voce | Sensore |
|---|---|
| Produzione solare | **Energia Fotovoltaico Giornaliera** |
| Consumo dalla rete | **Energia Prelevata da Rete** |
| Immissione in rete | **Energia Immessa in Rete** |
| Energia in ingresso alla batteria | **Totale Energia Accumulata** |
| Energia in uscita dalla batteria | **Totale Energia Erogata** |

---

## Automazioni e azioni

Ogni comando funziona nelle automazioni come qualsiasi entità (`select.select_option`, `number.set_value`, `text.set_value`). Le opzioni di **Modalità** sono `self_consumption`, `time_of_use`, `backup` e `dynamic_tariff`.

Azioni dedicate:

| Azione | Cosa fa |
|---|---|
| `epcube.force_charge`, `epcube.force_discharge`, `epcube.hold_battery` | Override batteria con SoC e durata scritti nell'automazione |
| `epcube.clear_battery_override` | Termina l'override e ripristina la riserva |
| `epcube.set_operating_mode` | Cambia modalità e riserva in un colpo solo |
| `epcube.set_tou_schedule` | Imposta tutte le fasce, fine settimana e ora legale compresi ([esempi](ESEMPI_TOU_SERVICE.md)). Con `switch_to_mode: false` salva solo le fasce e lascia la modalità attuale |
| `epcube.check_wallbox_support` | Controlla se il firmware del gateway implementa davvero la funzione wallbox |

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
# Avviso di blackout
triggers:
  - trigger: state
    entity_id: binary_sensor.epcube_off_grid
    to: "on"
actions:
  - action: notify.notify
    data:
      message: "Blackout: EP Cube sta andando a batteria"
```

Visti dal cloud, un blackout e un interruttore scattato tra la rete e l'EP Cube sono uguali.

---

## Sensori

| Gruppo | Sensori |
|---|---|
| **Batteria** | SoC, potenza, stato (in carica / in scarica / ferma), energia accumulata, carica e scarica di oggi e totali |
| **Fotovoltaico** | Potenza ed energia giornaliera, tensione e corrente di ogni stringa |
| **Rete** | Potenza (per fase sui trifase), energia prelevata e immessa, presenza rete, blackout |
| **Casa** | Consumo totale, carichi backup e non backup, EV / grandi carichi |
| **Ieri** | Energia prodotta, prelevata, immessa e consumata, guadagno |
| **Diagnostica** | Firmware, Wi-Fi, ultimo avviso e guasto, ultimo blackout, meteo, numeri di serie |

I sensori della batteria hanno l'attributo `source`: `measured` quando i valori vengono dalla serie di potenza a 5 minuti del gateway, `estimated` quando il cloud non la fornisce e il valore si ricava dalle variazioni dell'energia accumulata.

<details>
<summary>Cosa significano i codici numerici</summary>

| Campo | Valore | Significato |
|---|---|---|
| Modalità (`workStatus`) | 1 / 2 / 3 | Autoconsumo / Tariffazione / Backup |
| | 6 | Programma del gestore, non modificabile |
| Stato sistema (`systemStatus`) | 2 | In attesa (un minuto al risveglio) |
| | 4 | In funzione |
| | 6 | Basso consumo: di notte, batteria al minimo |
| | 1 / 7 | Guasto / Protezione |
| `status` | 0 / 1 | Blackout / Collegato alla rete |
| `isOnline` | 0 / 1 | Gateway offline / collegato al cloud |
| `isAlert`, `isFault` | 0 / 1 | Niente / Avviso o guasto presente |
| `gridLight` | 0 / 1 | Rete assente / presente |
| `backupLoadsMode` | 0 / 1 | Backup parziale / Backup di tutta la casa |
| `networking` | 1 / 3 | Wi-Fi / 4G |
| Modalità invernale (`winterProtect`) | 85 / 170 | Spenta / Accesa |
| Blackout (`gridPowerFailureNum`) | contatore | Aumenta di uno quando la rete torna |

</details>

---

## Note di compatibilità

| Situazione | Comportamento |
|---|---|
| Firmware **V1.3.x** con piani TOU strutturati | Le fasce vengono scritte sia come liste piatte sia nel piano strutturato che il cloud applica, mantenendo il formato del prezzo del gateway |
| Canale installatore che offre un firmware più vecchio di quello installato | Non viene mostrato come aggiornamento |
| Firmware **4.0.8+** con piani stagionali | Le fasce sono in sola lettura: si configurano dall'app |
| Server che non invia la serie di potenza della batteria (alcuni impianti **JP**) | Carica e scarica batteria passano alla stima (`source: estimated`) |
| Backend che ignora "solo salvataggio" | Salvando le fasce senza cambiare modalità si rimanda la modalità attuale, così non cambia a sorpresa |

---

## Risoluzione problemi

| Problema | Cosa fare |
|---|---|
| "Token scaduto" subito dopo la configurazione | Quasi sempre è la regione sbagliata: prova EU, US e JP |
| Un comando segnala un errore | Leggi il messaggio: di solito dice il motivo (modalità sbagliata, funzione bloccata dall'installatore, prezzo target mancante) |
| Le fasce vengono accettate ma non cambia nulla | Aggiorna all'ultima versione (correzione per firmware V1.3.x) e controlla le fasce nell'app |
| Carica/scarica batteria ferme a 0 | Aggiorna all'ultima versione: i sensori passano alla stima quando il cloud non ha la serie misurata |
| Altro | Apri una [issue](https://github.com/Bobsilvio/epcube/issues) allegando il file di diagnostica |

**File di diagnostica**: **Impostazioni → Dispositivi e servizi → EP Cube → ⋮ → Scarica diagnostica**. Credenziali, numeri di serie e posizione vengono oscurati.

**Log di debug**:

```yaml
logger:
  logs:
    custom_components.epcube: debug
```

---

## Sostieni il progetto

Se l'integrazione ti è utile, puoi offrirmi un caffè ☕

[![Ko-fi](https://img.shields.io/badge/Ko--fi-Sostieni-FF5E5B?style=for-the-badge&logo=kofi&logoColor=white)](https://ko-fi.com/silviosmart)
[![PayPal](https://img.shields.io/badge/Dona-PayPal-%2300457C?style=for-the-badge&logo=paypal&logoColor=white)](https://www.paypal.com/donate/?hosted_button_id=Z6KY9V6BBZ4BN)

[![TikTok](https://img.shields.io/badge/TikTok-%23000000?style=for-the-badge&logo=tiktok&logoColor=white)](https://www.tiktok.com/@silviosmartalexa)
[![Instagram](https://img.shields.io/badge/Instagram-%23E1306C?style=for-the-badge&logo=instagram&logoColor=white)](https://www.instagram.com/silviosmartalexa)
[![YouTube](https://img.shields.io/badge/YouTube-%23FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://www.youtube.com/@silviosmartalexa)

---

## Avvertenze

Progetto non affiliato né approvato da EP Cube o Canadian Solar. L'API del cloud non è documentata e può cambiare senza preavviso: uso a tuo rischio.
