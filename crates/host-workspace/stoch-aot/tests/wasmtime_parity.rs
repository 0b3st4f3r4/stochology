//! Independent Wasmtime runtime parity witness over `stoch_abi.wasm`.
//!
//! Exercises the compiled WebAssembly module through Wasmtime's linear memory
//! and typed exports without sharing code with the TypeScript adapter, verifying
//! module shape, store overlap refusal, `vectors_hash`, boundary codes/tags,
//! `ESC-02`/`ESC-03` wire semantics, and the diagnostic fold invariants.

#![deny(unsafe_code)]
#![deny(clippy::float_arithmetic)]
#![forbid(clippy::cast_possible_truncation)]

use std::collections::BTreeSet;
use std::env;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;

use wasmtime::{Engine, Instance, Memory, Module, Store};

const ABI_TOML: &str = include_str!("../../../stoch-abi/abi.toml");

const fn trim_ascii(mut s: &[u8]) -> &[u8] {
    while let Some((&first, rest)) = s.split_first() {
        if first == b' ' || first == b'\t' || first == b'\r' {
            s = rest;
        } else {
            break;
        }
    }
    while let Some((&last, rest)) = s.split_last() {
        if last == b' ' || last == b'\t' || last == b'\r' {
            s = rest;
        } else {
            break;
        }
    }
    s
}

const fn strip_comment(s: &[u8]) -> &[u8] {
    let mut i = 0;
    while i < s.len() {
        if s[i] == b'#' {
            let (head, _) = s.split_at(i);
            return head;
        }
        i += 1;
    }
    s
}

const fn bytes_eq(a: &[u8], b: &[u8]) -> bool {
    if a.len() != b.len() {
        return false;
    }
    let mut i = 0;
    while i < a.len() {
        if a[i] != b[i] {
            return false;
        }
        i += 1;
    }
    true
}

const fn find_byte(s: &[u8], needle: u8) -> Option<usize> {
    let mut i = 0;
    while i < s.len() {
        if s[i] == needle {
            return Some(i);
        }
        i += 1;
    }
    None
}

const fn parse_toml_i64(bytes: &[u8]) -> i64 {
    let s = trim_ascii(bytes);
    let (neg, digits) = if let Some((&first, rest)) = s.split_first() {
        if first == b'-' {
            (true, rest)
        } else {
            (false, s)
        }
    } else {
        panic!("empty integer in abi.toml")
    };
    let mut acc: i64 = 0;
    let mut i = 0;
    while i < digits.len() {
        let b = digits[i];
        if b == b'_' {
            i += 1;
            continue;
        }
        let d = match b {
            b'0' => 0,
            b'1' => 1,
            b'2' => 2,
            b'3' => 3,
            b'4' => 4,
            b'5' => 5,
            b'6' => 6,
            b'7' => 7,
            b'8' => 8,
            b'9' => 9,
            _ => panic!("invalid digit in abi.toml"),
        };
        acc = acc * 10 + d;
        i += 1;
    }
    if neg { -acc } else { acc }
}

const fn abi_raw(key: &str) -> &[u8] {
    let bytes = ABI_TOML.as_bytes();
    let key_bytes = key.as_bytes();
    let mut in_abi = false;
    let mut start = 0;
    while start <= bytes.len() {
        let mut end = start;
        while end < bytes.len() && bytes[end] != b'\n' {
            end += 1;
        }
        let (_, tail) = bytes.split_at(start);
        let (raw_line, _) = tail.split_at(end - start);
        let line = trim_ascii(strip_comment(raw_line));
        if !line.is_empty() {
            if let Some((&b'[', rest)) = line.split_first() {
                if let Some((&b']', sec)) = rest.split_last() {
                    in_abi = bytes_eq(trim_ascii(sec), b"abi");
                }
            } else if in_abi {
                if let Some(eq_idx) = find_byte(line, b'=') {
                    let (raw_k, raw_v_eq) = line.split_at(eq_idx);
                    let (_, raw_v) = raw_v_eq.split_at(1);
                    if bytes_eq(trim_ascii(raw_k), key_bytes) {
                        return trim_ascii(raw_v);
                    }
                }
            }
        }
        if end == bytes.len() {
            break;
        }
        start = end + 1;
    }
    panic!("missing [abi] key in abi.toml")
}

const fn abi_i64(key: &str) -> i64 {
    parse_toml_i64(abi_raw(key))
}

const fn abi_i32(key: &str) -> i32 {
    let v = abi_i64(key);
    assert!(v >= i32::MIN as i64 && v <= i32::MAX as i64, "i32 overflow in abi.toml");
    let b = v.to_le_bytes();
    i32::from_le_bytes([b[0], b[1], b[2], b[3]])
}

const fn abi_usize(key: &str) -> usize {
    let v = abi_i64(key);
    assert!(v >= 0, "negative usize in abi.toml");
    let u = v.unsigned_abs();
    assert!(u <= usize::MAX as u64, "usize overflow in abi.toml");
    let b = u.to_le_bytes();
    #[cfg(target_pointer_width = "64")]
    {
        usize::from_le_bytes(b)
    }
    #[cfg(target_pointer_width = "32")]
    {
        usize::from_le_bytes([b[0], b[1], b[2], b[3]])
    }
}

const ABI_VERSION: i64 = abi_i64("abi_version");
const STATE_REC_BYTES: usize = abi_usize("state_rec_bytes");
const REGIME_OUT_BYTES: usize = abi_usize("regime_out_bytes");
const VERDICT_OUT_BYTES: usize = abi_usize("verdict_out_bytes");
const STEP_TRIPLE_BYTES: usize = abi_usize("step_triple_bytes");
const DIAGNOSIS_OUT_BYTES: usize = abi_usize("diagnosis_out_bytes");
const BILATERAL_COUPLING_BYTES: usize = abi_usize("bilateral_coupling_bytes");
const BILATERAL_OUT_BYTES: usize = abi_usize("bilateral_out_bytes");
const ARENA_STEP_BYTES: usize = abi_usize("arena_step_bytes");
const MAX_STEPS: usize = abi_usize("max_steps");
const DIGEST_BYTES: usize = abi_usize("digest_bytes");
const E_CALLER_CONTRACT: i32 = abi_i32("e_caller_contract");
const LAYOUT_BYTES: usize = ARENA_STEP_BYTES + 3 * 4096;

fn repo_root() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("..")
        .join("..")
        .canonicalize()
        .expect("stoch-aot lives at crates/host-workspace/stoch-aot")
}

fn load_wasm_bytes() -> Vec<u8> {
    let root = repo_root();
    let wasm_path = env::var_os("STOCH_WASM_PATH")
        .map(PathBuf::from)
        .unwrap_or_else(|| root.join("target/wasm32-unknown-unknown/release/stoch_abi.wasm"));
    if !wasm_path.is_file() {
        let mut cmd = Command::new("cargo");
        cmd.args([
            "build",
            "--release",
            "--offline",
            "--locked",
            "-p",
            "stoch-abi",
            "--target",
            "wasm32-unknown-unknown",
        ])
        .current_dir(&root);
        let status = cmd.status().expect("run cargo build for stoch-abi");
        assert!(status.success(), "building stoch-abi wasm failed");
    }
    fs::read(&wasm_path).unwrap_or_else(|e| panic!("reading {}: {e}", wasm_path.display()))
}

const fn align8(value: usize) -> usize {
    (value + 7) & !7
}

fn uleb(blob: &[u8], cursor: &mut usize) -> usize {
    let mut result = 0usize;
    let mut shift = 0u32;
    loop {
        let byte = blob[*cursor];
        *cursor += 1;
        result |= usize::from(byte & 0x7F) << shift;
        if (byte & 0x80) == 0 {
            return result;
        }
        shift += 7;
    }
}

fn sleb(blob: &[u8], cursor: &mut usize) -> isize {
    let mut result = 0isize;
    let mut shift = 0u32;
    loop {
        let byte = blob[*cursor];
        *cursor += 1;
        result |= isize::from(byte & 0x7F) << shift;
        shift += 7;
        if (byte & 0x80) == 0 {
            if (byte & 0x40) != 0 && shift < usize::BITS {
                result |= -(1isize << shift);
            }
            return result;
        }
    }
}

fn data_end(blob: &[u8]) -> usize {
    assert_eq!(&blob[0..4], b"\0asm");
    assert_eq!(&blob[4..8], &[1, 0, 0, 0]);
    let mut offset = 8usize;
    let mut end = 0usize;
    while offset < blob.len() {
        let section_id = blob[offset];
        offset += 1;
        let size = uleb(blob, &mut offset);
        let body = offset;
        if section_id == 11 {
            let mut cursor = body;
            let count = uleb(blob, &mut cursor);
            for _ in 0..count {
                let flags = uleb(blob, &mut cursor);
                assert_eq!(flags, 0, "unexpected passive/memory-indexed data segment");
                assert_eq!(blob[cursor], 0x41, "expected i32.const offset opcode");
                cursor += 1;
                let base = usize::try_from(sleb(blob, &mut cursor)).expect("non-negative data base");
                assert_eq!(blob[cursor], 0x0B, "expected end opcode");
                cursor += 1;
                let length = uleb(blob, &mut cursor);
                end = end.max(base + length);
                cursor += length;
            }
        }
        offset = body + size;
    }
    align8(end)
}

#[derive(Clone, Copy)]
struct StateArgs {
    instrument: i32,
    missing_slot: i32,
    l: i64,
    u: i64,
    c: i64,
    b: i64,
    r: i64,
    tts: i64,
    ttr_eff: i64,
    n_eff: i64,
    defect: i64,
    reversible: i32,
    gov_corrupt: i32,
    vital_floor: i32,
    gov_floor: i32,
    tape: i32,
    site: i32,
    accept_threshold: i64,
    band_width: i64,
    guard: i64,
    budget: i64,
    elapsed: i64,
    proposition: i32,
    step_index: i32,
    lethal_omission: i32,
    reopen_sealed: i32,
    clocks_missing: i32,
    basin_unverified: i32,
    initiative: i32,
    metis_firewall_breached: i32,
    commitment_unbonded: i32,
}

impl Default for StateArgs {
    fn default() -> Self {
        Self {
            instrument: 0,
            missing_slot: 0,
            l: 0,
            u: 0,
            c: 0,
            b: 0,
            r: 0,
            tts: 11,
            ttr_eff: 10,
            n_eff: 1000,
            defect: 0,
            reversible: 1,
            gov_corrupt: 0,
            vital_floor: 0,
            gov_floor: 0,
            tape: 1,
            site: 0,
            accept_threshold: 100_000,
            band_width: 50_000,
            guard: 900_000,
            budget: 1000,
            elapsed: 10,
            proposition: 0,
            step_index: -1,
            lethal_omission: 0,
            reopen_sealed: 0,
            clocks_missing: 0,
            basin_unverified: 0,
            initiative: 0,
            metis_firewall_breached: 0,
            commitment_unbonded: 0,
        }
    }
}

fn encode_state(args: StateArgs) -> [u8; STATE_REC_BYTES] {
    let mut buf = [0u8; STATE_REC_BYTES];
    buf[0..4].copy_from_slice(&args.instrument.to_le_bytes());
    buf[4..8].copy_from_slice(&args.missing_slot.to_le_bytes());
    for (offset, val) in [
        (8, args.l),
        (16, args.u),
        (24, args.c),
        (32, args.b),
        (40, args.r),
        (48, args.tts),
        (56, args.ttr_eff),
        (64, args.n_eff),
        (72, args.defect),
    ] {
        buf[offset..offset + 8].copy_from_slice(&val.to_le_bytes());
    }
    for (offset, val) in [
        (80, args.reversible),
        (84, args.gov_corrupt),
        (88, args.vital_floor),
        (92, args.gov_floor),
        (96, args.tape),
        (100, args.site),
    ] {
        buf[offset..offset + 4].copy_from_slice(&val.to_le_bytes());
    }
    buf[104..112].copy_from_slice(&args.accept_threshold.to_le_bytes());
    buf[112..120].copy_from_slice(&args.band_width.to_le_bytes());
    for index in 0..7 {
        let at = 120 + index * 8;
        buf[at..at + 8].copy_from_slice(&args.guard.to_le_bytes());
    }
    buf[176..184].copy_from_slice(&args.budget.to_le_bytes());
    buf[184..192].copy_from_slice(&args.elapsed.to_le_bytes());
    buf[192..196].copy_from_slice(&args.proposition.to_le_bytes());
    buf[196..200].copy_from_slice(&args.step_index.to_le_bytes());
    buf[200..204].copy_from_slice(&args.lethal_omission.to_le_bytes());
    buf[204..208].copy_from_slice(&args.reopen_sealed.to_le_bytes());
    buf[208..212].copy_from_slice(&args.clocks_missing.to_le_bytes());
    buf[212..216].copy_from_slice(&args.basin_unverified.to_le_bytes());
    buf[216..220].copy_from_slice(&args.initiative.to_le_bytes());
    buf[220..224].copy_from_slice(&args.metis_firewall_breached.to_le_bytes());
    buf[224..228].copy_from_slice(&args.commitment_unbonded.to_le_bytes());
    buf
}

fn encode_coupling(
    tau_loop_a: i64,
    tau_loop_b: i64,
    tau_dwell_a: i64,
    basin_tol_b: i64,
    basin_load_b: i64,
    spillover_a_to_b: i64,
) -> [u8; BILATERAL_COUPLING_BYTES] {
    let mut buf = [0u8; BILATERAL_COUPLING_BYTES];
    for (offset, val) in [
        (0, tau_loop_a),
        (8, tau_loop_b),
        (16, tau_dwell_a),
        (24, basin_tol_b),
        (32, basin_load_b),
        (40, spillover_a_to_b),
    ] {
        buf[offset..offset + 8].copy_from_slice(&val.to_le_bytes());
    }
    buf
}

fn encode_triple(
    s_epi: i64,
    s_vital: i64,
    s_gov: i64,
    absorbed: i32,
    reserve: i32,
    theta_basin: i64,
) -> [u8; STEP_TRIPLE_BYTES] {
    let mut buf = [0u8; STEP_TRIPLE_BYTES];
    buf[0..8].copy_from_slice(&s_epi.to_le_bytes());
    buf[8..16].copy_from_slice(&s_vital.to_le_bytes());
    buf[16..24].copy_from_slice(&s_gov.to_le_bytes());
    buf[24..32].copy_from_slice(&theta_basin.to_le_bytes());
    buf[32..36].copy_from_slice(&absorbed.to_le_bytes());
    buf[36..40].copy_from_slice(&reserve.to_le_bytes());
    buf
}

struct Port {
    store: Store<()>,
    instance: Instance,
    memory: Memory,
}

impl Port {
    fn new(bytes: &[u8]) -> Self {
        let engine = Engine::default();
        let module = Module::new(&engine, bytes).expect("compile wasm module");
        assert_eq!(module.imports().len(), 0, "module must declare zero imports");
        let export_names: BTreeSet<String> = module
            .exports()
            .map(|e| e.name().to_string())
            .collect();
        let expected: BTreeSet<String> = [
            "abi_version",
            "accept",
            "accept_sentence",
            "diagnose",
            "memory",
            "step",
            "step_bilateral",
            "vectors_hash",
        ]
        .into_iter()
        .map(str::to_string)
        .collect();
        assert_eq!(export_names, expected, "unexpected wasm export surface");

        let mut store = Store::new(&engine, ());
        let instance = Instance::new(&mut store, &module, &[]).expect("instantiate module");
        let memory = instance
            .get_memory(&mut store, "memory")
            .expect("memory export");
        Self {
            store,
            instance,
            memory,
        }
    }

    fn abi_version(&mut self) -> i64 {
        let f = self
            .instance
            .get_typed_func::<(), i64>(&mut self.store, "abi_version")
            .expect("abi_version export");
        f.call(&mut self.store, ()).expect("call abi_version")
    }

    fn step(&mut self, rec_ptr: i32, out_ptr: i32) -> i32 {
        let f = self
            .instance
            .get_typed_func::<(i32, i32), i32>(&mut self.store, "step")
            .expect("step export");
        f.call(&mut self.store, (rec_ptr, out_ptr)).expect("call step")
    }

    fn step_bilateral(
        &mut self,
        rec_a_ptr: i32,
        rec_b_ptr: i32,
        coupling_ptr: i32,
        out_ptr: i32,
    ) -> i32 {
        let f = self
            .instance
            .get_typed_func::<(i32, i32, i32, i32), i32>(&mut self.store, "step_bilateral")
            .expect("step_bilateral export");
        f.call(&mut self.store, (rec_a_ptr, rec_b_ptr, coupling_ptr, out_ptr))
            .expect("call step_bilateral")
    }

    fn accept(&mut self, rec_ptr: i32, out_ptr: i32) -> i32 {
        let f = self
            .instance
            .get_typed_func::<(i32, i32), i32>(&mut self.store, "accept")
            .expect("accept export");
        f.call(&mut self.store, (rec_ptr, out_ptr))
            .expect("call accept")
    }

    fn accept_sentence(&mut self, recs_ptr: i32, len: i32, out_ptr: i32) -> i32 {
        let f = self
            .instance
            .get_typed_func::<(i32, i32, i32), i32>(&mut self.store, "accept_sentence")
            .expect("accept_sentence export");
        f.call(&mut self.store, (recs_ptr, len, out_ptr))
            .expect("call accept_sentence")
    }

    fn diagnose(&mut self, triples_ptr: i32, len: i32, out_ptr: i32) -> i32 {
        let f = self
            .instance
            .get_typed_func::<(i32, i32, i32), i32>(&mut self.store, "diagnose")
            .expect("diagnose export");
        f.call(&mut self.store, (triples_ptr, len, out_ptr))
            .expect("call diagnose")
    }

    fn vectors_hash(&mut self, out_ptr: i32) -> i32 {
        let f = self
            .instance
            .get_typed_func::<i32, i32>(&mut self.store, "vectors_hash")
            .expect("vectors_hash export");
        f.call(&mut self.store, out_ptr)
            .expect("call vectors_hash")
    }

    fn write(&mut self, addr: usize, payload: &[u8]) {
        self.memory
            .write(&mut self.store, addr, payload)
            .expect("memory write");
    }

    fn read_bytes(&self, addr: usize, len: usize) -> Vec<u8> {
        let mut buf = vec![0u8; len];
        self.memory
            .read(&self.store, addr, &mut buf)
            .expect("memory read");
        buf
    }

    fn read_i32(&self, addr: usize) -> i32 {
        let bytes = self.read_bytes(addr, 4);
        i32::from_le_bytes(bytes.try_into().expect("4 bytes"))
    }

    fn read_i64(&self, addr: usize) -> i64 {
        let bytes = self.read_bytes(addr, 8);
        i64::from_le_bytes(bytes.try_into().expect("8 bytes"))
    }
}

#[test]
fn wasmtime_parity_matches_core_and_abi_contract() {
    assert_eq!(STATE_REC_BYTES + REGIME_OUT_BYTES, ARENA_STEP_BYTES);
    assert_eq!(VERDICT_OUT_BYTES, 64);
    assert_eq!(DIAGNOSIS_OUT_BYTES, 56);
    assert_eq!(BILATERAL_COUPLING_BYTES, 48);
    assert_eq!(BILATERAL_OUT_BYTES, 160);

    let blob = load_wasm_bytes();
    let declared = data_end(&blob);
    assert!(declared > 0 && declared.is_multiple_of(8));

    let mut port = Port::new(&blob);
    assert_eq!(port.abi_version(), ABI_VERSION);

    let memory_bytes = port.memory.data_size(&port.store);
    let declared_i32 = i32::try_from(declared).expect("declared fits i32");
    let rec_len_i32 = i32::try_from(STATE_REC_BYTES).expect("rec size fits i32");

    // Store overlap at align8(__data_end) must be refused with E_CALLER_CONTRACT.
    port.write(
        declared,
        &encode_state(StateArgs {
            l: 0,
            u: 1400,
            c: 400,
            ..Default::default()
        }),
    );
    assert_eq!(
        port.step(declared_i32, declared_i32 + rec_len_i32),
        E_CALLER_CONTRACT
    );

    // Caller arena sits safely at top of instantiated linear memory.
    let arena = (memory_bytes - LAYOUT_BYTES) & !7;
    assert!(arena > declared);
    assert!(arena + LAYOUT_BYTES <= memory_bytes);

    let rec = arena;
    let answer = arena + STATE_REC_BYTES;
    let rec_b = arena + 512;
    let coupling = arena + 1024;
    let bilateral_out = arena + 1280;
    let triples = arena + 4096;
    let diagnosis = triples + 4096;
    let digest_at = diagnosis + 4096;

    let rec_i32 = i32::try_from(rec).expect("rec fits i32");
    let answer_i32 = i32::try_from(answer).expect("answer fits i32");
    let rec_b_i32 = i32::try_from(rec_b).expect("rec_b fits i32");
    let coupling_i32 = i32::try_from(coupling).expect("coupling fits i32");
    let bilateral_out_i32 = i32::try_from(bilateral_out).expect("bilateral_out fits i32");
    let triples_i32 = i32::try_from(triples).expect("triples fits i32");
    let diagnosis_i32 = i32::try_from(diagnosis).expect("diagnosis fits i32");
    let digest_i32 = i32::try_from(digest_at).expect("digest fits i32");

    // Digest parity against stoch-core::vectors_hash().
    port.write(digest_at, &[0u8; DIGEST_BYTES]);
    assert_eq!(port.vectors_hash(digest_i32), 0);
    let expected_digest = stoch_core::vectors_hash();
    assert_eq!(port.read_bytes(digest_at, DIGEST_BYTES), expected_digest);

    // Pointer, scale, and tag vs error code invariants.
    assert_eq!(port.step(0, answer_i32), E_CALLER_CONTRACT);
    assert_eq!(port.step(rec_i32 + 4, answer_i32), E_CALLER_CONTRACT);

    port.write(rec, &encode_state(StateArgs { l: 1, u: 3, c: 1, ..Default::default() }));
    assert_eq!(port.step(rec_i32, answer_i32), 0);

    port.write(rec, &encode_state(StateArgs { l: 1, u: 3, c: 3, ..Default::default() }));
    assert_eq!(port.step(rec_i32, answer_i32), 5);

    port.write(rec, &encode_state(StateArgs { l: 3, u: 3, c: 3, ..Default::default() }));
    assert_eq!(port.step(rec_i32, answer_i32), 5);

    port.write(
        rec,
        &encode_state(StateArgs {
            l: 0,
            u: 1_000_000_000,
            c: 999_999_999,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), -9);

    port.write(
        rec,
        &encode_state(StateArgs {
            l: 0,
            u: 1_000_000_001,
            c: 1,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), -5);

    port.write(rec, &encode_state(StateArgs { l: -1, u: 3, c: 2, ..Default::default() }));
    assert_eq!(port.step(rec_i32, answer_i32), -6);

    port.write(rec, &encode_state(StateArgs { reversible: 2, ..Default::default() }));
    assert_eq!(port.step(rec_i32, answer_i32), E_CALLER_CONTRACT);

    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 300,
            guard: -1,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), -5);

    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 300,
            instrument: 1,
            missing_slot: 1,
            guard: -1,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), 3);

    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 300,
            instrument: 1,
            missing_slot: 1,
            tts: 5,
            ttr_eff: 10,
            gov_corrupt: 1,
            guard: -1,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), 4);
    assert_eq!(port.read_i32(answer + 8), 3);

    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 300,
            reversible: 0,
            lethal_omission: 1,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), 4);
    assert_eq!(port.read_i32(answer + 8), 4);

    // CD-1 equality halt: tts == ttr_eff halts with SurvivalLatency (cause=0).
    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 120,
            tts: 10,
            ttr_eff: 10,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), 4);
    assert_eq!(port.read_i32(answer + 8), 0);

    // CD-3 / CD-4: basin_unverified quarantines at T7 before lethal_omission and cost test.
    port.write(
        rec,
        &encode_state(StateArgs {
            l: 50,
            u: 100,
            c: 200,
            basin_unverified: 1,
            lethal_omission: 1,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), 3);
    assert_eq!(port.read_i32(answer + 8), 7);

    // CD-4: lethal_omission escalates unconditionally even when U < C.
    port.write(
        rec,
        &encode_state(StateArgs {
            l: 50,
            u: 100,
            c: 200,
            lethal_omission: 1,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), 4);
    assert_eq!(port.read_i32(answer + 8), 4);

    port.write(
        rec,
        &encode_state(StateArgs {
            c: 120,
            r: 1000,
            guard: 500_000,
            reopen_sealed: 1,
            ..Default::default()
        }),
    );
    assert_eq!(port.accept(rec_i32, answer_i32), 3);
    assert_eq!(port.read_i32(answer + 24), 5);

    // Byte-for-byte s02 and a01 checks.
    port.write(rec, &encode_state(StateArgs { l: 200, u: 400, c: 300, ..Default::default() }));
    assert_eq!(port.step(rec_i32, answer_i32), 1);
    assert_eq!(port.read_i64(answer), 500_000);
    assert_eq!(port.read_i32(answer + 12), 0);

    port.write(
        rec,
        &encode_state(StateArgs {
            c: 120,
            r: 1000,
            guard: 500_000,
            ..Default::default()
        }),
    );
    assert_eq!(port.accept(rec_i32, answer_i32), 0);
    assert_eq!(port.read_i32(answer), 0);
    assert_eq!(port.read_i32(answer + 4), 0);

    // Digest survives calls at the top-of-memory arena.
    assert_eq!(port.read_bytes(digest_at, DIGEST_BYTES), expected_digest);

    // Diagnosis fold with absorption + co-diagnostic theta_basin.
    port.write(triples, &encode_triple(900_000, 400_000, 800_000, 0, 950_000, 250_000));
    port.write(
        triples + STEP_TRIPLE_BYTES,
        &encode_triple(700_000, 300_000, 600_000, 0, 900_000, 120_000),
    );
    port.write(
        triples + 2 * STEP_TRIPLE_BYTES,
        &encode_triple(500_000, -1, 400_000, 1, 0, 180_000),
    );
    assert_eq!(port.diagnose(triples_i32, 3, diagnosis_i32), 0);
    assert_eq!(port.read_i32(diagnosis), 3);
    assert_eq!(port.read_i32(diagnosis + 4), 1);
    assert_eq!(port.read_i64(diagnosis + 8), 500_000);
    assert_eq!(port.read_i64(diagnosis + 16), 300_000);
    assert_eq!(port.read_i64(diagnosis + 24), 400_000);
    assert_eq!(port.read_i64(diagnosis + 32), 2);
    assert_eq!(port.read_i64(diagnosis + 40), 0);
    assert_eq!(port.read_i64(diagnosis + 48), 120_000);

    // Negative sentinel-colliding step reserve must be refused.
    port.write(
        triples,
        &encode_triple(500_000, -1, 400_000, 1, -1, 180_000),
    );
    assert_eq!(port.diagnose(triples_i32, 1, diagnosis_i32), E_CALLER_CONTRACT);

    // Two live steps: theta_basin never alters binding_axis.
    port.write(triples, &encode_triple(900_000, 111_000, 800_000, 0, 950_000, 50_000));
    port.write(
        triples + STEP_TRIPLE_BYTES,
        &encode_triple(700_000, 222_000, 600_000, 0, 940_000, 90_000),
    );
    assert_eq!(port.diagnose(triples_i32, 2, diagnosis_i32), 0);
    assert_eq!(port.read_i32(diagnosis), 2);
    assert_eq!(port.read_i64(diagnosis + 48), 50_000);

    // Step-0 absorption omits binding_axis (0) and records ruin_step = 0.
    port.write(triples, &encode_triple(400_000, -1, 600_000, 1, 0, -1));
    assert_eq!(port.diagnose(triples_i32, 1, diagnosis_i32), 0);
    assert_eq!(port.read_i32(diagnosis), 0);
    assert_eq!(port.read_i32(diagnosis + 4), 1);
    assert_eq!(port.read_i64(diagnosis + 32), 0);

    // accept_sentence parity in Wasmtime: empty sentence -> Skeleton (tag=3, reason=1);
    // step-1 reopen_sealed preempts step-0 Collapse (tag=3, reason=5).
    assert_eq!(port.accept_sentence(0, 0, answer_i32), 3);
    assert_eq!(port.read_i32(answer + 24), 1);
    let recs_base = triples;
    let recs_i32 = triples_i32;
    port.write(
        recs_base,
        &encode_state(StateArgs {
            c: 120,
            r: 1000,
            accept_threshold: 500_000,
            guard: 50_000,
            proposition: 3,
            site: 6,
            step_index: 0,
            ..Default::default()
        }),
    );
    port.write(
        recs_base + STATE_REC_BYTES,
        &encode_state(StateArgs {
            c: 120,
            r: 1000,
            reopen_sealed: 1,
            ..Default::default()
        }),
    );
    assert_eq!(port.accept_sentence(recs_i32, 2, answer_i32), 3);
    assert_eq!(port.read_i32(answer + 24), 5);
    assert_eq!(
        port.accept_sentence(recs_i32, 1, recs_i32),
        E_CALLER_CONTRACT
    );

    // Contract refusals on diagnose.
    port.write(triples, &encode_triple(1, 2, 3, 1, 0, -1));
    assert_eq!(port.diagnose(triples_i32, 1, diagnosis_i32), E_CALLER_CONTRACT);
    let too_many = i32::try_from(MAX_STEPS + 1).expect("MAX_STEPS + 1 fits i32");
    assert_eq!(port.diagnose(triples_i32, too_many, diagnosis_i32), E_CALLER_CONTRACT);
    assert_eq!(port.diagnose(triples_i32, 0, 0), E_CALLER_CONTRACT);

    // ABI v3 initiative flag validation and unconditional quarantine semantics.
    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 120,
            metis_firewall_breached: 1,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), 3);
    assert_eq!(port.read_i32(answer + 8), 3);

    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 120,
            commitment_unbonded: 1,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), 3);
    assert_eq!(port.read_i32(answer + 8), 7);

    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 120,
            initiative: 3,
            metis_firewall_breached: 1,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), 3);
    assert_eq!(port.read_i32(answer + 8), 3);

    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 120,
            initiative: 4,
            commitment_unbonded: 1,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), 3);
    assert_eq!(port.read_i32(answer + 8), 7);

    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 120,
            initiative: 5,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), E_CALLER_CONTRACT);

    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 120,
            metis_firewall_breached: 2,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), E_CALLER_CONTRACT);

    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 120,
            commitment_unbonded: 2,
            ..Default::default()
        }),
    );
    assert_eq!(port.step(rec_i32, answer_i32), E_CALLER_CONTRACT);

    // ABI v3 `step_bilateral` parity: tempo advantage, basin breach, chattering, aliasing,
    // and untouched sentinel on refusal.
    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 120,
            ..Default::default()
        }),
    );
    port.write(
        rec_b,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 120,
            tts: 5,
            ttr_eff: 10,
            ..Default::default()
        }),
    );
    port.write(coupling, &encode_coupling(10, 20, 5, 100, 20, 30));
    assert_eq!(
        port.step_bilateral(rec_i32, rec_b_i32, coupling_i32, bilateral_out_i32),
        0
    );
    assert_eq!(port.read_i32(bilateral_out), 0);
    assert_eq!(port.read_i32(bilateral_out + 4), 4);
    assert_eq!(port.read_i32(bilateral_out + 80), 0);
    assert_eq!(port.read_i64(bilateral_out + 136), 500_000);
    assert_eq!(port.read_i32(bilateral_out + 144), 1);
    assert_eq!(port.read_i32(bilateral_out + 148), 0);
    assert_eq!(port.read_i32(bilateral_out + 152), 0);
    assert_eq!(port.read_bytes(bilateral_out + 156, 4), vec![0u8; 4]);

    // Basin breach quarantines actor A at T7.
    port.write(coupling, &encode_coupling(10, 20, 5, 100, 40, 60));
    assert_eq!(
        port.step_bilateral(rec_i32, rec_b_i32, coupling_i32, bilateral_out_i32),
        3
    );
    assert_eq!(port.read_i32(bilateral_out), 3);
    assert_eq!(port.read_i32(bilateral_out + 16), 7);
    assert_eq!(port.read_i64(bilateral_out + 136), 0);
    assert_eq!(port.read_i32(bilateral_out + 144), 0);
    assert_eq!(port.read_i32(bilateral_out + 148), 1);

    // Chattering tightens buffered actor A to VitalFloor inward action (and preempts breach).
    port.write(coupling, &encode_coupling(10, 20, 10, 100, 10, 10));
    assert_eq!(
        port.step_bilateral(rec_i32, rec_i32, coupling_i32, bilateral_out_i32),
        2
    );
    assert_eq!(port.read_i32(bilateral_out), 2);
    assert_eq!(port.read_i32(bilateral_out + 4), 0);
    assert_eq!(port.read_i32(bilateral_out + 16), 0);
    assert_eq!(port.read_i32(bilateral_out + 144), 0);
    assert_eq!(port.read_i32(bilateral_out + 148), 0);
    assert_eq!(port.read_i32(bilateral_out + 152), 1);

    port.write(coupling, &encode_coupling(10, 20, 10, 100, 40, 60));
    assert_eq!(
        port.step_bilateral(rec_i32, rec_i32, coupling_i32, bilateral_out_i32),
        2
    );
    assert_eq!(port.read_i32(bilateral_out), 2);
    assert_eq!(port.read_i32(bilateral_out + 16), 0);
    assert_eq!(port.read_i32(bilateral_out + 144), 0);
    assert_eq!(port.read_i32(bilateral_out + 148), 1);
    assert_eq!(port.read_i32(bilateral_out + 152), 1);

    // Tempo window: tau_loop_a > ttr_eff quarantines at T5; tts <= tau_loop_a halts.
    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 120,
            tts: 15,
            ttr_eff: 10,
            ..Default::default()
        }),
    );
    port.write(coupling, &encode_coupling(12, 20, 5, 100, 10, 10));
    assert_eq!(
        port.step_bilateral(rec_i32, rec_b_i32, coupling_i32, bilateral_out_i32),
        3
    );
    assert_eq!(port.read_i32(bilateral_out), 3);
    assert_eq!(port.read_i32(bilateral_out + 16), 5);
    assert_eq!(port.read_i32(bilateral_out + 144), 0);

    port.write(
        rec,
        &encode_state(StateArgs {
            l: 200,
            u: 400,
            c: 120,
            tts: 11,
            ttr_eff: 10,
            ..Default::default()
        }),
    );
    port.write(coupling, &encode_coupling(11, 20, 5, 100, 10, 10));
    assert_eq!(
        port.step_bilateral(rec_i32, rec_b_i32, coupling_i32, bilateral_out_i32),
        4
    );
    assert_eq!(port.read_i32(bilateral_out), 4);
    assert_eq!(port.read_i32(bilateral_out + 16), 0);
    assert_eq!(port.read_i32(bilateral_out + 144), 0);

    // Refusals (overlap, static guard, invalid coupling) leave sentinel bytes untouched.
    let sentinel = vec![0x5Au8; BILATERAL_OUT_BYTES];
    port.write(bilateral_out, &sentinel);
    port.write(coupling, &encode_coupling(0, 20, 5, 100, 10, 10));
    assert_eq!(
        port.step_bilateral(rec_i32, rec_b_i32, coupling_i32, bilateral_out_i32),
        -3
    );
    assert_eq!(port.read_bytes(bilateral_out, BILATERAL_OUT_BYTES), sentinel);
    assert_eq!(
        port.step_bilateral(rec_i32, rec_b_i32, coupling_i32, rec_i32),
        E_CALLER_CONTRACT
    );
    assert_eq!(
        port.step_bilateral(rec_i32, rec_b_i32, coupling_i32, declared_i32),
        E_CALLER_CONTRACT
    );
}
