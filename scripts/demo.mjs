// Live demo on GenLayer Studio against three real manuscript scans, pinned by SHA-256 (hosted for PageScribe).
// Resumable: finished steps are kept in docs/demo-run.json and skipped on the next run.
//
//   node scripts/demo.mjs <scanquote> <escrow>

import { existsSync, mkdirSync, readFileSync, writeFileSync } from "fs";
import { homedir } from "os";
import { createAccount, generatePrivateKey } from "genlayer-js";
import { GEN, balance, client, fmt, fund, log, quiet, read, setContract, sleep, write } from "./studio.mjs";

const [READER, ESCROW] = process.argv.slice(2);
if (!/^0x[0-9a-fA-F]{40}$/.test(READER || "") || !/^0x[0-9a-fA-F]{40}$/.test(ESCROW || "")) {
  throw new Error("usage: node scripts/demo.mjs <scanquote> <escrow>");
}

const DIR = `${homedir()}/.config/genlayer-demos`;
const KEYS = `${DIR}/scanquote-demo.json`;
mkdirSync(DIR, { recursive: true, mode: 0o700 });
const keys = existsSync(KEYS) ? JSON.parse(readFileSync(KEYS, "utf8")) : { scout: generatePrivateKey(), payer: generatePrivateKey(), payee: generatePrivateKey() };
writeFileSync(KEYS, JSON.stringify(keys), { mode: 0o600 });
const scout = client(createAccount(keys.scout));
const payer = client(createAccount(keys.payer));
const payee = client(createAccount(keys.payee));

const OUT = new URL("../docs/demo-run.json", import.meta.url);
mkdirSync(new URL("../docs/", import.meta.url), { recursive: true });
const run = existsSync(OUT) ? JSON.parse(readFileSync(OUT, "utf8")) : { reader: READER, escrow: ESCROW, steps: [] };
if (run.reader !== READER || run.escrow !== ESCROW) throw new Error(`docs/demo-run.json is for ${run.reader} / ${run.escrow}`);
const save = () => writeFileSync(OUT, JSON.stringify(run, null, 2));

async function step(name, fn) {
  const done = run.steps.find((s) => s.name === name);
  if (done) {
    console.log(`skip ${name} (done)`);
    return done.note;
  }
  console.log(`\n== ${name}`);
  const before = log.length;
  const note = await fn();
  run.steps.push({ name, at: new Date().toISOString(), note: note ?? null, txs: log.slice(before) });
  save();
  if (note) console.log("  ->", typeof note === "string" ? note : JSON.stringify(note));
  return note;
}

const BASE = "https://pagescribe-scans.vercel.app/pages";
const SCANS = {
  dimsdale: { url: `${BASE}/dimsdale.png`, sha256: "575bddc820b7cfd7714d5d0e89a0bd0a7f94ac49108bc7afda997fef7afbcf15" },
  brocklesby: { url: `${BASE}/brocklesby.png`, sha256: "66d75e74cfc1f5a29efa5966fa4dd1acf03035f7d507f29ce7ece7138a0dedda" },
  hawkins: { url: `${BASE}/hawkins.png`, sha256: "f80b14c0d94385e9207ebcd64fd514b859fda7fd525c35e1d93c794394fc6931" },
};
const LINE = "120,525,1030,150"; // the line of the Dimsdale letter with the sum
const SUM = (s) => `for the sum of ${s} payable ten Days`;

const record = async (scan, box, quote) => {
  setContract(READER);
  return JSON.parse(await read(scout, "get_record", [SCANS[scan].sha256, box, quote]));
};
/** One reading; returns the record afterwards. */
async function check(scan, box, quote, url = SCANS[scan].url) {
  setContract(READER);
  await write(scout, "scout", "check", [url, SCANS[scan].sha256, box, quote]);
  const rec = await record(scan, box, quote);
  const last = rec.last;
  return { status: rec.status, state: last.state, verdict: last.verdict, scores: last.scores, matched: last.matched, change: last.change };
}
/** Wait out the ten-minute gap since this record's last reading. */
async function gap(scan, box, quote) {
  const rec = await record(scan, box, quote);
  if (!rec) return;
  const wait = Date.parse(`${rec.checked_at}Z`) + 10 * 60_000 + 20_000 - Date.now();
  if (wait > 0) {
    console.log(`  waiting ${Math.ceil(wait / 1000)} s for the ten-minute gap`);
    await sleep(wait);
  }
}
/** Read until a firm verdict, at most three times (an unclear reading changes nothing). */
async function settle(scan, box, quote) {
  let out;
  for (let i = 0; i < 3; i++) {
    await gap(scan, box, quote);
    out = await check(scan, box, quote);
    if (out.verdict !== "UNCLEAR") break;
  }
  return out;
}
const escrow = (c, who, fn, args, value = 0n, opts) => {
  setContract(ESCROW);
  return write(c, who, fn, args, value, opts);
};

for (const c of [scout, payer, payee]) await fund(c.account.address, 5n);
await sleep(3000);

// --- reading real scans ------------------------------------------------------------------------------------------
await step("Dimsdale, the sum's line: says £250", () => settle("dimsdale", LINE, SUM("£250")));
await step("Dimsdale, the same line: does not say £280", () => settle("dimsdale", LINE, SUM("£280")));
await step("Dimsdale, the same line: does not hold a quote from another line", () =>
  settle("dimsdale", LINE, "I beg my respects to Mrs Samborski"));
await step("Dimsdale, whole page: says the draught sentence", () =>
  settle("dimsdale", "", "I therefore enclose a Draught for the sum of £250"));
await step("Hawkins, whole page: dated Feby 8th 1794", () => settle("hawkins", "", "John Hawkins Dorchester Feby 8th 1794"));
await step("Hawkins, whole page: not dated 1795", () => settle("hawkins", "", "John Hawkins Dorchester Feby 8th 1795"));
await step("Brocklesby, whole page: the two birds and two cats", () =>
  settle("brocklesby", "", "I gave these two birds to two cats"));
await step("another file at the URL: Brocklesby's scan served for Dimsdale's hash changes nothing", () =>
  check("dimsdale", "", "Revd Sir The sincere disposition I feel", SCANS.brocklesby.url));

// --- the example consumer ----------------------------------------------------------------------------------------
const PAYEE = payee.account.address;
const D = SCANS.dimsdale.sha256;
await step("escrow 0: 0.5 GEN for the payee once the line says £250", async () => {
  const row = await escrow(payer, "payer", "create", [PAYEE, D, LINE, SUM("£250"), 60, "the £250 draught"], GEN / 2n);
  return { id: row.returned };
});
await step("escrow 0: released (ScanQuote says it)", async () => {
  await escrow(scout, "scout", "release", [0]);
  setContract(ESCROW);
  return JSON.parse(await read(scout, "get_escrow", [0])).state;
});
await step("escrow 1: 0.3 GEN on the line saying £280, refundable after 10 minutes", async () => {
  const row = await escrow(payer, "payer", "create", [PAYEE, D, LINE, SUM("£280"), 10, "a sum the letter does not say"], (3n * GEN) / 10n);
  return { id: row.returned };
});
await step("escrow 1: release refused", async () => (await escrow(scout, "scout", "release", [1], 0n, { expectError: true })).refused);
await step("escrow 1: refund before the deadline refused", async () => (await escrow(payer, "payer", "refund", [1], 0n, { expectError: true })).refused);
await step("escrow 1: refunded after the deadline", async () => {
  setContract(ESCROW);
  const e = JSON.parse(await read(scout, "get_escrow", [1]));
  const wait = Date.parse(`${e.refund_after.slice(0, 19)}Z`) + 30_000 - Date.now();
  if (wait > 0) {
    console.log(`  waiting ${Math.ceil(wait / 1000)} s for the deadline`);
    await sleep(wait);
  }
  await escrow(payer, "payer", "refund", [1]);
  return JSON.parse(await read(scout, "get_escrow", [1])).state;
});
await step("withdrawals and books", async () => {
  const before = await balance(PAYEE);
  await escrow(payee, "payee", "withdraw", []);
  await escrow(payer, "payer", "withdraw", []);
  await quiet();
  setContract(ESCROW);
  const t = JSON.parse(await read(scout, "totals"));
  const onChain = await balance(ESCROW);
  const ok = BigInt(t.held) + BigInt(t.owed) === onChain;
  return { totals: t, balance: onChain.toString(), books: ok ? "OK" : "MISMATCH", payee_received: fmt((await balance(PAYEE)) - before) };
});

// --- the record does not move --------------------------------------------------------------------------------------
await step("Dimsdale, the sum's line read again: still £250", async () => {
  await gap("dimsdale", LINE, SUM("£250"));
  return check("dimsdale", LINE, SUM("£250"));
});

setContract(READER);
run.stats = JSON.parse(await read(scout, "stats"));
save();
console.log("\nstats", JSON.stringify(run.stats));

