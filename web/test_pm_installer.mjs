// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 MonkeyPitch FM-1 contributors
//
// Headless Node checks of MonkeyPitch's web installer page (web/pm_index_pkg.html, identity FM-1_92742):
//   node web/test_pm_installer.mjs
// Verifies template shape, English texts, inlined compilation with fm1pkg/fm1ota/fm1backup/fm1sounds,
// and end-to-end simulated FM-1 (FakeFM1) upgrade, refusal, resume, and return-to-stock flows.

import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import vm from "node:vm";
import { logicalImage, productOf, STOCK_V15_SIZE } from "./fm1pkg.js";
import { pack7, unpack7 } from "./fm1ota.js";
import { bkU32, bkR32, bkPack, bkUnpack, bkCrc, CR_BACKUP_IDS, BACKUP_IDS } from "./fm1backup.js";

let failed = 0;
const ok = (cond, what) => { console.log(`${what.padEnd(74)} ${cond ? "ok" : "FAIL"}`); if (!cond) failed++; };
const eq = (a, b) => a.length === b.length && a.every((v, i) => v === b[i]);
const HERE = new URL(".", import.meta.url).pathname;
const count = (s, sub) => s.split(sub).length - 1;

const html = readFileSync(join(HERE, "pm_index_pkg.html"), "utf8");
const ota = readFileSync(join(HERE, "fm1ota.js"), "utf8");
const META = { version: "0.14", product: "FM-1_92742", pkg: "../../firmware/monkeypitch-0.14.fwsc" };

/* ------------------------------------------------------------ (a) shape --- */
ok(count(html, "/*LIB*/") === 1 && count(html, "/*META*/") === 1, "pm page: /*LIB*/ and /*META*/ exactly once");
ok(count(html, "<script") === 1 && count(html, '<script type="module">') === 1, "pm page: one module script");
ok(html.includes("<title>MonkeyPitch FM-1 · installer</title>") && html.includes("FM-1_92742"), "pm page: title and FM-1_92742 identity");
ok(html.includes("https://github.com/blackmad/MonkeyPitchFM1") && !html.includes("https://github.com/blackmad/PurpleMonkeyFM1"),
   "pm page: links to blackmad/MonkeyPitchFM1 (no stale old repo link)");
ok(html.includes("https://github.com/Quixotic7/PurpleMonkeyFM1") && html.includes("https://github.com/hugelton/Felucca"),
   "pm page: credits upstream PurpleMonkey and Felucca");
ok(["LICENSING.md", 'LICENSE"', "LICENSES/Apache-2.0.txt", 'LICENSES/"'].every((p) => html.includes(`href="../../firmware/${p}`)),
   "pm page: all licence links present");

/* ------------------------------------------------------------ (b) texts --- */
const scriptOf = (h) => h.slice(h.indexOf('<script type="module">') + '<script type="module">'.length, h.lastIndexOf("</script>"));
const textSrc = scriptOf(html).match(/const TEXT = (\{[\s\S]*?\n\});/);
const TEXT = textSrc ? new Function(`return ${textSrc[1]}`)() : {};
const en = TEXT.en || {};
const dataT = [...html.matchAll(/data-t="([^"]+)"/g)].map((m) => m[1]);
const missingT = dataT.filter((k) => typeof en[k] !== "string");
ok(dataT.length > 0 && !missingT.length, `pm texts: every data-t key has a text (${dataT.length} keys)`);
const codes = new Set();
for (const m of ota.matchAll(/\bfail\(([^,]+),/g)) for (const s of m[1].matchAll(/"([a-z]+)"/g)) codes.add(s[1]);
for (const c of ["nomidi", "loadfail", "badpkg", "denied", "leave", "error", "start", "verify", "loader", "write", "reboot", "done", "stopped"]) codes.add(c);
ok([...codes].every((c) => typeof en[c] === "string"), `pm texts: every fm1ota.js code has a text (${codes.size})`);

/* -------------------------------------------------- (c) inline & compile --- */
const stripModule = (src) => src.replace(/^export\s+/gm, "").replace(/^import .*?;\n/gm, "");
const libs = ["fm1pkg.js", "fm1ota.js", "fm1backup.js", "fm1sounds.js"];
const lib = libs.map((f) => stripModule(readFileSync(join(HERE, f), "utf8"))).join("\n");
const built = html.split("/*LIB*/").join(lib).split("/*META*/").join(JSON.stringify(META));
const code = scriptOf(built);
let compiled = false;
try { new vm.Script(code, { filename: "pm_installer.js" }); compiled = true; } catch (e) { console.log(String(e)); }
ok(compiled && !/^\s*(import|export)\s/m.test(code), "pm inlined page compiles with zero import/export left");

/* ------------------------------------------------ (d) simulated FM-1 E2E --- */
class El {
  constructor(attrs) {
    this.id = attrs.id; this.textContent = ""; this.disabled = "disabled" in attrs; this.value = 0; this.files = [];
    this.checked = false; this.dataset = attrs.t ? { t: attrs.t } : {}; this.style = {}; this.l = {}; this.clicks = 0;
    this.hidden = "hidden" in attrs; this.innerHTML = "";
  }
  click() { this.clicks++; }
  addEventListener(type, f) { this.l[type] = f; }
  fire(type) { return this.l[type] ? this.l[type]({ type }) : undefined; }
}
function makeDom() {
  const byId = {}, withT = [];
  for (const m of html.matchAll(/<[a-z]+\b([^>]*)>/g)) {
    const a = m[1], attrs = {};
    const id = /\sid="([^"]+)"/.exec(a), t = /\sdata-t="([^"]+)"/.exec(a);
    if (!id && !t) continue;
    if (id) attrs.id = id[1];
    if (t) attrs.t = t[1];
    if (/\sdisabled(\s|=|$)/.test(a)) attrs.disabled = true;
    if (/\shidden(\s|=|$)/.test(a)) attrs.hidden = true;
    const el = new El(attrs);
    if (id) byId[id[1]] = el;
    if (t) withT.push(el);
  }
  return { byId, withT };
}
const realSleep = (ms) => new Promise((r) => setTimeout(r, ms));
const fastTimeout = (f, ms = 0, ...a) => setTimeout(f, ms >= 100 ? ms / 10 : ms, ...a);

function runPage({ navigator = {}, fetch, confirm = () => true, prelude = "", extra = {} } = {}) {
  const { byId, withT } = makeDom();
  const win = { l: {}, addEventListener(type, f) { this.l[type] = f; } };
  const confirms = [], downloads = [];
  const document = {
    documentElement: { lang: "" },
    body: { append() {} },
    createElement: (tag) => ({ tag, href: "", download: "", remove() {}, click() { downloads.push({ name: this.download, href: this.href }); } }),
    getElementById: (id) => byId[id] || null,
    querySelectorAll: (sel) => (sel === "[data-t]" ? withT : []),
  };
  const ctx = {
    document, window: win, navigator, fetch: fetch || (async () => { throw new Error("fetch not expected"); }),
    confirm: (msg) => { confirms.push(msg); return confirm(msg); },
    prompt: () => null,
    URL, Blob, crypto: globalThis.crypto, TextEncoder, TextDecoder, console, btoa, atob, DataView,
    setTimeout: fastTimeout, clearTimeout, setInterval, clearInterval, ...extra,
  };
  const src = prelude ? code.replace(lib, () => lib + "\n" + prelude) : code;
  let error = null;
  try { vm.runInNewContext(src, ctx, { filename: "pm_installer.js" }); } catch (e) { error = e; }
  return { $: byId, withT, win, confirms, downloads, error };
}

const HS = [0xF0, 0x00, 0x32, 0x45, 0x00, 0x00, 0x00, 0x40, 0x7F, 0xF7];
const UPGRADE = [0xF0, 0x22, 0x24, 0x35, 0x7F, 0xF7];
class FakeFM1 {
  constructor(image, { identity = "FM-1_015", loader = "ota-FM-1_900", final = "FM-1_92742", bk = null } = {}) {
    this.image = image; this.served = 0; this.bad = 0; this.upgrades = 0; this.bkFrames = 0;
    this.loader = loader; this.final = final; this.bk = bk;
    this.access = { inputs: new Map(), outputs: new Map() };
    this.boot(identity, identity.startsWith("ota-") ? "Felucca Update" : "FM-1");
  }
  boot(identity, name) {
    this.identity = identity; this.waiting = null; this.queue = [];
    for (const m of [this.access.inputs, this.access.outputs]) { for (const p of m.values()) p.state = "disconnected"; m.clear(); }
    const id = Math.random().toString(36).slice(2);
    this.input = { id: "i" + id, name, state: "connected", onmidimessage: null, open: async () => {} };
    this.output = { id: "o" + id, name, state: "connected", open: async () => {}, send: (d) => {
      if (this.output.state !== "connected") throw new Error("InvalidStateError");
      setTimeout(() => this.rx(Array.from(d)), 1);
    } };
    this.access.inputs.set(this.input.id, this.input);
    this.access.outputs.set(this.output.id, this.output);
  }
  tx(bytes) { const i = this.input; setTimeout(() => { if (i.state === "connected" && i.onmidimessage) i.onmidimessage({ data: Uint8Array.from(bytes) }); }, 1); }
  rx(d) {
    if (d[0] === 0xF0 && d[1] === 0x7D && d[2] === 0x46 && d[3] === 0x4C) {
      this.bkFrames++;
      const side = this.bk && this.bk(this.identity), r = side && side.handle(d[4], d.slice(5, -1));
      if (r) this.tx([0xF0, 0x7D, 0x46, 0x4C, d[4], ...r, 0xF7]);
      return;
    }
    if (eq(d, HS)) {
      const t = [...new TextEncoder().encode(this.identity)];
      const body = [0, 0x59, 0x11, 0, 0, 0, ...t, ...new Array(28 - t.length).fill(0)];
      this.tx([0xF0, ...pack7(body), 0xF7]);
    } else if (eq(d, UPGRADE)) {
      this.upgrades++;
      this.queue = this.identity.startsWith("ota-")
        ? [...Array.from({ length: 6 }, (_, k) => [k * 512, 512]), [0xF0000000, 8]]
        : [[0, 64], [0x40, 160], [0x1000, 512], [0xE0000000, 8]];
      this.next();
    } else if (this.waiting) {
      const u = unpack7(d.slice(1, -1));
      const [addr, len] = this.waiting;
      const got = u.slice(14, 14 + (addr >= 0xE0000000 ? 8 : len));
      const want = addr >= 0xE0000000 ? [...new TextEncoder().encode("success"), 0] : Array.from(this.image.subarray(addr, addr + len));
      if (!eq(got, want)) this.bad++;
      this.waiting = null; this.served++;
      if (addr === 0xE0000000) setTimeout(() => this.boot(this.loader, "Felucca Update"), 300);
      else if (addr === 0xF0000000) setTimeout(() => this.boot(this.final, "FM-1"), 300);
      else this.next();
    }
  }
  next() {
    const r = this.queue.shift();
    if (!r) return;
    this.waiting = r;
    const [addr, len] = r;
    const u = [0, 0x59, 0x30, 0, 0, 0, 0, addr & 0xFF, (addr >>> 8) & 0xFF, (addr >>> 16) & 0xFF, (addr >>> 24) & 0xFF, len & 0xFF, len >> 8, 0];
    let s = 0; for (let i = 6; i < 14; i++) s += u[i]; u.push(~s & 0xFF);
    this.tx([0xF0, ...pack7(u), 0xF7]);
  }
}

function makePackage(product) {
  const raw = Uint8Array.from({ length: 20 * 48 + 0x2000 }, (_, i) => (i * 13 + 5) & 0xFF);
  for (let i = 0; i < 20; i++) raw[i * 48 + 47] = i < product.length ? (product.charCodeAt(i) + i + 1) & 0xFF : 0x7D;
  return raw;
}
function infoOnlySide(version) {
  return { handle: (cmd) => (cmd === 1 ? [...new TextEncoder().encode(version), 0, 0, 0, 0, 0, 0, 0, 0] : null) };
}
function backupSide(version, ids, objs = []) {
  const b = { objs: new Map(objs) };
  b.handle = (cmd, a) => {
    if (cmd === 1) return [...new TextEncoder().encode(version), 0, 0, 0, 0, 0, 0, 0, 0, 0x42, 1, 3];
    if (cmd === 65) {
      const out = [1, 0, ids.length];
      for (const id of ids) { const v = b.objs.get(id) || new Uint8Array(0); out.push(id, ...bkU32(v.length), ...bkU32(v.length ? bkCrc(v) : 0)); }
      return out;
    }
    if (cmd === 66) {
      const id = a[0], off = bkR32(a, 1), n = a[6] | a[7] << 7, v = b.objs.get(id);
      return [id, 0, ...bkU32(off), n & 127, n >> 7, ...bkPack(v.subarray(off, off + n))];
    }
    if (cmd >= 11 && cmd <= 14) return cmd === 12 ? [a[0], a[1], a[2], a[3], 0] : [a[0], 0];
    return null;
  };
  return b;
}
const fill = (n, seed) => Uint8Array.from({ length: n }, (_, i) => (i * 31 + seed) & 255);
const per = (n, magic, seed) => { const v = fill(n, seed); new DataView(v.buffer).setUint32(0, magic, true); return v; };
const feluccaData = () => [[0, fill(3584, 1)], [1, per(572, 0x50455234, 2)], [6, fill(3080, 4)]];

const pkgFetch = (raw) => async (url) => (url === META.pkg
  ? { ok: true, status: 200, arrayBuffer: async () => raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length) }
  : { ok: false, status: 404, arrayBuffer: async () => new ArrayBuffer(0) });
const settle = () => realSleep(30);
const midiOf = (dev) => ({ requestMIDIAccess: async () => dev.access });

const raw = makePackage(META.product), image = logicalImage(raw);
ok(productOf(raw) === "FM-1_92742", "pm test package: identity FM-1_92742");
const builtPkg = join(HERE, "../build/monkeypitch.fwsc");
if (existsSync(builtPkg)) ok(productOf(readFileSync(builtPkg)) === "FM-1_92742", "build/monkeypitch.fwsc: identity FM-1_92742");

// 1. Load & install over stock V15 -> FM-1_92742
{
  const dev = new FakeFM1(image, { identity: "FM-1_015", final: "FM-1_92742" });
  const p = runPage({ navigator: midiOf(dev), fetch: pkgFetch(raw) });
  await settle();
  ok(!p.error && p.$.status.textContent === "MonkeyPitch 0.14 · FM-1_92742" && !p.$.go.disabled, "load: status MonkeyPitch 0.14 · FM-1_92742, Install enabled");
  await p.$.go.fire("click");
  ok(p.$.status.textContent === en.done && p.$.bar.value === 100 && dev.bad === 0 && dev.identity === "FM-1_92742",
     "install over stock V15 -> ota-FM-1_900 -> FM-1_92742, Done");
}

// 2. Upgrade over upstream PurpleMonkey (FM-1_927) -> FM-1_92742 (allowed, no refusal!)
{
  const dev = new FakeFM1(image, { identity: "FM-1_927", final: "FM-1_92742", bk: (id) => (id === "FM-1_927" ? infoOnlySide("PurpleMonkey 0.12") : null) });
  const p = runPage({ navigator: midiOf(dev), fetch: pkgFetch(raw) });
  await settle();
  p.$["skip-backup"].checked = true;
  await p.$.go.fire("click");
  ok(dev.identity === "FM-1_92742" && dev.bad === 0 && p.$.status.textContent === en.done && p.$["force-box"].hidden !== false,
     "upgrade over PurpleMonkey 0.12 (FM-1_927) -> FM-1_92742 allowed cleanly");
}

// 3. Upgrade over existing MonkeyPitch (FM-1_92742) -> FM-1_92742 (allowed, no refusal!)
{
  const dev = new FakeFM1(image, { identity: "FM-1_92742", final: "FM-1_92742", bk: (id) => (id === "FM-1_92742" ? infoOnlySide("MonkeyPitch 0.13") : null) });
  const p = runPage({ navigator: midiOf(dev), fetch: pkgFetch(raw) });
  await settle();
  p.$["skip-backup"].checked = true;
  await p.$.go.fire("click");
  ok(dev.identity === "FM-1_92742" && dev.bad === 0 && p.$.status.textContent === en.done && p.$["force-box"].hidden !== false,
     "upgrade over MonkeyPitch 0.13 (FM-1_92742) -> FM-1_92742 allowed cleanly");
}

// 4. Install over Felucca 1.0 -> backup saved, NO restore offered (MonkeyPitch stores nothing)
{
  const fel = backupSide("FELUCCA 1.0", BACKUP_IDS, feluccaData());
  const dev = new FakeFM1(image, { identity: "FM-1_910", final: "FM-1_92742", bk: (id) => (id === "FM-1_910" ? fel : null) });
  const p = runPage({ navigator: midiOf(dev), fetch: pkgFetch(raw) });
  await settle();
  await p.$.go.fire("click");
  ok(p.downloads.length === 1 && dev.identity === "FM-1_92742" && p.confirms.length === 0 && p.$.status.textContent === en.done,
     "over Felucca 1.0: backup saved, installed FM-1_92742, no restore offered");
}

// 5. Refusal guard over Sloop & Felucca 0.9-BETA -> refuses with MonkeyPitch text; override works
{
  const dev = new FakeFM1(image, { identity: "FM-1_900", final: "FM-1_92742", bk: (id) => (id === "FM-1_900" ? infoOnlySide("FELUCCA SLOOP 2.2") : null) });
  const p = runPage({ navigator: midiOf(dev), fetch: pkgFetch(raw) });
  await settle();
  await p.$.go.fire("click");
  ok(p.$.status.textContent.includes("then install MonkeyPitch") && dev.upgrades === 0 && p.$["force-box"].hidden === false,
     "guard: over Sloop refused with MonkeyPitch message, override shown");
  p.$["force-risk"].checked = true;
  p.$["skip-backup"].checked = true;
  await p.$.go.fire("click");
  ok(p.confirms.length === 1 && p.confirms[0].startsWith("Install MonkeyPitch over Sloop") && dev.identity === "FM-1_92742",
     "guard: override confirmed -> installs FM-1_92742");
}

// 6. Resume from interrupted update (ota-FM-1_900) -> FM-1_92742
{
  const dev = new FakeFM1(image, { identity: "ota-FM-1_900", final: "FM-1_92742" });
  const p = runPage({ navigator: midiOf(dev), fetch: pkgFetch(raw) });
  await settle();
  await p.$.go.fire("click");
  ok(dev.identity === "FM-1_92742" && dev.bad === 0 && p.$.status.textContent === en.done, "resume: ota-FM-1_900 -> FM-1_92742, Done");
}

// 7. Return to official V15 from running MonkeyPitch (FM-1_92742)
{
  const stockImage = Uint8Array.from({ length: 0x2000 }, (_, i) => (i * 7) & 0xFF);
  const prelude = 'validateStockPackage = async () => ({ product: "FM-1_015", image: __stockImage, sha256: "test" });';
  const v15 = { size: STOCK_V15_SIZE, arrayBuffer: async () => new ArrayBuffer(STOCK_V15_SIZE) };
  const dev = new FakeFM1(stockImage, { identity: "FM-1_92742", loader: "ota-FM-1_015", final: "FM-1_015", bk: (id) => (id === "FM-1_92742" ? infoOnlySide("MonkeyPitch 0.14") : null) });
  const p = runPage({ navigator: midiOf(dev), fetch: pkgFetch(raw), prelude, extra: { __stockImage: stockImage } });
  await settle();
  p.$["stock-file"].files = [v15];
  await p.$["stock-file"].fire("change");
  await p.$["stock-go"].fire("click");
  ok(dev.identity === "FM-1_015" && dev.bad === 0 && p.$.status.textContent === en.done, "return to official V15 from MonkeyPitch (FM-1_92742) -> FM-1_015, Done");
}

if (failed) { console.error(`FAIL: ${failed} MonkeyPitch installer check(s) failed`); process.exit(1); }
console.log("MonkeyPitch installer tests passed");
