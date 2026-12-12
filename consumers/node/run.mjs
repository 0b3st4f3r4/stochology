// Consumer A: the normative fixture over the wasm boundary, walked step by step.
//
// It is a DOUBLÊ — a test double, not a product. It exercises the ABI the way a host
// would: it decodes `crates/stoch-core/vectors.kv`, writes each record into the caller's
// arena, calls the five exports and compares the answer with the row's declaration
// using the same canonical spelling the Rust harness uses. A divergence is an exit
// code, not a warning.
//
// Run: node consumers/node/run.mjs [--wasm PATH] [--vectors PATH]

import { readFileSync, existsSync, mkdirSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { ABI_VERSION, AbiError, open, toSafeNumber } from "../../adapters/ts/adapter.ts";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..", "..");
const defaultWasmPath = join(root, "target/wasm32-unknown-unknown/release/stoch_abi.wasm");
const defaultVectors = join(root, "crates/stoch-core/vectors.kv");
// Some hosts mount /tmp as a small tmpfs and the linker dies mid-link there.
// Use the caller's TMPDIR when it has one, and keep the fallback inside $HOME.
const tmpFallback = join(homedir(), ".cache", "rs-tmp");

const args = process.argv.slice(2);
function flagValue(flag) {
  const index = args.indexOf(flag);
  if (index < 0) return null;
  const value = args[index + 1];
  if (!value || value.startsWith("--")) {
    console.error(`${flag} requires a path argument`);
    process.exit(2);
  }
  return resolve(value);
}
const vectorsPath = flagValue("--vectors") ?? defaultVectors;
const explicitWasmPath = flagValue("--wasm");
const wasmPath = explicitWasmPath ?? defaultWasmPath;

// ---- the module ----------------------------------------------------------

function loadWasm() {
  if (!existsSync(wasmPath)) {
    if (explicitWasmPath !== null) {
      console.error(`explicit --wasm path not found: ${wasmPath}`);
      process.exit(2);
    }
    if (!process.env.TMPDIR) mkdirSync(tmpFallback, { recursive: true });
    const built = spawnSync(
      "cargo",
      ["build", "--offline", "--release", "-p", "stoch-abi", "--target", "wasm32-unknown-unknown"],
      {
        cwd: root,
        stdio: "inherit",
        env: { ...process.env, TMPDIR: process.env.TMPDIR ?? tmpFallback },
      },
    );
    if (built.status !== 0 || !existsSync(wasmPath)) {
      console.error(`cannot build ${wasmPath}; run the same command by hand`);
      process.exit(2);
    }
  }
  return new Uint8Array(readFileSync(wasmPath));
}

// ---- the fixture ---------------------------------------------------------

function loadFixtureToml() {
  const path = join(root, "crates/stoch-vectors/fixture.toml");
  const text = readFileSync(path, "utf8");
  const out = {};
  let section = "";
  let arrayKey = null;
  let arrayBuf = [];
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.replace(/#.*$/, "").trim();
    if (!line) continue;
    if (arrayKey !== null) {
      if (line.endsWith("]")) {
        arrayBuf.push(line.slice(0, -1));
        const items = [...arrayBuf.join(" ").matchAll(/"([^"]*)"/g)].map((m) => m[1]);
        out[section][arrayKey] = items;
        arrayKey = null;
        arrayBuf = [];
      } else {
        arrayBuf.push(line);
      }
      continue;
    }
    if (line.startsWith("[") && line.endsWith("]")) {
      section = line.slice(1, -1).trim();
      out[section] = out[section] ?? {};
      continue;
    }
    const eq = line.indexOf("=");
    if (eq < 0) continue;
    const key = line.slice(0, eq).trim();
    const val = line.slice(eq + 1).trim();
    if (val.startsWith("[")) {
      if (val.endsWith("]")) {
        out[section][key] = [...val.slice(1, -1).matchAll(/"([^"]*)"/g)].map((m) => m[1]);
      } else {
        arrayKey = key;
        arrayBuf = [val.slice(1)];
      }
      continue;
    }
    const cleaned = val.replace(/_/g, "");
    if (!/^-?\d+$/.test(cleaned)) {
      throw new Error(`fixture.toml: invalid integer for ${section}.${key}`);
    }
    out[section][key] = BigInt(cleaned);
  }
  return out;
}

const FIXTURE_CFG = loadFixtureToml();
const KEYS = FIXTURE_CFG.schema.columns;
const COLUMNS = KEYS.length;
const COLUMN_OF = new Map(KEYS.map((key, column) => [key, column]));
const col = (name) => {
  const idx = COLUMN_OF.get(name);
  if (idx === undefined) throw new Error(`fixture.toml: missing column ${name}`);
  return idx;
};
const C = {
  id: col("id"), fn: col("fn"), tape: col("tape"), instrument: col("instrument"),
  missingSlot: col("missing_slot"), tts: col("tts"), ttr: col("ttr"),
  l: col("l"), u: col("u"), c: col("c"), r: col("r"),
  reversible: col("reversible"), govCorrupt: col("gov_corrupt"),
  vitalFloor: col("vital_floor"), govFloor: col("gov_floor"),
  epi: col("epi"), vital: col("vital"), gov: col("gov"),
  site: col("site"), proposition: col("proposition"), stepIndex: col("step_index"),
  mEpi: col("m_epi"), mVital: col("m_vital"), mGov: col("m_gov"),
  absorbed: col("absorbed"), lethalOmission: col("lethal_omission"),
  reopenSealed: col("reopen_sealed"), basin: col("basin"),
  expectVariant: col("expect_variant"), expectCause: col("expect_cause"),
  expectConstraint: col("expect_constraint"), expectFraction: col("expect_fraction"),
  expectVerdict: col("expect_verdict"), expectBinding: col("expect_binding_axis"),
  expectReason: col("expect_reason"), expectError: col("expect_error"),
};
const FN = {
  step: FIXTURE_CFG.functions.step,
  accept: FIXTURE_CFG.functions.accept,
  diagnose: FIXTURE_CFG.functions.diagnose,
  seal: FIXTURE_CFG.functions.seal,
};
const ABSENT_MARKER = FIXTURE_CFG.schema.absent;

/// One record per line, `key=value` pairs separated by a single space. A key the
/// record does not name is absent, which is `-1` for the reader below.
function parse(text) {
  const rows = [];
  for (const [index, raw] of text.split("\n").entries()) {
    const line = raw.trim();
    if (line.length === 0 || line.startsWith("#")) continue;
    const values = new Array(COLUMNS).fill(ABSENT_MARKER);
    let id = "";
    for (const field of line.split(" ")) {
      const equals = field.indexOf("=");
      if (equals < 0) throw new Error(`line ${index + 1}: ${field} is not key=value`);
      const key = field.slice(0, equals);
      const spelling = field.slice(equals + 1);
      const column = COLUMN_OF.get(key);
      if (column === undefined) throw new Error(`line ${index + 1}: unknown key ${key}`);
      if (column === 0) {
        id = spelling;
        continue;
      }
      if (!/^-?\d+$/.test(spelling)) {
        throw new Error(`line ${index + 1}: key ${key} is not an integer: ${spelling}`);
      }
      values[column] = BigInt(spelling);
    }
    if (id === "") throw new Error(`line ${index + 1}: record without an id`);
    rows.push({ id, values });
  }
  return rows;
}

const at = (row, column) => row.values[column];
const flag = (row, column) => (at(row, column) === 1n ? 1 : 0);
const score = (value) => (value < 0n ? -1n : value);
const dash = (value) => (value < 0n ? "-" : value.toString());

/** The fixture's own declaration, spelled as the Rust harness spells it. */
function expectedLine(row) {
  const fn = at(row, C.fn);
  const error = at(row, C.expectError);
  if (error !== 0n) {
    const name = Object.keys(FN).find((key) => FN[key] === fn) ?? `fn=${fn}`;
    return `${name} err=${error}`;
  }
  if (fn === FN.step) {
    const variant = at(row, C.expectVariant);
    return `step regime=${variant} cause=${dash(at(row, C.expectCause))} constraint=${dash(
      at(row, C.expectConstraint),
    )} fraction=${dash(at(row, C.expectFraction))} missing=${
      variant === 3n ? at(row, C.missingSlot) : "-"
    }`;
  }
  if (fn === FN.accept) {
    const verdict = at(row, C.expectVerdict);
    if (verdict === 0n) return "accept verdict=0";
    if (verdict === 1n) {
      const site = at(row, C.site);
      const margin =
        site <= 3n ? at(row, C.mEpi) : site <= 5n ? at(row, C.mVital) : at(row, C.mGov);
      return `accept verdict=1 site=${site} margin=${margin}`;
    }
    if (verdict === 2n) {
      return `accept verdict=2 proposition=${at(row, C.proposition)} site=${at(
        row,
        C.site,
      )} step=${at(row, C.stepIndex)}`;
    }
    return `accept verdict=${verdict} reason=${at(row, C.expectReason)}`;
  }
  if (fn === FN.diagnose) {
    const absorbed = at(row, C.absorbed) === 1n;
    const binding = at(row, C.expectBinding);
    const r = at(row, C.r);
    return `diagnose binding=${binding <= 0n ? "-" : binding} absorbed=${absorbed ? 1 : 0} ruin=${
      absorbed ? "0" : "-"
    } reserve=${r > 0n ? r : 0n} epi=${dash(at(row, C.epi))} vital=${
      absorbed ? "-" : dash(at(row, C.vital))
    } gov=${dash(at(row, C.gov))} basin=${dash(at(row, C.basin))}`;
  }
  if (fn === FN.seal) return "seal sealed";
  return `fn=${fn}`;
}

// ---- the row on the wire -------------------------------------------------

const BASE = {
  instrument: 0,
  missingSlot: 0,
  l: 0n,
  u: 0n,
  c: 0n,
  b: 0n,
  r: 0n,
  tts: 0n,
  ttrEff: 0n,
  nEff: FIXTURE_CFG.defaults.n_eff,
  defect: FIXTURE_CFG.defaults.defect,
  reversible: 1,
  govCorrupt: 0,
  vitalFloor: 0,
  govFloor: 0,
  tape: 1,
  site: 0,
  acceptThreshold: FIXTURE_CFG.defaults.accept_threshold,
  bandWidth: FIXTURE_CFG.defaults.band_width,
  guard: [-1n, -1n, -1n, -1n, -1n, -1n, -1n],
  budget: FIXTURE_CFG.defaults.budget_limit,
  elapsed: FIXTURE_CFG.defaults.budget_elapsed,
  proposition: 0,
  stepIndex: -1,
  lethalOmission: 0,
  reopenSealed: 0,
};

function stateOf(row) {
  const fn = at(row, C.fn);
  const instrument = at(row, C.instrument) === 1n ? 1 : 0;
  const sealedAll = (value) => Array.from({ length: 7 }, () => value);
  // A step row carries one margin, read on all seven sites; a seal row declares the
  // flat 500_000 the core's seal vectors use; an accept row derives the axis
  // readings from the counts and the per-axis margins it declares.
  const mEpi = at(row, C.mEpi);
  let guard = sealedAll(mEpi > 0n ? mEpi : 0n);
  if (fn === FN.seal) guard = sealedAll(500_000n);
  if (fn === FN.accept) {
    guard = [-1n, -1n, -1n, -1n, -1n, -1n, -1n];
    const axis = (count, margin, first, last) => {
      if (count >= 1n) guard[first] = score(margin);
      for (let k = first + 1; k <= last; k += 1) guard[k] = -1n;
    };
    axis(at(row, C.epi), at(row, C.mEpi), 0, 2);
    axis(at(row, C.vital), at(row, C.mVital), 3, 4);
    axis(at(row, C.gov), at(row, C.mGov), 5, 6);
  }
  const rVal = at(row, C.r);
  const siteVal = at(row, C.site);
  const propVal = at(row, C.proposition);
  return {
    ...BASE,
    instrument,
    missingSlot: instrument === 1 ? toSafeNumber(at(row, C.missingSlot)) : 0,
    l: at(row, C.l),
    u: at(row, C.u),
    c: at(row, C.c),
    r: fn === FN.accept || fn === FN.step ? (rVal > 0n ? rVal : 0n) : rVal,
    tts: at(row, C.tts),
    ttrEff: at(row, C.ttr),
    reversible: flag(row, C.reversible),
    govCorrupt: flag(row, C.govCorrupt),
    vitalFloor: flag(row, C.vitalFloor),
    govFloor: flag(row, C.govFloor),
    tape: at(row, C.tape) === 0n ? 0 : 1,
    site: siteVal > 0n ? toSafeNumber(siteVal) : 0,
    proposition: propVal > 0n ? toSafeNumber(propVal) : 0,
    stepIndex: toSafeNumber(at(row, C.stepIndex)),
    lethalOmission: flag(row, C.lethalOmission),
    reopenSealed: flag(row, C.reopenSealed),
    guard,
  };
}

/** Whether this row's declaration can be written on the wire at all. */
function inexpressible(row) {
  if (at(row, C.fn) !== FN.accept) return null;
  const axes = [
    ["epistemic", C.epi, C.mEpi],
    ["vital", C.vital, C.mVital],
    ["governance", C.gov, C.mGov],
  ];
  for (const [name, countColumn, marginColumn] of axes) {
    const count = at(row, countColumn);
    const margin = at(row, marginColumn);
    if (count > 1n) return `${name} count ${count} > 1 is not derivable from seven readings`;
    if (count === 1n && margin < 0n) {
      return `${name} count 1 with an absent reading: the wire derives the count from the readings`;
    }
    if (count === 0n && margin >= 0n) {
      return `${name} count 0 with a present reading: the wire derives the count from the readings`;
    }
  }
  return null;
}

function observedLine(core, row) {
  const fn = at(row, C.fn);
  try {
    if (fn === FN.step || fn === FN.seal) {
      const regime = core.step(stateOf(row));
      if (fn === FN.seal) return "seal sealed";
      return `step regime=${regime.tag} cause=${dash(BigInt(regime.cause ?? -1))} constraint=${dash(
        BigInt(regime.constraint ?? -1),
      )} fraction=${regime.fraction === null ? "-" : regime.fraction.toString()} missing=${
        regime.missing === null ? "-" : regime.missing
      }`;
    }
    if (fn === FN.accept) {
      const verdict = core.accept(stateOf(row));
      if (verdict.tag === 0) return "accept verdict=0";
      if (verdict.tag === 1) {
        return `accept verdict=1 site=${verdict.site} margin=${verdict.margin.toString()}`;
      }
      if (verdict.tag === 2) {
        return `accept verdict=2 proposition=${verdict.proposition} site=${verdict.site} step=${verdict.atStep.toString()}`;
      }
      return `accept verdict=${verdict.tag} reason=${verdict.reason}`;
    }
    if (fn === FN.diagnose) {
      const absorbed = at(row, C.absorbed) === 1n;
      const rVal = at(row, C.r);
      const view = core.diagnose([
        {
          sEpi: score(at(row, C.epi)),
          sVital: score(at(row, C.vital)),
          sGov: score(at(row, C.gov)),
          thetaBasin: score(at(row, C.basin)),
          absorbed: absorbed ? 1 : 0,
          reserve: rVal > 0n ? toSafeNumber(rVal) : 0,
        },
      ]);
      const value = (big) => (big < 0n ? "-" : big.toString());
      return `diagnose binding=${view.bindingAxis === 0 ? "-" : view.bindingAxis} absorbed=${
        view.absorbed
      } ruin=${view.ruinStep < 0n ? "-" : view.ruinStep.toString()} reserve=${value(
        view.terminalReserve,
      )} epi=${value(view.sEpi)} vital=${absorbed ? "-" : value(view.sVital)} gov=${value(
        view.sGov,
      )} basin=${value(view.thetaBasin)}`;
    }
    return `fn=${fn}`;
  } catch (error) {
    const name =
      fn === FN.seal ? "seal" : fn === FN.accept ? "accept" : fn === FN.diagnose ? "diagnose" : "step";
    if (error instanceof AbiError && error.abiCode === "E_CORE" && error.coreCode !== null) {
      return `${name} err=${error.coreCode}`;
    }
    throw error;
  }
}

// ---- the run -------------------------------------------------------------

const bytes = loadWasm();
const core = open(bytes, ABI_VERSION);
const digest = createHash("sha256").update(readFileSync(vectorsPath)).digest("hex");
if (core.digestHex() !== digest) {
  console.error(`fixture digest diverges: module ${core.digestHex()}, file ${digest}`);
  process.exit(1);
}

const rows = parse(readFileSync(vectorsPath, "utf8"));
const skipped = [];
const diverged = [];
let compared = 0;

console.log(`— consumer A: ${rows.length} rows over the wire, digest ${digest.slice(0, 12)}… —`);
for (const row of rows) {
  const reason = inexpressible(row);
  if (reason !== null) {
    skipped.push({ id: row.id, reason });
    console.log(`${row.id} SKIP ${reason}`);
    continue;
  }
  const expected = expectedLine(row);
  const actual = observedLine(core, row);
  compared += 1;
  const fn = at(row, C.fn);
  const head = actual.includes(" err=")
    ? `err=${actual.match(/err=(-?\d+)/)?.[1] ?? "?"}`
    : fn === FN.step
      ? `regime=${actual.match(/regime=(\d+)/)?.[1] ?? "?"}`
      : fn === FN.accept
        ? `verdict=${actual.match(/verdict=(\d+)/)?.[1] ?? "?"}`
        : fn === FN.diagnose
          ? "fold"
          : "seal";
  console.log(`${row.id} ${head}`);
  const same = expected === actual;
  if (!same) {
    diverged.push({ id: row.id, expected, actual });
    console.error(`MISMATCH ${row.id}\n  declared: ${expected}\n  returned: ${actual}`);
  }
}

// Two rows cannot be written on this wire at all, and the set is declared rather than
// counted so that a new inexpressible row cannot hide inside a matching total.
const DECLARED_SKIPS = new Set(["a10", "a11"]); // README limits L2, L3
console.log(
  `\n${compared} rows compared, ${skipped.length} declared inexpressible, ${diverged.length} diverging`,
);
const skippedIds = new Set(skipped.map((entry) => entry.id));
const lost = [...DECLARED_SKIPS].filter((id) => !skippedIds.has(id));
const grown = [...skippedIds].filter((id) => !DECLARED_SKIPS.has(id));
if (lost.length !== 0 || grown.length !== 0) {
  console.error(
    `the set of inexpressible rows changed: now writable [${lost.join(", ")}], newly inexpressible [${grown.join(", ")}]`,
  );
  process.exit(1);
}
if (diverged.length !== 0) process.exit(1);
console.log("consumer A agrees with the normative vectors");
