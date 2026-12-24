// WebWorker / `worker_threads` ABI v3 reference consumer parity runner.
//
// Drives all 60 rows of `crates/stoch-core/vectors.kv` across the isolated
// `worker_threads` boundary (`worker.mjs`), plus explicit `AxisMask`/`bindingSetWithin`
// parity and strict ex-post diagnostic-vs-control isolation assertions.
//
// Run: node consumers/webworker/run.mjs [--wasm PATH] [--vectors PATH]

import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import {
  ABI_VERSION,
  AXIS_MASK_EPI,
  AXIS_MASK_GOV,
  AXIS_MASK_VITAL,
  AbiError,
  AxisMask,
  MAX_ABS,
  isFrozenDiagnosis,
  openWorker,
  toSafeNumber,
} from "./worker.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..", "..");
const defaultWasmPath = join(root, "target/wasm32-unknown-unknown/release/stoch_abi.wasm");
const defaultVectors = join(root, "crates/stoch-core/vectors.kv");
const tmpBase = join(process.env.XDG_CACHE_HOME || join(homedir(), ".cache"), "stoch-tmp");

const args = process.argv.slice(2);
function parseCliArgs(argv) {
  let vectors = null;
  let wasm = null;
  for (let i = 0; i < argv.length; i += 1) {
    const tok = argv[i];
    if (tok === "--help" || tok === "-h") {
      console.log("Usage: node consumers/webworker/run.mjs [--wasm PATH] [--vectors PATH]");
      process.exit(0);
    }
    if (tok === "--wasm" || tok === "--vectors") {
      const val = argv[++i];
      if (!val || val.startsWith("--")) {
        console.error(`${tok} requires a path argument`);
        process.exit(2);
      }
      if (tok === "--wasm") wasm = resolve(val);
      else vectors = resolve(val);
    } else if (tok.startsWith("--wasm=")) {
      const val = tok.slice("--wasm=".length);
      if (!val) { console.error("--wasm requires a path argument"); process.exit(2); }
      wasm = resolve(val);
    } else if (tok.startsWith("--vectors=")) {
      const val = tok.slice("--vectors=".length);
      if (!val) { console.error("--vectors requires a path argument"); process.exit(2); }
      vectors = resolve(val);
    } else {
      console.error(`unknown argument: ${tok}\nUsage: node consumers/webworker/run.mjs [--wasm PATH] [--vectors PATH]`);
      process.exit(2);
    }
  }
  return { vectors, wasm };
}
const cli = parseCliArgs(args);
const vectorsPath = cli.vectors ?? defaultVectors;
const explicitWasmPath = cli.wasm;
const wasmPath = explicitWasmPath ?? defaultWasmPath;
if (!existsSync(vectorsPath)) {
  console.error(`vectors file not found: ${vectorsPath}`);
  process.exit(2);
}

// ---- the module ----------------------------------------------------------

function loadWasm() {
  if (!existsSync(wasmPath)) {
    if (explicitWasmPath !== null) {
      console.error(`explicit --wasm path not found: ${wasmPath}`);
      process.exit(2);
    }
    const callerTmp = process.env.TMPDIR && process.env.TMPDIR.trim() ? process.env.TMPDIR : null;
    let ownedTmp = null;
    try {
      if (!callerTmp) {
        mkdirSync(tmpBase, { recursive: true });
        ownedTmp = mkdtempSync(join(tmpBase, "stoch-ww-build-"));
      }
      const built = spawnSync(
        "cargo",
        ["build", "--offline", "--locked", "--release", "-p", "stoch-abi", "--target", "wasm32-unknown-unknown"],
        {
          cwd: root,
          stdio: "inherit",
          env: {
            ...process.env,
            TMPDIR: callerTmp || ownedTmp,
            CARGO_BUILD_JOBS: process.env.CARGO_BUILD_JOBS || "4",
          },
        },
      );
      if (built.status !== 0 || !existsSync(wasmPath)) {
        console.error(`cannot build ${wasmPath}; run the same command by hand`);
        process.exit(2);
      }
    } finally {
      if (ownedTmp) rmSync(ownedTmp, { recursive: true, force: true });
    }
  }
  return new Uint8Array(readFileSync(wasmPath));
}

// ---- the fixture ---------------------------------------------------------

const valStartsArray = (line) => {
  const eq = line.indexOf("=");
  return eq >= 0 && line.slice(eq + 1).trimStart().startsWith("[");
};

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
    if (arrayKey !== null || valStartsArray(line)) {
      if (arrayKey !== null) {
        arrayBuf.push(line.endsWith("]") ? line.slice(0, -1) : line);
      } else {
        const eq = line.indexOf("=");
        arrayKey = line.slice(0, eq).trim();
        const val = line.slice(eq + 1).trim();
        arrayBuf = [val.endsWith("]") ? val.slice(1, -1) : val.slice(1)];
      }
      if (line.endsWith("]")) {
        out[section][arrayKey] = [...arrayBuf.join(" ").matchAll(/"([^"]*)"/g)].map((m) => m[1]);
        arrayKey = null;
        arrayBuf = [];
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
    const cleaned = line.slice(eq + 1).trim().replace(/_/g, "");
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
  reopenSealed: col("reopen_sealed"), basinUnverified: col("basin_unverified"), basin: col("basin"),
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
const dash = (value) => (value == null || value < 0 ? "-" : value.toString());
const fnName = (fn) => Object.keys(FN).find((key) => FN[key] === fn) ?? `fn=${fn}`;

function expectedLine(row) {
  const fn = at(row, C.fn);
  const error = at(row, C.expectError);
  if (error !== 0n) {
    return `${fnName(fn)} err=${error}`;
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
  basinUnverified: 0,
  initiative: 0,
  metisFirewallBreached: 0,
  commitmentUnbonded: 0,
};

function stateOf(row) {
  const fn = at(row, C.fn);
  const instrument = at(row, C.instrument) === 1n ? 1 : 0;
  const sealedAll = (value) => new Array(7).fill(value);
  let guard;
  if (fn === FN.accept) {
    guard = sealedAll(-1n);
    const axis = (count, margin, first) => {
      if (count >= 1n) guard[first] = score(margin);
    };
    axis(at(row, C.epi), at(row, C.mEpi), 0);
    axis(at(row, C.vital), at(row, C.mVital), 3);
    axis(at(row, C.gov), at(row, C.mGov), 5);
  } else {
    const mEpi = at(row, C.mEpi);
    guard = sealedAll(fn === FN.seal ? 500_000n : mEpi > 0n ? mEpi : 0n);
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
    basinUnverified: flag(row, C.basinUnverified),
    guard,
  };
}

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

async function observedLine(worker, row) {
  const fn = at(row, C.fn);
  try {
    if (fn === FN.step || fn === FN.seal) {
      const regime = await worker.step(stateOf(row));
      if (fn === FN.seal) return "seal sealed";
      return `step regime=${regime.tag} cause=${dash(regime.cause)} constraint=${dash(
        regime.constraint,
      )} fraction=${dash(regime.fraction)} missing=${dash(regime.missing)}`;
    }
    if (fn === FN.accept) {
      const verdict = await worker.accept(stateOf(row));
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
      const view = await worker.diagnose([
        {
          sEpi: score(at(row, C.epi)),
          sVital: score(at(row, C.vital)),
          sGov: score(at(row, C.gov)),
          thetaBasin: score(at(row, C.basin)),
          absorbed: absorbed ? 1 : 0,
          reserve: rVal > 0n ? toSafeNumber(rVal) : 0,
        },
      ]);
      assert.equal(isFrozenDiagnosis(view), true, "diagnose response must be a frozen ex-post view");
      return `diagnose binding=${view.bindingAxis === 0 ? "-" : view.bindingAxis} absorbed=${
        view.absorbed
      } ruin=${dash(view.ruinStep)} reserve=${dash(view.terminalReserve)} epi=${dash(
        view.sEpi,
      )} vital=${absorbed ? "-" : dash(view.sVital)} gov=${dash(view.sGov)} basin=${dash(
        view.thetaBasin,
      )}`;
    }
    return `fn=${fn}`;
  } catch (error) {
    if (error instanceof AbiError && error.abiCode === "E_CORE" && error.coreCode !== null) {
      return `${fnName(fn)} err=${error.coreCode}`;
    }
    throw error;
  }
}

async function assertAbiErrorAsync(fn, abiCode, coreCode) {
  await assert.rejects(
    fn,
    (error) =>
      error instanceof AbiError &&
      error.abiCode === abiCode &&
      (coreCode === undefined || error.coreCode === coreCode),
  );
}

// ---- boundary, AxisMask, and ex-post isolation assertions ----------------

async function verifyWorkerIsolation(worker, digest) {
  assert.equal(ABI_VERSION, 3n);
  assert.equal(worker.version, 3n);
  assert.equal("memory" in worker, false, "linear memory must not be exposed on worker client");
  assert.equal("buffer" in worker, false, "linear buffer must not be exposed on worker client");

  const info = await worker.info();
  assert.equal(info.version, 3n);
  assert.equal("memory" in info, false);
  assert.equal("buffer" in info, false);
  for (const val of Object.values(info)) {
    assert.equal(val instanceof WebAssembly.Memory, false);
    assert.equal(val instanceof ArrayBuffer, false);
    assert.equal(typeof SharedArrayBuffer !== "undefined" && val instanceof SharedArrayBuffer, false);
  }
  assert.deepEqual(
    [...info.exportNames].sort(),
    ["abi_version", "accept", "accept_sentence", "diagnose", "memory", "step", "step_bilateral", "vectors_hash"],
  );

  assert.equal(await worker.digestHex(), digest);
  assert.equal((await worker.digest()).length, 32);
}

async function verifyAxisMaskParity(worker) {
  assert.equal(AXIS_MASK_EPI, 1);
  assert.equal(AXIS_MASK_VITAL, 2);
  assert.equal(AXIS_MASK_GOV, 4);
  assert.deepEqual(AxisMask, { EPI: 1, VITAL: 2, GOV: 4 });

  const tied = await worker.diagnose([
    { sEpi: 400_000n, sVital: 400_000n, sGov: 450_000n, thetaBasin: 500_000n, absorbed: 0, reserve: 10 },
  ]);
  assert.equal(tied.bindingAxis, 1);
  assert.equal(tied.bindingMask, AXIS_MASK_EPI | AXIS_MASK_VITAL);
  assert.equal(await worker.bindingSetWithin(tied, 0n), tied.bindingMask);
  assert.equal(await worker.bindingSetWithin(tied, 49_999n), AXIS_MASK_EPI | AXIS_MASK_VITAL);
  assert.equal(
    await worker.bindingSetWithin(tied, 50_000n),
    AXIS_MASK_EPI | AXIS_MASK_VITAL | AXIS_MASK_GOV,
  );

  const allTied = await worker.diagnose([
    { sEpi: 300_000n, sVital: 300_000n, sGov: 300_000n, thetaBasin: 500_000n, absorbed: 0, reserve: 10 },
  ]);
  assert.equal(allTied.bindingMask, AXIS_MASK_EPI | AXIS_MASK_VITAL | AXIS_MASK_GOV);

  const delayedAbs = await worker.diagnose([
    { sEpi: 400_000n, sVital: 200_000n, sGov: 450_000n, thetaBasin: 500_000n, absorbed: 0, reserve: 20 },
    { sEpi: 400_000n, sVital: -1n, sGov: 450_000n, thetaBasin: 500_000n, absorbed: 1, reserve: 0 },
  ]);
  assert.equal(delayedAbs.bindingAxis, 1);
  assert.equal(delayedAbs.bindingMask, AXIS_MASK_EPI);
  assert.equal(await worker.bindingSetWithin(delayedAbs, 50_000n), AXIS_MASK_EPI | AXIS_MASK_GOV);
  assert.equal(await worker.bindingSetWithin(delayedAbs, MAX_ABS), AXIS_MASK_EPI | AXIS_MASK_GOV);

  const step0Abs = await worker.diagnose([
    { sEpi: 400_000n, sVital: -1n, sGov: 600_000n, thetaBasin: -1n, absorbed: 1, reserve: 0 },
  ]);
  assert.equal(step0Abs.ruinStep, 0n);
  assert.equal(step0Abs.bindingAxis, 0);
  assert.equal(step0Abs.bindingMask, 0);
  assert.equal(await worker.bindingSetWithin(step0Abs, 100_000n), 0);

  const empty = await worker.diagnose([]);
  assert.equal(empty.bindingAxis, 0);
  assert.equal(empty.bindingMask, 0);
  assert.equal(await worker.bindingSetWithin(empty, 0n), 0);

  const vitalBound = await worker.diagnose([
    { sEpi: 700_000n, sVital: 300_000n, sGov: 600_000n, thetaBasin: 500_000n, absorbed: 0, reserve: 10 },
  ]);
  assert.equal(vitalBound.bindingAxis, 2);
  assert.equal(vitalBound.bindingMask, AXIS_MASK_VITAL);

  const govBound = await worker.diagnose([
    { sEpi: 700_000n, sVital: 600_000n, sGov: 300_000n, thetaBasin: 500_000n, absorbed: 0, reserve: 10 },
  ]);
  assert.equal(govBound.bindingAxis, 3);
  assert.equal(govBound.bindingMask, AXIS_MASK_GOV);

  await assertAbiErrorAsync(() => worker.bindingSetWithin(tied, 0), "E_BIGINT_REQUIRED");
  await assertAbiErrorAsync(() => worker.bindingSetWithin(tied, -1n), "E_CORE", -5);
  await assertAbiErrorAsync(() => worker.bindingSetWithin(tied, MAX_ABS + 1n), "E_CORE", -5);
  await assertAbiErrorAsync(
    () => worker.bindingSetWithin({ ...tied, bindingAxis: 4 }, 0n),
    "E_UNKNOWN_TAG",
  );
  assert.equal(await worker.bindingSetWithin({ ...tied, sEpi: -1n }, 0n), 0);
}

async function verifyExPostIsolation(worker) {
  const diag = await worker.diagnose([
    { sEpi: 450_000n, sVital: 350_000n, sGov: 600_000n, thetaBasin: 250_000n, absorbed: 0, reserve: 12 },
  ]);
  assert.equal(Object.isFrozen(diag), true);
  assert.equal(isFrozenDiagnosis(diag), true);
  assert.throws(() => {
    diag.sVital = 0n;
  }, TypeError);

  await assertAbiErrorAsync(() => worker.step(diag), "E_EX_POST_CONTROL");
  await assertAbiErrorAsync(() => worker.accept(diag), "E_EX_POST_CONTROL");
  await assertAbiErrorAsync(() => worker.step(structuredClone(diag)), "E_EX_POST_CONTROL");
  await assertAbiErrorAsync(() => worker.accept(structuredClone(diag)), "E_EX_POST_CONTROL");
  await assertAbiErrorAsync(
    () => worker.step({ ...BASE, ...diag }),
    "E_EX_POST_CONTROL",
  );
  await assertAbiErrorAsync(
    () => worker.accept({ ...BASE, ...diag }),
    "E_EX_POST_CONTROL",
  );
  const coupling = {
    tauLoopA: 10n,
    tauLoopB: 20n,
    tauDwellA: 5n,
    basinTolB: 100n,
    basinLoadB: 0n,
    spilloverAToB: 0n,
  };
  await assertAbiErrorAsync(() => worker.stepBilateral(diag, BASE, coupling), "E_EX_POST_CONTROL");
  await assertAbiErrorAsync(() => worker.stepBilateral(BASE, diag, coupling), "E_EX_POST_CONTROL");
  await assertAbiErrorAsync(
    () => worker.stepBilateral(structuredClone(diag), BASE, coupling),
    "E_EX_POST_CONTROL",
  );
  await assertAbiErrorAsync(
    () => worker.stepBilateral(BASE, { ...BASE, ...diag }, coupling),
    "E_EX_POST_CONTROL",
  );
  await assertAbiErrorAsync(() => worker.stepBilateral(BASE, BASE, diag), "E_EX_POST_CONTROL");
  await assertAbiErrorAsync(
    () => worker.stepBilateral(BASE, BASE, { ...coupling, ...diag }),
    "E_EX_POST_CONTROL",
  );
}

async function verifyInitiativeAndBilateral(worker) {
  const cleanBuf = {
    ...BASE,
    l: 400n,
    u: 800n,
    c: 200n,
    tts: 11n,
    ttrEff: 10n,
    guard: [500_000n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n],
  };
  const probeA = { ...cleanBuf, l: 0n, u: 1400n, c: 400n };
  const haltB = { ...cleanBuf, tts: 5n };

  const okMetis = await worker.step({ ...cleanBuf, initiative: 3, metisFirewallBreached: 0, commitmentUnbonded: 0 });
  assert.equal(okMetis.tag, 0);
  const quarT3 = await worker.step({ ...cleanBuf, initiative: 0, metisFirewallBreached: 1 });
  assert.equal(quarT3.tag, 3);
  assert.equal(quarT3.missing, 3);
  const quarT3Posture = await worker.step({ ...cleanBuf, initiative: 3, metisFirewallBreached: 1 });
  assert.equal(quarT3Posture.tag, 3);
  assert.equal(quarT3Posture.missing, 3);
  const quarT7 = await worker.step({ ...cleanBuf, initiative: 0, commitmentUnbonded: 1 });
  assert.equal(quarT7.tag, 3);
  assert.equal(quarT7.missing, 7);
  const quarT7Posture = await worker.step({ ...cleanBuf, initiative: 4, commitmentUnbonded: 1 });
  assert.equal(quarT7Posture.tag, 3);
  assert.equal(quarT7Posture.missing, 7);
  await assertAbiErrorAsync(() => worker.step({ ...cleanBuf, initiative: 5 }), "E_CORE", -14);

  const adv = await worker.stepBilateral(probeA, haltB, {
    tauLoopA: 9n, tauLoopB: 10n, tauDwellA: 5n,
    basinTolB: 100n, basinLoadB: 10n, spilloverAToB: 10n,
  });
  assert.equal(adv.regimeA.tag, 1);
  assert.equal(adv.regimeA.fraction, 714_285n);
  assert.equal(adv.regimeB.tag, 4);
  assert.equal(adv.regimeB.cause, 0);
  assert.equal(adv.basinBMargin, 800_000n);
  assert.equal(adv.tempoAdvantageA, true);
  assert.equal(adv.basinBBreached, false);
  assert.equal(adv.chatteringA, false);

  const chat = await worker.stepBilateral(cleanBuf, haltB, {
    tauLoopA: 10n, tauLoopB: 20n, tauDwellA: 10n,
    basinTolB: 100n, basinLoadB: 10n, spilloverAToB: 10n,
  });
  assert.equal(chat.regimeA.tag, 2);
  assert.equal(chat.regimeA.constraint, 0);
  assert.equal(chat.chatteringA, true);
  assert.equal(chat.tempoAdvantageA, false);

  // Clean basin breach (non-chattering, tauLoopA <= ttrEff) -> Quarantine(T7).
  const breach = await worker.stepBilateral(cleanBuf, haltB, {
    tauLoopA: 10n, tauLoopB: 20n, tauDwellA: 5n,
    basinTolB: 100n, basinLoadB: 40n, spilloverAToB: 60n,
  });
  assert.equal(breach.regimeA.tag, 3);
  assert.equal(breach.regimeA.missing, 7);
  assert.equal(breach.basinBMargin, 0n);
  assert.equal(breach.basinBBreached, true);
  assert.equal(breach.chatteringA, false);
  assert.equal(breach.tempoAdvantageA, false);

  // Tightened precedence: VitalFloor (chattering) preempts T7 (basin breach).
  const chatOverBreach = await worker.stepBilateral(cleanBuf, haltB, {
    tauLoopA: 10n, tauLoopB: 20n, tauDwellA: 10n,
    basinTolB: 100n, basinLoadB: 40n, spilloverAToB: 60n,
  });
  assert.equal(chatOverBreach.regimeA.tag, 2);
  assert.equal(chatOverBreach.regimeA.constraint, 0);
  assert.equal(chatOverBreach.basinBBreached, true);
  assert.equal(chatOverBreach.chatteringA, true);
  assert.equal(chatOverBreach.tempoAdvantageA, false);

  // Tightened precedence: T5 (ttrEff < tauLoopA < tts) preempts VitalFloor and T7.
  const t5OverAll = await worker.stepBilateral({ ...cleanBuf, tts: 15n }, haltB, {
    tauLoopA: 11n, tauLoopB: 20n, tauDwellA: 11n,
    basinTolB: 100n, basinLoadB: 40n, spilloverAToB: 60n,
  });
  assert.equal(t5OverAll.regimeA.tag, 3);
  assert.equal(t5OverAll.regimeA.missing, 5);
  assert.equal(t5OverAll.basinBBreached, true);
  assert.equal(t5OverAll.chatteringA, true);
  assert.equal(t5OverAll.tempoAdvantageA, false);

  // Tightened precedence: SurvivalLatency (tts <= tauLoopA) preempts T5, VitalFloor, and T7.
  const survOverAll = await worker.stepBilateral(cleanBuf, haltB, {
    tauLoopA: 11n, tauLoopB: 20n, tauDwellA: 11n,
    basinTolB: 100n, basinLoadB: 40n, spilloverAToB: 60n,
  });
  assert.equal(survOverAll.regimeA.tag, 4);
  assert.equal(survOverAll.regimeA.cause, 0);
  assert.equal(survOverAll.basinBBreached, true);
  assert.equal(survOverAll.chatteringA, true);
  assert.equal(survOverAll.tempoAdvantageA, false);

  const subQ = await worker.stepBilateral(cleanBuf, haltB, {
    tauLoopA: 10n, tauLoopB: 20n, tauDwellA: 5n,
    basinTolB: MAX_ABS, basinLoadB: MAX_ABS - 1n, spilloverAToB: 0n,
  });
  assert.equal(subQ.basinBMargin, 0n);
  assert.equal(subQ.basinBBreached, false);
  assert.equal(subQ.tempoAdvantageA, true);

  await assertAbiErrorAsync(
    () => worker.stepBilateral(cleanBuf, cleanBuf, {
      tauLoopA: 0n, tauLoopB: 20n, tauDwellA: 5n,
      basinTolB: 100n, basinLoadB: 0n, spilloverAToB: 0n,
    }),
    "E_CORE",
    -3,
  );
  await assertAbiErrorAsync(
    () => worker.stepBilateral(cleanBuf, cleanBuf, {
      tauLoopA: 10n, tauLoopB: 20n, tauDwellA: 5n,
      basinTolB: 100n, basinLoadB: -1n, spilloverAToB: 0n,
    }),
    "E_CORE",
    -5,
  );
}

// ---- the run -------------------------------------------------------------

const bytes = loadWasm();
const vectorsRaw = readFileSync(vectorsPath);
const digest = createHash("sha256").update(vectorsRaw).digest("hex");

// Verify wrong ABI version and digest mismatch are refused across the worker handshake.
await assertAbiErrorAsync(() => openWorker(bytes, { expectedVersion: ABI_VERSION + 1n }), "E_ABI_VERSION");
await assertAbiErrorAsync(
  () => openWorker(bytes, { expectedDigest: "0".repeat(64) }),
  "E_DIGEST_MISMATCH",
);

const worker = await openWorker(bytes, {
  expectedVersion: ABI_VERSION,
  expectedDigest: digest,
});

try {
  await verifyWorkerIsolation(worker, digest);

  const rows = parse(vectorsRaw.toString("utf8"));
  const skipped = [];
  const diverged = [];
  let compared = 0;

  console.log(
    `— consumer webworker: ${rows.length} rows over worker_threads, digest ${digest.slice(0, 12)}… —`,
  );
  for (const row of rows) {
    const reason = inexpressible(row);
    if (reason !== null) {
      skipped.push({ id: row.id, reason });
      console.log(`${row.id} SKIP ${reason}`);
      continue;
    }
    const expected = expectedLine(row);
    const actual = await observedLine(worker, row);
    compared += 1;
    const head =
      actual.match(/\b(err=-?\d+|regime=\d+|verdict=\d+)/)?.[1] ??
      (at(row, C.fn) === FN.diagnose ? "fold" : "seal");
    console.log(`${row.id} ${head}`);
    if (expected !== actual) {
      diverged.push({ id: row.id, expected, actual });
      console.error(`MISMATCH ${row.id}\n  declared: ${expected}\n  returned: ${actual}`);
    }
  }

  const DECLARED_SKIPS = new Set(["a10", "a11"]);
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

  await verifyAxisMaskParity(worker);
  await verifyExPostIsolation(worker);
  await verifyInitiativeAndBilateral(worker);
  const emptySentence = await worker.acceptSentence([]);
  assert.equal(emptySentence.tag, 3);
  assert.equal(emptySentence.reason, 1);
  const stepBoundary = {
    ...BASE,
    l: 200n,
    u: 400n,
    c: 120n,
    tts: 20n,
    ttrEff: 10n,
    site: 1,
    stepIndex: 0,
    guard: [149_999n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n, 500_000n],
  };
  const stepMissing = {
    ...stepBoundary,
    stepIndex: 1,
    guard: [-1n, -1n, -1n, 500_000n, 500_000n, 500_000n, 500_000n],
  };
  const preemptedSentence = await worker.acceptSentence([stepBoundary, stepMissing]);
  assert.equal(preemptedSentence.tag, 3);
  assert.equal(preemptedSentence.reason, 2);
  console.log("AxisMask/bindingSetWithin parity, acceptSentence, stepBilateral, and ex-post isolation verified across worker boundary");
} finally {
  await worker.close();
}

await assertAbiErrorAsync(() => worker.step(BASE), "E_CLOSED");
console.log("consumer webworker agrees with the normative vectors");
