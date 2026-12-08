# Note per Claude

Bot Telegram (python-telegram-bot v21, long polling) che risponde su Leonida (GTA 6, uscito il
19/11/2026) con AI locale via Ollama. Uso personale da iPhone/iPad. Leggi anche il README.

## Lingua e stile
- Risposte all'utente, commenti nel codice e messaggi del bot in italiano, concisi.
- Dire sempre cosa e' stato verificato eseguendolo e cosa no. Non assumere formati dati,
  nomi di modelli o licenze: verificarli o segnalarli.

## Comandi
- Test: `.venv\Scripts\python -m pytest -q` (dati fittizi in `tests/fixtures/`, girano senza download).
- Dati: `python scripts\import_atlas.py` (versioni fissate per commit + SHA-256).
- Pre-traduzione: `python scripts\translate_descriptions.py gemma3:12b` (riprendibile).
- Prova modello: `python scripts\check_llm.py <modello>`.
- Test JS (progressi della Mini App): `node --test "tests/js/*.test.mjs"`.
- Mini App: `python scripts\build_miniapp.py` (sito in build/miniapp/), `python scripts\deploy_miniapp.py`
  (force-push su gh-pages: e' un push, solo con l'ok dell'utente).
- Prova senza Telegram: importare `bot` con le variabili d'ambiente e chiamare
  `handle_text` con oggetti finti (Update con `message.reply_text/reply_photo` async).

## Architettura (da mantenere)
- `leonida/` non dipende da Telegram; `bot.py` legge tutta la config da `.env`.
  PC Windows (RTX 4070 Super 12 GB) e MacBook Air M1 8 GB: stesso codice, cambia solo `.env`.
- Ricerca deterministica in `leonida/search.py`; l'AI riformula solo i risultati.
  Elenchi, conteggi e soglie del 100% sono scritti SENZA AI (`NO_LLM` in bot.py): i modelli
  da 3-4B saltavano voci e alteravano numeri.
- Luoghi senza posizione: "posizione sconosciuta", mai stimati. Distanze solo tra luoghi con posizione.
- Mappa: ritaglio + pin con Pillow. Niente `sendLocation` (coordinate non reali).
- `ALLOWED_USER_IDS` limita gli utenti. Un token = una sola istanza in polling.
- Mini App: pagina statica (`miniapp/`, niente framework, Leaflet locale, niente CDN tranne
  telegram-web-app.js). Coordinate GTADB in Leaflet CRS.Simple con latlng = [y, x]. Progressi in
  CloudStorage, chiavi `f_<kind>_<n>`, valori di id separati da virgola (max 4096 caratteri);
  `localStorage` e' solo copia. Un "trovato" e' legato all'id: il deploy si ferma se un id cambia
  nome o posizione. Segnabili solo i kinds di `COUNTERS` in `leonida/miniapp_export.py`.
  Gli URL degli asset hanno `?v=__BUILD__`, sostituito dal build (cache di Telegram).

## Dati e coordinate (verificati, non cambiarli senza rifare la verifica)
- Tutto in unita' GTADB: x verso est, y verso nord; circa 2 m per unita' (taratura community).
- GTADB via Leonida Atlas (`gtadb-landmarks.json`): `inGameCoordinates` [x, y], null o [] = sconosciuta.
- Open GTA 6 Map (`opengta6-locations.json`): unita' mappa 0-1024 con y verso il basso, convertite
  con `x = 32*(x'-512)`, `y = 32*(512-y')` (fit su 567 luoghi in comune, scarto mediano ~10 m).
- Mappa `data/leonida-map.jpg` (basemap Atlas ridotta): copre x -16000..4000, y -8000..12000.
- Soglie 100%: GTA6Maps (`completion-100.json`), sempre citate con la fonte, non verificabili da noi.
- Traduzioni: cache `data/translations-it.json` (solo descrizioni con `lang == "en"`; i nomi
  restano originali). Una traduzione che perde numeri/codici viene scartata.
- `data/` e' in .gitignore tranne `places.sample.json`.

## Licenze
- Dati usati: tutti CC BY 4.0 (GTADB, Open GTA 6 Map, GTA6Maps): citare la fonte (/fonti, immagini, README).
- Leonida Atlas e' AGPL-3.0: non copiare il suo codice nel bot.
- NON usare dati IGN (proprietari) ne' GTAVIMap/derivati (licenza non verificata).

## Idee non ancora fatte
- Messaggi vocali (faster-whisper + Piper).
- "Il piu' vicino non preso" in chat: il bot non vede i progressi della Mini App.
- Mai provato su Telegram vero ne' sul MacBook M1 (Mini App compresa: CloudStorage, `?p=`, fluidita').
