// Test della logica dei progressi: node --test tests/js/
import test from "node:test";
import assert from "node:assert/strict";
import { encodeChunks, decodeChunks, cloudAdapter, Progress } from "../../miniapp/progress.js";

// CloudStorage finto in memoria, stessa interfaccia di cloudAdapter
function fakeCloud(store = new Map(), { failSet = false } = {}) {
  return {
    store,
    async getKeys() { return [...store.keys()]; },
    async getItems(keys) { return Object.fromEntries(keys.map((k) => [k, store.get(k) ?? ""])); },
    async setItem(k, v) {
      if (failSet) throw new Error("rifiutato");
      if (v.length > 4096) throw new Error("valore troppo lungo");
      store.set(k, v);
    },
    async removeItems(keys) { keys.forEach((k) => store.delete(k)); },
  };
}

function fakeLocal() {
  const m = new Map();
  return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), m };
}

const ids = (n) => Array.from({ length: n }, (_, i) => `hidden-package-${String(i).padStart(4, "0")}`);

test("encode/decode: 603 id in piu' chunk da max 4096", () => {
  const all = ids(603);
  const chunks = encodeChunks(all);
  assert.ok(chunks.length >= 3);
  assert.ok(chunks.every((c) => c.length <= 4096));
  assert.deepEqual(decodeChunks(chunks), all);
  assert.deepEqual(encodeChunks([]), []);
  assert.deepEqual(decodeChunks([""]), []);
});

test("setFound aggiunge e toglie, e rimuove i chunk in eccesso", async () => {
  const store = new Map(encodeChunks(ids(603)).map((c, i) => [`f_card_${i}`, c]));
  const cloud = fakeCloud(store);
  const p = new Progress(cloud, fakeLocal());
  await p.load();
  await p.setFound("card", "extra", true);
  assert.ok(cloud.store.has("f_card_2"));
  assert.ok(p.has("extra"));
  for (const id of ids(603)) await p.setFound("card", id, false);
  assert.ok(cloud.store.has("f_card_0"));
  assert.ok(!cloud.store.has("f_card_1") && !cloud.store.has("f_card_2"));
  assert.deepEqual(decodeChunks([cloud.store.get("f_card_0")]), ["extra"]);
  await p.setFound("card", "extra", false);
  assert.ok(!p.has("extra"));
});

test("due dispositivi non si sovrascrivono", async () => {
  const store = new Map();
  const a = new Progress(fakeCloud(store), fakeLocal());
  const b = new Progress(fakeCloud(store), fakeLocal());
  await a.load();
  await b.load();
  await a.setFound("flamingo", "x", true);
  await b.setFound("flamingo", "y", true);
  assert.deepEqual(new Set(decodeChunks([store.get("f_flamingo_0")])), new Set(["x", "y"]));
  assert.ok(b.has("x"));
});

test("errore del cloud: lo stato resta quello di prima", async () => {
  const p = new Progress(fakeCloud(new Map(), { failSet: true }), fakeLocal());
  await p.load();
  await assert.rejects(p.setFound("flamingo", "x", true));
  assert.equal(p.has("x"), false);
});

test("senza cloud usa solo il locale", async () => {
  const local = fakeLocal();
  const p = new Progress(null, local);
  await p.load();
  assert.equal(p.usingCloud, false);
  await p.setFound("flamingo", "x", true);
  const q = new Progress(null, local);
  await q.load();
  assert.ok(q.has("x"));
});

test("cloud vuoto + locale con dati: il locale va nel cloud", async () => {
  const local = fakeLocal();
  local.setItem("leonida_found", JSON.stringify({ flamingo: ["x"] }));
  const cloud = fakeCloud();
  const p = new Progress(cloud, local);
  await p.load();
  assert.ok(p.has("x"));
  assert.equal(cloud.store.get("f_flamingo_0"), "x");
});

test("dopo il primo uso del cloud la copia locale vecchia non riporta i trovati tolti", async () => {
  const store = new Map();
  const iphone = fakeLocal();
  const a = new Progress(fakeCloud(store), iphone);
  await a.load();
  await a.setFound("flamingo", "x", true); // iPhone: x trovato (anche nella sua copia locale)
  const b = new Progress(fakeCloud(store), fakeLocal());
  await b.load();
  await b.setFound("flamingo", "x", false); // iPad: tolto, il cloud resta senza chiavi f_*
  const again = new Progress(fakeCloud(store), iphone);
  await again.load(); // iPhone riapre con la copia locale vecchia
  assert.equal(again.has("x"), false);
  assert.equal(store.has("f_flamingo_0"), false);
});

test("cloud con dati vince sul locale", async () => {
  const local = fakeLocal();
  local.setItem("leonida_found", JSON.stringify({ flamingo: ["vecchio"] }));
  const p = new Progress(fakeCloud(new Map([["f_flamingo_0", "x"]])), local);
  await p.load();
  assert.ok(p.has("x") && !p.has("vecchio"));
  assert.deepEqual(JSON.parse(local.getItem("leonida_found")), { flamingo: ["x"] });
});

test("count separa trovati e id non piu' nei dati", async () => {
  const p = new Progress(fakeCloud(new Map([["f_flamingo_0", "f-1,f-9"]])), fakeLocal());
  await p.load();
  assert.deepEqual(p.count(["flamingo"], new Set(["f-1", "f-2"])), { found: 1, orphans: 1 });
});

test("cloudAdapter: promesse sopra le callback di Telegram", async () => {
  const data = { f_a_0: "x" };
  const cs = {
    getKeys: (cb) => cb(null, Object.keys(data)),
    getItems: (keys, cb) => cb(null, Object.fromEntries(keys.map((k) => [k, data[k]]))),
    setItem: (k, v, cb) => (k === "bad" ? cb("ERRORE") : ((data[k] = v), cb(null, true))),
    removeItems: (keys, cb) => { keys.forEach((k) => delete data[k]); cb(null, true); },
  };
  const a = cloudAdapter(cs);
  assert.deepEqual(await a.getKeys(), ["f_a_0"]);
  assert.deepEqual(await a.getItems(["f_a_0"]), { f_a_0: "x" });
  await a.setItem("f_b_0", "y");
  assert.equal(data.f_b_0, "y");
  await assert.rejects(a.setItem("bad", "z"));
  await a.removeItems(["f_b_0"]);
  assert.ok(!("f_b_0" in data));
  assert.equal(cloudAdapter(undefined), null);
});

test("togliere un id lo toglie da ogni kind (id passato a un'altra categoria nei dati)", async () => {
  const store = new Map([["f_stunt_0", "x"]]);
  const p = new Progress(fakeCloud(store), fakeLocal());
  await p.load();
  await p.setFound("basejump", "x", false); // nei dati nuovi x e' un base jump
  assert.equal(p.has("x"), false);
  assert.equal(store.has("f_stunt_0"), false);
});
