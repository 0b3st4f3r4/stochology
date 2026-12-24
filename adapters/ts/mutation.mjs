// The mutation study behind the 24 divergence points.
//
// `02-arquitetura.md` §8.2 does not ask for a test *named* after each point; it asks for
// a test that FAILS when the point is violated. This script is the proof: for every row
// it applies one targeted mutation to a copy of the adapter core inside `os.tmpdir()`,
// runs that row's test with `--test-reporter=tap`, and requires `fail >= 1` — after
// verifying the unmutated control passes first.
//
// Run: node adapters/ts/mutation.mjs

import { mkdirSync, rmSync } from "node:fs";
import { mkdtemp, readFile, writeFile } from "node:fs/promises";
import { spawnSync } from "node:child_process";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..", "..");
const adapterPath = join(here, "adapter.ts");
const testsPath = join(here, "adapter.test.ts");
const supportPath = join(here, "test_support.ts");
const abiTomlPath = process.env.STOCH_ABI_PATH || join(root, "crates/stoch-abi/abi.toml");
const wasmPath =
  process.env.STOCH_WASM_PATH ||
  join(root, "target/wasm32-unknown-unknown/release/stoch_abi.wasm");
const fixturePath =
  process.env.STOCH_FIXTURE_PATH || join(root, "crates/stoch-core/vectors.kv");

/** point, the test pattern that must catch it, and the one-line violation to inject. */
const MUTATIONS = [
  {
    point: "D1",
    pattern: "D1 ",
    why: "the safe-integer limit moves past 2^53, so a lost bit is accepted",
    from: "const limit = 9007199254740991n;",
    to: "const limit = 9007199254740994n;",
  },
  {
    point: "D2",
    pattern: "D2 ",
    why: "the probe fraction is adjusted on this side instead of crossing as the module decided it",
    from: "      fraction: payload0,",
    to: "      fraction: payload0 + 1n,",
  },
  {
    point: "D3",
    pattern: "D3 ",
    why: "the low word is written big-endian",
    from: "      if (is64) view.setBigInt64(offset + at, i64(val, wire), true);",
    to: '      if (is64) view.setBigInt64(offset + at, i64(val, wire), key !== "l");',
  },
  {
    point: "D4",
    pattern: "D4 ",
    why: "the Missing sentinel is coerced to a present zero",
    from: "        sVital: view.getBigInt64(out + 16, true),",
    to: "        sVital: view.getBigInt64(out + 16, true) < 0n ? 0n : view.getBigInt64(out + 16, true),",
  },
  {
    point: "D5",
    pattern: "D5 ",
    why: "the tag range widens to 0..=6, so an unknown tag decodes as a regime",
    from: `  if (!Number.isInteger(tag) || tag < 0 || tag > 5) {
    throw new AbiError("E_UNKNOWN_TAG", \`regime tag \${tag} is outside 0..=5\`);
  }
  const name = REGIME_NAMES[tag];`,
    to: `  if (!Number.isInteger(tag) || tag < 0 || tag > 6) {
    throw new AbiError("E_UNKNOWN_TAG", \`regime tag \${tag} is outside 0..=5\`);
  }
  const name = REGIME_NAMES[tag];`,
  },
  {
    point: "D6",
    pattern: "D6 ",
    why: "the view is not rebuilt after a grow, so the second call reads a detached buffer",
    from: "    if (live.memory.buffer !== view.buffer) {",
    to: "    if (false) {",
  },
  {
    point: "D7",
    pattern: "D7 ",
    why: "a base below the floor is accepted, so the arena can land inside the module's store",
    from: "  if (base < floor) {",
    to: "  if (false) {",
  },
  {
    point: "D8",
    pattern: "D8 ",
    why: "a negative return is not treated as a refusal, so a code reads as a tag",
    from: '      if (tag < 0) core(tag, "step");',
    to: '      if (tag < -100) core(tag, "step");',
  },
  {
    point: "D9",
    pattern: "D9 ",
    why: "the instrument field is dropped, so a quarantined row reaches the channel check",
    from: '[0, 0, "instrument", "instrument"],',
    to: '[0, 0, "govFloor", "instrument"],',
  },
  {
    point: "D10",
    pattern: "D10 ",
    why: "the acceptance threshold moves by one, so the band edge lands on the wrong side",
    from: "      const val = state[key] ?? 0;",
    to: '      const val = key === "acceptThreshold" ? (state[key] as bigint) + 1n : (state[key] ?? 0);',
  },
  {
    point: "D11",
    pattern: "D11 ",
    why: "the adapter demands an export the module does not declare",
    from: '  "diagnose",\n] as const;',
    to: '  "diagnose",\n  "diagnose_v2",\n] as const;',
  },
  {
    point: "D12",
    pattern: "D12 ",
    why: "the digest is read one byte off, so it no longer matches the fixture",
    from: "      const status = live.vectors_hash(at);",
    to: "      const status = live.vectors_hash(at + 1);",
  },
  {
    point: "D13",
    pattern: "D13 ",
    why: "NoAction is reported as an inward action, so the derived table is wrong",
    from: "  if (tag === 5) return 2; // ActionSet::None",
    to: "  if (tag === 5) return 1; // ActionSet::None",
  },
  {
    point: "D14",
    pattern: "D14 ",
    why: "an unknown constraint payload is defaulted instead of refused",
    from: "    if (payload1 < 0 || payload1 > 1) {",
    to: "    if (false) {",
  },
  {
    point: "D15",
    pattern: "D15 ",
    why: "acceptSentence writes every step at stride+0, allowing later valid steps to overwrite earlier Unparsable steps",
    from: "        writeStateAt(stride + i * STATE_REC_BYTES, safeStates[i]);",
    to: "        writeStateAt(stride, safeStates[i]);",
  },
  {
    point: "D16",
    pattern: "D16 ",
    why: "acceptSentence drops negative return codes instead of throwing E_CORE",
    from: '      if (tag < 0) core(tag, "accept_sentence");',
    to: '      if (tag < -100) core(tag, "accept_sentence");',
  },
  {
    point: "D17",
    pattern: "D17 ",
    why: "initiative field is dropped from STATE_FIELDS, breaking ABI v3 posture gating",
    from: '  [216, 0, "initiative", "initiative"],',
    to: '  [216, 0, "lethalOmission", "initiative"],',
  },
  {
    point: "D18",
    pattern: "D18 ",
    why: "stepBilateral drops negative return codes instead of throwing E_CORE",
    from: '      if (tag < 0) core(tag, "step_bilateral");',
    to: '      if (tag < -100) core(tag, "step_bilateral");',
  },
  {
    point: "D19",
    pattern: "D19 ",
    why: "stepBilateral aliases recBAt onto recAAt instead of keeping both records disjoint",
    from: "      const recBAt = recAAt + STATE_REC_BYTES;",
    to: "      const recBAt = recAAt;",
  },
  {
    point: "D20",
    pattern: "D20 ",
    why: "assertControlInput skips diagnostic-only key checks, allowing cloned/spread DiagnosisOut into control",
    from: "        if (DIAGNOSTIC_KEYS.has(norm)) {",
    to: "        if (false) {",
  },
  {
    point: "D21",
    pattern: "D21 ",
    why: "decodeBoolFlag coerces non-0/1 integers to true instead of refusing E_UNKNOWN_PAYLOAD",
    from: "  if (raw === 1) return true;",
    to: "  if (raw !== 0) return true;",
  },
  {
    point: "D22",
    pattern: "D22 ",
    why: "stepBilateral skips ex-post control separation check on stateB",
    from: '      const safeB = assertControlInput(stateB, "stepBilateral");',
    to: "      const safeB = stateB;",
  },
  {
    point: "D23",
    pattern: "D23 ",
    why: "stepBilateral skips ex-post control separation check on coupling",
    from: '      const safeC = assertControlInput(coupling, "coupling");',
    to: "      const safeC = coupling;",
  },
  {
    point: "D24",
    pattern: "D24 ",
    why: "decodeBilateralOut widens basin_b_margin upper bound past 1_000_000n",
    from: "  if (wire.basinBMargin < 0n || wire.basinBMargin > 1_000_000n) {",
    to: "  if (wire.basinBMargin < 0n || wire.basinBMargin > 2_000_000n) {",
  },
];

function run(pattern, file) {
  const result = spawnSync(
    process.execPath,
    ["--test", "--test-reporter=tap", "--test-name-pattern", pattern, file],
    {
      encoding: "utf8",
      env: {
        ...process.env,
        STOCH_ABI_PATH: abiTomlPath,
        STOCH_WASM_PATH: wasmPath,
        STOCH_FIXTURE_PATH: fixturePath,
      },
    },
  );
  const output = `${result.stdout ?? ""}${result.stderr ?? ""}`;
  const pass = Number(output.match(/^# pass (\d+)/m)?.[1] ?? "-1");
  const fail = Number(output.match(/^# fail (\d+)/m)?.[1] ?? "-1");
  return { status: result.status, pass, fail, output };
}

const adapterSource = await readFile(adapterPath, "utf8");
const testSource = await readFile(testsPath, "utf8");
const tmpBase =
  (process.env.TMPDIR && process.env.TMPDIR.trim()) ||
  join(process.env.XDG_CACHE_HOME || join(homedir(), ".cache"), "stoch-tmp");
mkdirSync(tmpBase, { recursive: true });
const workDir = await mkdtemp(join(tmpBase, "stoch-mutation-"));
const tmpAdapter = join(workDir, "adapter.ts");
const tmpTests = join(workDir, "adapter.test.ts");
const tmpSupport = join(workDir, "test_support.ts");

let cleaned = false;
function cleanupSync() {
  if (cleaned) return;
  cleaned = true;
  rmSync(workDir, { recursive: true, force: true });
}

process.on("SIGINT", () => {
  cleanupSync();
  process.exit(130);
});
process.on("SIGTERM", () => {
  cleanupSync();
  process.exit(143);
});

const rows = [];
let clean = true;

try {
  await writeFile(tmpTests, testSource);
  await writeFile(tmpSupport, await readFile(supportPath, "utf8"));

  for (const mutation of MUTATIONS) {
    const totalHits = adapterSource.split(mutation.from).length - 1;
    if (totalHits !== 1) {
      rows.push({ ...mutation, verdict: `the mutation point occurs ${totalHits} times` });
      clean = false;
      continue;
    }

    await writeFile(tmpAdapter, adapterSource.replace(mutation.from, mutation.to));

    const control = run(mutation.pattern, testsPath);
    const mutated = run(mutation.pattern, tmpTests);
    const caught =
      control.status === 0 &&
      control.fail === 0 &&
      control.pass >= 1 &&
      mutated.status !== 0 &&
      mutated.fail >= 1;
    if (!caught) clean = false;
    rows.push({
      ...mutation,
      verdict: caught
        ? `caught (control ${control.pass} pass, mutant ${mutated.fail} fail)`
        : `NOT CAUGHT (control ${control.status}/${control.pass} pass/${control.fail} fail, mutant ${mutated.status}/${mutated.fail} fail)`,
    });
  }
} finally {
  cleanupSync();
}

for (const row of rows) {
  console.log(`${row.point}  ${row.verdict}`);
  console.log(`     violation: ${row.why}`);
}
console.log(
  `\n${rows.filter((row) => row.verdict.startsWith("caught")).length} of ${MUTATIONS.length} points are caught by their own test`,
);
process.exit(clean ? 0 : 1);
