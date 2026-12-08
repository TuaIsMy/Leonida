// Progressi ("trovato") salvati in Telegram CloudStorage, con copia in localStorage.
// Niente DOM e niente Telegram qui: la pagina passa l'adapter (o null) e un oggetto tipo localStorage.
// Chiavi cloud: f_<kind>_<n>, valore = id separati da virgola (max 4096 caratteri per valore).

const MAX = 4096;
const LOCAL_KEY = "leonida_found";
// Segna che il cloud e' gia' in uso: da li' in poi la copia locale non viene piu' caricata nel cloud
// (se no una copia vecchia riporterebbe i "trovato" tolti da un altro dispositivo).
const INIT_KEY = "leonida_init";
const KEY_RE = /^f_([a-z]+)_(\d+)$/;

export function encodeChunks(ids, max = MAX) {
  const chunks = [];
  let cur = "";
  for (const id of ids) {
    const next = cur ? `${cur},${id}` : id;
    if (next.length > max && cur) {
      chunks.push(cur);
      cur = id;
    } else {
      cur = next;
    }
  }
  if (cur) chunks.push(cur);
  return chunks;
}

export function decodeChunks(values) {
  return values.flatMap((v) => (v ? v.split(",") : []));
}

// Promesse sopra le callback (err, result) di Telegram.WebApp.CloudStorage
export function cloudAdapter(cs) {
  if (!cs) return null;
  const call = (fn, ...args) =>
    new Promise((resolve, reject) =>
      fn.call(cs, ...args, (err, res) => (err ? reject(new Error(String(err))) : resolve(res))));
  return {
    getKeys: () => call(cs.getKeys),
    getItems: (keys) => (keys.length ? call(cs.getItems, keys) : Promise.resolve({})),
    setItem: (k, v) => call(cs.setItem, k, v),
    removeItems: (keys) => (keys.length ? call(cs.removeItems, keys) : Promise.resolve(true)),
  };
}

// valori delle chiavi di un kind, in ordine di indice
function groupByKind(items) {
  const byKind = new Map();
  for (const [key, value] of Object.entries(items)) {
    const m = KEY_RE.exec(key);
    if (!m) continue;
    if (!byKind.has(m[1])) byKind.set(m[1], []);
    byKind.get(m[1]).push([Number(m[2]), value]);
  }
  return new Map([...byKind].map(([k, v]) => [k, decodeChunks(v.sort((a, b) => a[0] - b[0]).map((x) => x[1]))]));
}

export class Progress {
  constructor(cloud, local) {
    this.cloud = cloud;
    this.local = local;
    this.found = new Map(); // kind -> Set di id
  }

  get usingCloud() {
    return Boolean(this.cloud);
  }

  _readLocal() {
    try {
      const raw = JSON.parse(this.local.getItem(LOCAL_KEY) || "{}");
      return new Map(Object.entries(raw).map(([k, v]) => [k, new Set(v)]));
    } catch {
      return new Map();
    }
  }

  _saveLocal() {
    const obj = Object.fromEntries([...this.found].filter(([, s]) => s.size).map(([k, s]) => [k, [...s]]));
    try {
      this.local.setItem(LOCAL_KEY, JSON.stringify(obj));
    } catch {
      // localStorage pieno o non disponibile: la copia locale e' solo di riserva
    }
  }

  async _cloudKind(kind) {
    const keys = (await this.cloud.getKeys()).filter((k) => KEY_RE.exec(k)?.[1] === kind);
    const items = await this.cloud.getItems(keys);
    return { keys, ids: groupByKind(items).get(kind) || [] };
  }

  async _writeKind(kind, set, oldKeys) {
    const chunks = encodeChunks([...set]);
    for (let i = 0; i < chunks.length; i++) await this.cloud.setItem(`f_${kind}_${i}`, chunks[i]);
    const extra = oldKeys.filter((k) => Number(KEY_RE.exec(k)[2]) >= chunks.length);
    await this.cloud.removeItems(extra);
  }

  async load() {
    const local = this._readLocal();
    if (!this.cloud) {
      this.found = local;
      return this.found;
    }
    const allKeys = await this.cloud.getKeys();
    const keys = allKeys.filter((k) => KEY_RE.test(k));
    const initialized = allKeys.includes(INIT_KEY);
    if (!keys.length && local.size && !initialized) {
      // prima apertura in Telegram dopo l'uso nel browser: porta il locale nel cloud
      for (const [kind, set] of local) await this._writeKind(kind, set, []);
      this.found = local;
    } else {
      const cloud = groupByKind(await this.cloud.getItems(keys));
      this.found = new Map([...cloud].map(([k, ids]) => [k, new Set(ids)]));
    }
    if (!initialized) {
      try {
        await this.cloud.setItem(INIT_KEY, "1");
      } catch {
        // non blocca il caricamento: si riprova alla prossima apertura
      }
    }
    this._saveLocal();
    return this.found;
  }

  // Rilegge dal cloud solo quel kind, cambia un id, riscrive: un altro dispositivo non viene sovrascritto.
  // Se il cloud fallisce lancia l'errore e lo stato resta quello di prima.
  async setFound(kind, id, found) {
    let set, keys = [];
    if (this.cloud) {
      const cur = await this._cloudKind(kind);
      keys = cur.keys;
      set = new Set(cur.ids);
    } else {
      set = new Set(this.found.get(kind) || []);
    }
    if (found) set.add(id);
    else set.delete(id);
    if (this.cloud) await this._writeKind(kind, set, keys);
    this.found.set(kind, set);
    if (!found) {
      // l'id potrebbe essere salvato sotto un altro kind (la fonte ha cambiato categoria al punto)
      for (const [k, other] of this.found) {
        if (k === kind || !other.has(id)) continue;
        if (this.cloud) {
          const cur = await this._cloudKind(k);
          const rest = new Set(cur.ids);
          rest.delete(id);
          await this._writeKind(k, rest, cur.keys);
          this.found.set(k, rest);
        } else {
          other.delete(id);
        }
      }
    }
    this._saveLocal();
  }

  has(id) {
    for (const s of this.found.values()) if (s.has(id)) return true;
    return false;
  }

  count(kinds, idsInData) {
    let found = 0, orphans = 0;
    for (const k of kinds) for (const id of this.found.get(k) || []) idsInData.has(id) ? found++ : orphans++;
    return { found, orphans };
  }
}
