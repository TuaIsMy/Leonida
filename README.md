# Bot Telegram per Leonida (GTA 6) con AI locale

Bot Telegram che risponde a domande sui luoghi di Leonida. Lo stesso codice gira sul PC Windows
e sul MacBook Air M1 (8 GB): cambia solo il file `.env`.

## Come funziona

1. Scrivi una domanda al bot da Telegram.
2. Il bot cerca nel dataset senza AI (`leonida/search.py`): nome con tolleranza ai refusi,
   sinonimi italiano/inglese, filtro per categoria e zona, "il piu' vicino a X".
3. L'AI locale (Ollama) riformula in italiano **solo** i risultati trovati, per le domande su un
   luogo e per "il piu' vicino". Elenchi, conteggi e soglie del 100% sono scritti senza AI:
   i modelli da 3-4B saltavano voci e alteravano i numeri.
   Se Ollama e' spento il bot manda i risultati grezzi.
4. Se il luogo ha una posizione, il bot manda un ritaglio della mappa con un pin.
   I luoghi senza posizione sono dichiarati "posizione sconosciuta", mai stimati.

Esempi:
- luoghi: `dov'e' il Vice Regal Hotel?`, `negozio di armi a Vice City`, `gun store in Port Gellhorn`,
  `il benzinaio piu' vicino al Vice Regal Hotel`
- collezionabili: `quanti fenicotteri ci sono?`, `il fenicottero piu' vicino al Vice Regal Hotel`,
  `meteoriti a Vice City`, `carte collezionabili a Port Gellhorn`, `la cassaforte piu' vicina a ...`
- attivita': `gare a Mount Kalaga`, `salti acrobatici a Vice Beach`, `dove pesco il tonno`
- caccia: `dove caccio le pantere`, `alligatore albino`, `animali leggendari`
- completamento: `/completamento`, `quante acrobazie servono per il 100%?`
- `/fonti` per le fonti dei dati

## Struttura

```
bot.py                  Telegram + Ollama + configurazione da .env
leonida/data.py         caricamento dati (GTADB/Atlas, Open GTA 6 Map, JSON/GeoJSON generico)
leonida/search.py       ricerca deterministica, filtri, distanze, conteggi
leonida/synonyms.py     categorie, sinonimi IT/EN e nomi di animali (da ampliare a piacere)
leonida/completion.py   soglie per il completamento al 100%
leonida/translate.py    traduzione delle descrizioni inglesi, con cache
scripts/translate_descriptions.py  pre-traduce tutto il dataset
leonida/mapimg.py       ritaglio mappa con pin (Pillow)
scripts/import_atlas.py scarica dati e mappa nella cartella data/
scripts/check_llm.py    prova il modello: token, tempi, memoria
scripts/autostart-windows.ps1  avvio automatico su Windows
leonida/miniapp_export.py  dati per la Mini App: punti, contatori, controllo id, link
miniapp/                pagina della Mini App (HTML/JS, Leaflet 1.9.4 in vendor/)
scripts/build_miniapp.py   genera il sito in build/miniapp/
scripts/deploy_miniapp.py  pubblica il sito sul branch gh-pages (GitHub Pages)
tests/                  test con dati fittizi (pytest); tests/js/ con node --test
```

## Installazione

Serve Python 3.10+, [Ollama](https://ollama.com) e un bot creato con @BotFather.

### Windows (PowerShell)

```powershell
cd D:\git\leonida-bot
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python scripts\import_atlas.py
copy .env.example .env
ollama pull gemma3:4b
python bot.py
```

### MacBook Air M1 (Terminale)

```bash
cd leonida-bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python scripts/import_atlas.py
cp .env.example .env
ollama pull gemma3:4b
python bot.py
```

Nel `.env` metti almeno `TELEGRAM_TOKEN`. Poi scrivi `/start` al bot: ti mostra il tuo ID,
che va in `ALLOWED_USER_IDS` (poi riavvia il bot).

Un token Telegram accetta il polling da **una sola istanza**: se avvii il bot su PC e Mac insieme
ottieni errori `Conflict`. Spegni l'altro o crea un secondo bot con un altro token.

## Dati e coordinate (verificato sul repo Atlas, commit `1929fd5`, 8/12/2026)

- **Dove sono**: `public/assets/street-leonida/maps/gtadb-landmarks-7c64dae.json` nel repo
  `github.com/navanem/gta6-leonida-atlas` (il README del repo ora punta a `lmdatech/gta6-leonida-atlas`).
  `import_atlas.py` lo scarica dal commit fissato e ne controlla lo SHA-256.
- **Formato**: JSON con `source`, `counts` e una lista `landmarks`. Ogni record ha `id`,
  `inGameAddress` ("Nome, Quartiere, Zona"), `inGameCoordinates` (`[x, y]`, `null` o `[]`),
  `tags` (es. `hotel`, `retail`, `#guns`, `#gas`, `unconfirmed`, `demolished`), piu' indirizzo
  e coordinate del luogo reale che lo ha ispirato (ignorati: non sono coordinate di Leonida).
  `load_places()` riconosce questo formato da solo; `FIELD_*` servono solo per dataset generici.
- **Numeri reali**: 5.742 record GTADB, 5.648 con posizione, 94 senza; 1.899 con nome noto e
  3.843 con nome incerto (contengono "?"). Il sito aggiunge 6 regioni e 114 codici casseforti
  (dataset separato, non importato). I numeri "2.204 luoghi / 107 senza posizione" non
  corrispondono a questo snapshot.
- **Regioni**: GTADB non ha un campo regione. Il bot usa le parti dell'indirizzo
  (es. "Vice Beach", "Port Gellhorn", "Vice City") come filtro di zona.
- **Coordinate**: unita' GTADB, x verso est e y verso nord (non pixel, non 0-1, non lat/lng).
  L'Atlas le usa cosi': mondo x = x * 2, mappa y = -y * 2 ("2 metri per unita'", taratura
  arrotondata della community). Per questo le distanze del bot sono "circa N km", in linea d'aria.
- **Immagine della mappa**: `public/assets/gta6-leonida-atlas/basemap.webp`, 10000x10000 px.
  Copre x da -16000 a 4000 e y da 12000 a -8000 (da `metadata.json` e `CANONICAL_BOUNDS`).
  `import_atlas.py` la riduce a 4096 px (`--size 8192` per piu' dettaglio, piu' RAM).
  Pixel = `((x + 16000) / 20000 * L, (12000 - y) / 20000 * L)`. Verificato con il Vice Regal Hotel:
  il pin cade sulla punta nord di Vice Beach, coerente con l'analogo reale (Bal Harbour).
- Alcuni record con y < -8000 stanno fuori dall'immagine: per loro il bot non manda la mappa.

## Collezionabili, attivita', caccia e 100% (verificato l'8/12/2026)

- **Open GTA 6 Map** (`github.com/fbritoferreira/gta6`, commit `0ff2177`): `public/data/locations.json`,
  8.555 punti in 44 categorie (`kind`): fenicotteri 124, meteoriti 326, carte 603, scansioni WAiNK 127,
  acrobazie 130 + base jump 58 + knife flight 40 + sotto i ponti 202, gare 56, caccia 57, pesca 38,
  casseforti 319 (spesso con il codice), eventi casuali 845, veicoli speciali 711 e altro.
- **Coordinate**: "unita' mappa" in un quadrato di 1024, con y verso il basso. Le ho convertite in GTADB
  con un fit sui 567 luoghi con lo stesso nome nei due dataset: `x = 32*(x' - 512)`, `y = 32*(512 - y')`,
  scarto mediano circa 10 m. Cosi' tutto usa la stessa mappa e le distanze tra dataset diversi.
- **Soglie del 100%**: GTA6Maps (`gta6maps.io`, mirror `duanhesen/gta6-leonida-map-data`, commit `1c5977b`),
  `completion-100-thresholds.json`. La fonte le dichiara verificate dopo l'uscita (19/11/2026,
  aggiornate il 23/11/2026). Io non posso verificarle: il bot le cita sempre con la fonte.
- I numeri del dataset e quelli delle soglie non coincidono sempre (es. 124 fenicotteri trovati
  contro 125 nel gioco): il bot mostra entrambi.
- **Traduzione**: le descrizioni di Open GTA 6 Map sono in inglese (4.842 testi diversi). Il bot le
  traduce con Ollama e salva ogni traduzione in `data/translations-it.json`, cosi' si fa una volta sola.
  I nomi restano originali (sono nomi propri del gioco). Una traduzione che perde numeri o codici
  viene scartata e il testo resta in inglese. Conviene riempire la cache in anticipo sul PC:

  ```powershell
  python scripts\translate_descriptions.py gemma3:12b
  ```

  Si puo' interrompere e rilanciare. Poi copia `data/translations-it.json` sul MacBook e metti
  `TRANSLATE_LIVE=0`. Con `gemma3:4b` la traduzione e' accettabile ma sbaglia qualche termine;
  `qwen2.5:3b` non e' adatto (traduceva "flamingo" con "frisbee").
- **Non usati**: la mappa IGN (dati proprietari, non riutilizzabili); GTAVIMap e i progetti derivati
  (es. heatmap degli animali per specie) perche' non ho trovato una licenza verificabile.

## Modelli Ollama (tag verificati sul registry l'8/12/2026)

Le domande del bot usano 140-400 token di prompt: `OLLAMA_NUM_CTX=2048` basta e avanza.

| Macchina | Modello | Peso | In memoria a ctx 2048 | Note |
|---|---|---|---|---|
| M1 8 GB | `gemma3:4b` | 2,5 GB | 2,9 GB (misurato) | italiano migliore nei miei test |
| M1 8 GB | `qwen2.5:3b` | 1,9 GB | 2,1 GB (misurato) | piu' leggero, italiano un po' goffo |
| PC 12 GB | `gemma3:12b` | 7,3 GB | non misurato | consigliato, sta nella VRAM |
| PC 12 GB | `qwen3:8b` / `qwen2.5:7b` | 5,2 / 4,7 GB | non misurato | con qwen3 metti `OLLAMA_THINK=0` |

Altri tag esistenti: `llama3.2:3b`, `qwen3:4b`, `qwen3.5:4b`, `gemma4:e2b`, `gemma4:e4b`, `phi4-mini:3.8b`.
Prova un modello con `python scripts/check_llm.py <modello>`.
Il primo messaggio dopo l'avvio e' lento (caricamento del modello: 25-50 s sul PC); poi meno di un
secondo sulla 4070 Super. `OLLAMA_KEEP_ALIVE` decide quanto resta caricato.

## Test

```powershell
python -m pytest
```

```powershell
node --test "tests/js/*.test.mjs"
```

I test usano dati fittizi (`tests/fixtures/`), quindi girano anche senza scaricare nulla.
Se `data/gtadb-landmarks.json` esiste, un test in piu' controlla i conteggi dello snapshot reale.

## Mini App (mappa interattiva)

`/mappa`, il bottone "Mappa" accanto al campo di testo e "Apri nella mappa" sotto le foto aprono
una pagina dentro Telegram: mappa spostabile, filtri per categoria, ricerca per nome, scheda del
punto e "Segna come trovato" per collezionabili e attivita', con il pannello dei progressi accanto
alle soglie del 100% (GTA6Maps). La pagina e' statica (GitHub Pages): funziona a PC spento.

- **Progressi**: salvati nel CloudStorage di Telegram (per utente, uguali su iPhone e iPad) con copia
  nel dispositivo. Aperta fuori da Telegram, la pagina li tiene solo nel browser. Il bot in chat
  non li vede.
- **Id**: un "trovato" e' legato all'`id` del dataset. `deploy_miniapp.py` confronta gli id con
  l'ultima pubblicazione e si ferma se un id ora indica un punto con nome o posizione diversi
  (`--force` per pubblicare lo stesso).
- La pagina e i dati sono pubblici (chi ha l'indirizzo li vede): sono gia' dati CC BY 4.0.

Pubblicazione (dal PC, con i dati di `import_atlas.py` e la cache delle traduzioni):

```powershell
python scripts\deploy_miniapp.py
```

La prima volta: su GitHub, Settings -> Pages -> Source "Deploy from a branch", branch `gh-pages`,
cartella `/ (root)`. Poi nel `.env` metti `MINIAPP_URL=https://tuaismy.github.io/Leonida/` e riavvia il bot.

Prova in locale senza Telegram:

```powershell
python scripts\build_miniapp.py
```

```powershell
python -m http.server 8765 -d build/miniapp
```

Verificato nel browser (fuori da Telegram, 8/12/2026): mappa, ricerca, scheda, "trovato" che resta
dopo il ricaricamento, link `?p=<id>`. **Non ancora verificato**: dentro Telegram (CloudStorage,
bottoni, se Telegram conserva `?p=` nell'indirizzo del bottone) e fluidita' su iPhone con molti
filtri accesi.

## Avvio automatico su Windows

1. Nel `.env` imposta `LOG_FILE=logs/bot.log` (senza finestra e' l'unico modo di vedere gli errori).
2. Registra l'attivita' (non servono diritti di amministratore):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\autostart-windows.ps1
```

```powershell
Start-ScheduledTask -TaskName LeonidaBot
```

L'attivita' parte 30 s dopo l'accesso, con `pythonw.exe` (nessuna finestra), e si riavvia ogni
minuto se il bot si chiude. Per toglierla: stesso script con `-Remove`. Ollama per Windows si
avvia gia' da solo all'accesso; se e' spento il bot risponde comunque con i dati grezzi.

## Prossimi passi (non ancora fatti)

- **Messaggi vocali**: `MessageHandler(filters.VOICE)` -> scarica l'OGG -> trascrizione con
  `faster-whisper` (modello `small` sul PC, `base` sull'M1) -> stessa `handle_text` ->
  risposta sintetizzata con Piper (voce italiana `it_IT-paola-medium` o `it_IT-riccardo-x_low`)
  -> conversione in OGG/Opus con ffmpeg -> `reply_voice`. Nomi delle voci da ricontrollare.
- **Progressi in chat** ("il piu' vicino non preso"): il bot non legge il CloudStorage della
  Mini App; servirebbe che la pagina gli mandi i progressi.

## Fonti e licenze

- **Luoghi**: GTADB / Map GTA contributors, <https://map.gtadb.org>, licenza
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Snapshot normalizzato dal Leonida Atlas.
  Ricostruzione della community: posizioni approssimative, non e' una mappa ufficiale Rockstar.
- **Mappa**: Yanis v16 GTA VI Community Map via GTADB, CC BY 4.0, ricolorata dal Leonida Atlas
  (vedi il suo `ATTRIBUTION.md`). Il bot scrive la fonte su ogni immagine e nel comando `/fonti`.
- **Collezionabili e attivita'**: Open GTA 6 Map (fbritoferreira), CC BY 4.0. Modifiche: coordinate
  convertite in unita' GTADB, categorie tradotte in italiano.
- **Soglie del 100%**: GTA6Maps, "GTA 6 Leonida Map Marker Dataset", <https://gta6maps.io/gta-6/map-data>,
  CC BY 4.0.
- **Leonida Atlas**: codice AGPL-3.0-only. Questo bot non include ne' modifica codice dell'Atlas:
  scarica solo file di dati che l'Atlas stesso dichiara CC BY 4.0, quindi l'AGPL non si applica al bot.
  L'AGPL ti riguarderebbe se ospiti una copia **modificata** dell'Atlas raggiungibile da altri
  (es. Mini App dietro tunnel): in quel caso devi offrire il sorgente modificato agli utenti.
- **Leaflet** 1.9.4 (mappa della Mini App): BSD-2-Clause, copia in `miniapp/vendor/leaflet/` con licenza e SHA-256.
- Rockstar Games e Take-Two possiedono marchi e contenuti di GTA.

I file in `data/` scaricati dallo script non sono nel repository git (vedi `.gitignore`).
Se pubblichi il repo, scegli tu una licenza per il tuo codice (es. MIT) e aggiungi un file `LICENSE`.
