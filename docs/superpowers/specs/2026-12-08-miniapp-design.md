# Mini App "Mappa di Leonida" — design

Data: 8/12/2026. Stato: da approvare (dopo la revisione del builder e le risposte dell'utente).

## Perche'

In chat il bot mostra un ritaglio di mappa alla volta e non ricorda nulla. Voglio (uso personale,
iPhone/iPad) una mappa interattiva dentro Telegram per esplorare Leonida e **tenere il conto dei
collezionabili trovati**, confrontato con le soglie del 100%.

## Obiettivi

1. Mappa spostabile/zoomabile col dito, con i punti dei nostri dati (GTADB + Open GTA 6 Map),
   nelle stesse coordinate GTADB gia' usate dal bot.
2. Filtri per categoria (fenicotteri, meteoriti, carte, casseforti, gare, caccia, negozi...),
   ricerca per nome lato client (senza AI).
3. Scheda del punto: nome, categoria, zona, descrizione in italiano (dalla cache traduzioni),
   flag di incertezza GTADB ("non confermato", "demolito"...), codice cassaforte se presente.
4. Segnare un punto come **trovato**; per categoria: trovati / nel dataset / soglia 100% (GTA6Maps,
   con fonte). Progressi uguali su iPhone e iPad.
5. Dal bot: comando `/mappa` (e bottone menu) che apre la Mini App; sotto le risposte con un luogo
   che ha posizione, bottone "Apri nella mappa" che apre la Mini App centrata su quel punto.

## Non-obiettivi (per ora)

- Il bot in chat NON legge i progressi ("il piu' vicino non preso" resta un'idea futura:
  richiederebbe che la Mini App mandi i progressi al bot).
- Niente AI, niente server, niente tunnel: la pagina e' statica.
- Niente traduzione al volo: descrizioni non in cache restano in inglese.
- Niente copia di codice del Leonida Atlas (AGPL).

## Anti-obiettivi (fallimento anche se "funziona")

- Pin in posizioni stimate: i luoghi senza posizione NON vanno sulla mappa; compaiono solo nella
  ricerca con "posizione sconosciuta".
- Perdere i progressi (aggiornamento dati, cambio dispositivo, limiti di CloudStorage superati in
  silenzio).
- Dati senza attribuzione: fonti CC BY 4.0 sempre visibili (controllo attribuzione Leaflet + voce "Fonti").
- Pagina lenta o inutilizzabile su iPhone (13–14.000 punti tutti insieme sulla mappa).

## Vincoli

- Telegram apre solo URL HTTPS. Hosting: **GitHub Pages** sul repo `TuaIsMy/Leonida`, che e' pubblico
  (verificato: l'API GitHub non autenticata risponde 200). Il repo non ha un file `LICENSE`: da
  decidere a parte, non blocca la Mini App.
- `data/` resta fuori da `main` (.gitignore): i file generati vanno pubblicati altrove (vedi sotto).
- Dati: GTADB 5.742 record (94 senza posizione), Open GTA 6 Map 8.555 punti, id stabili
  (es. `clothing-001`). Mappa `data/leonida-map.jpg` 4096 px, 1,1 MB, bounds x -16000..4000,
  y -8000..12000; alcuni punti con y < -8000 cadono fuori immagine: il pin va comunque alle sue
  coordinate vere, su sfondo vuoto (mai spostato sul bordo).
- Architettura del bot da mantenere: `leonida/` non dipende da Telegram; config in `.env`.
- CloudStorage di Telegram (Bot API, `WebApp.CloudStorage`): per utente e per bot, max 1024 chiavi,
  chiave max 128 caratteri, valore max 4096 caratteri. Leggibile solo dalla Mini App, non dal bot.
  (Limiti dalla documentazione Telegram: da ricontrollare in fase di piano.)
- Mai provato su Telegram vero: la verifica finale va fatta dall'utente su iPhone.

## Approcci considerati

1. **Bottone che apre l'Atlas pubblico** — 10 righe, zero hosting; ma niente nostri dati,
   traduzioni, 100% ne' progressi. Scartato: e' solo un link.
2. **Pagina statica nostra su hosting HTTPS gratuito + progressi in CloudStorage** — funziona a PC
   spento, nessun server; il bot non vede i progressi. **Scelto dall'utente**, con GitHub Pages.
3. **Pagina servita dal bot sul PC via Cloudflare Tunnel + SQLite** — progressi condivisi con la
   chat e riuso di `search.py`; ma PC acceso, tunnel, piu' parti da mantenere anche sul Mac.
   Scartato per ora; resta la strada se servira' "il piu' vicino non preso" in chat.

## Design

### Struttura

```
miniapp/                 sorgente della pagina (in main, versionato)
  index.html, app.js, style.css
scripts/build_miniapp.py genera il sito in build/miniapp/ (fuori da git)
                         - copia miniapp/
                         - esporta i punti con leonida.data.load_places (stesso .env/DATA_FILE)
                         - applica la cache traduzioni, include completion-100.json
                         - prepara l'immagine della mappa
scripts/deploy_miniapp.py (o .ps1) pubblica build/miniapp/ sul branch orfano gh-pages
                         con force-push: main resta pulito e la storia non cresce ad ogni rigenerazione
```

GitHub Pages servito dal branch `gh-pages` (impostazione da attivare a mano nel repo).
URL atteso: `https://tuaismy.github.io/Leonida/` → in `.env` come `MINIAPP_URL`.

### Dati esportati (scelta mia)

JSON compatto, un array per punto, campi abbreviati: id, nome, categoria (chiave interna +
etichetta italiana da `synonyms.py`), zona, x, y (GTADB, `null` se sconosciuta), descrizione (italiana
se in cache, altrimenti originale), flag, `known_name`. Stima: qualche MB non compresso; GitHub Pages
serve gzip. Se troppo pesante su iPhone, separare luoghi GTADB e collezionabili in due file caricati
a richiesta.

### Mappa (scelta mia)

- Leaflet (BSD-2, file locale nel sito, niente CDN) con `CRS.Simple`; conversione
  GTADB → coordinate Leaflet con gli stessi bounds di `leonida/mapimg.py`.
- Prima versione: immagine unica 4096 px come `imageOverlay`. Se allo zoom massimo e' troppo sfocata,
  passo successivo: tasselli generati dalla basemap 8192 px (`import_atlas.py --size 8192`).
- Raggruppamento dei punti vicini (clustering) o, in alternativa, solo le categorie attive visibili:
  all'apertura nessuna categoria GTADB accesa, solo i collezionabili scelti. Decisione del builder
  dopo una prova di fluidita' su iPhone.
- Tema chiaro/scuro da `Telegram.WebApp.themeParams`.

### Cosa si segna e come si conta (deciso dall'utente)

- Segnabili come "trovato": **solo collezionabili e attivita'** di Open GTA 6 Map (fenicotteri,
  meteoriti, carte, riviste, scansioni, acrobazie, base jump, knife flight, sotto i ponti, gare,
  casseforti, pacchi, canestri, caccia, pesca...). I luoghi GTADB sono solo consultabili.
  L'elenco esatto delle categorie segnabili e' una costante nel codice di esportazione.
- Contatori per categoria: trovati / nel dataset, e accanto la soglia 100% di GTA6Maps (con fonte)
  quando c'e'. Dataset e soglia diversi (es. riviste 184 vs 30): mostrati entrambi, come fa il bot.
- Acrobazie: la soglia (300 su 397) conta insieme acrobazie + base jump + knife flight + sotto i
  ponti → un contatore "Acrobazie (totale)" sopra i quattro tipi.
- Carte: la soglia conta i set (15 su 18); si contano le carte trovate e la soglia appare solo come testo.
- Soglie senza punti sulla mappa (veicoli scansionati, animali studiati): solo la soglia, senza contatore.

### Progressi (scelta mia)

- Chiave di un punto = il suo `id` del dataset (non l'indice nell'array). Gli id di Open GTA 6 Map
  sembrano numeri progressivi (es. `hidden-package-001` per le carte, `L1`, `L2`... in GTADB) e non
  posso verificare che la fonte non li rinumeri. Quindi il build salva un manifesto
  (id → nome, x, y) della versione pubblicata e **rifiuta il deploy** se un id esistente ora indica un
  punto con nome o posizione diversi (tolleranza piccola sulle coordinate). Oggi: id tutti unici,
  nessuna collisione tra le due fonti (controllato dal revisore).
- Togliere "trovato" e' possibile. Ogni modifica fa leggi-modifica-scrivi della sola chiave della
  categoria (rilegge CloudStorage, cambia l'id, riscrive): iPhone e iPad non si sovrascrivono, salvo
  modifiche alla stessa categoria a pochi secondi di distanza (accettato: uso personale).
- All'avvio, se CloudStorage e `localStorage` non coincidono, vince CloudStorage; `localStorage` e'
  solo copia di riserva e per l'uso fuori Telegram.
- In CloudStorage: per categoria, lista di id trovati, spezzata in piu' chiavi se supera 4096 caratteri
  (es. carte: 603 id). Il prefisso comune degli id della categoria puo' essere tolto per risparmiare spazio.
- Copia anche in `localStorage` (uso fuori Telegram e cache offline); CloudStorage e' la fonte principale.
- Un id trovato che non esiste piu' nel dataset si conserva (non si cancella) e si segnala nel conteggio.
- Scrittura con errore visibile all'utente se CloudStorage rifiuta (mai fallire in silenzio).

### Integrazione con il bot

- `.env`: `MINIAPP_URL` (vuoto = funzioni Mini App spente, il bot funziona come oggi).
- `/mappa`: bottone inline `WebAppInfo(MINIAPP_URL)`; bottone menu della chat impostato all'avvio.
- Risposte con un luogo con posizione: **un solo** bottone "Apri nella mappa", per lo stesso luogo
  di cui il bot manda l'immagine, con `MINIAPP_URL?p=<id>` (query, non `#`: Telegram usa il fragment
  per `tgWebAppData`). Il bottone va sul messaggio della foto, quindi l'id del luogo e' gia' disponibile
  in `handle_text` (`target`).
- Nessun dato riceve dalla Mini App (`ALLOWED_USER_IDS` limita il bot, non la pagina: la pagina e'
  pubblica ma contiene solo dati gia' pubblici CC BY 4.0).

### Fonti

Voce "Fonti" nella pagina con lo stesso testo di `/fonti`, attribuzione sempre visibile sulla mappa,
"posizioni approssimative, non e' una mappa ufficiale Rockstar".

## Lasciato al builder

- Clustering vs categorie a richiesta (dopo prova su iPhone).
- Formato esatto del JSON e se dividerlo.
- Script di deploy in Python o PowerShell.
- Test: unita' per l'esportazione dati (con `tests/fixtures/`) e per la conversione coordinate;
  la parte JS si verifica nel browser (anche fuori Telegram, con `localStorage`).
