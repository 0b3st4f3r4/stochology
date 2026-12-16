//! Binary entrypoint for `stoch-membrane-daemon`.

#![deny(unsafe_code)]
#![deny(missing_docs)]
#![deny(clippy::float_arithmetic)]
#![forbid(clippy::cast_possible_truncation)]

use std::env;
use std::path::PathBuf;
use std::process;

use stoch_custody::CustodyLedger;
use stoch_host::config::OcapPolicyConfig;
use stoch_membrane_daemon::{decode_hex_bytes, serve_uds, MembraneDaemonState};

fn require_path_env(name: &str) -> PathBuf {
    match env::var_os(name) {
        Some(v) if !v.is_empty() => PathBuf::from(v),
        _ => {
            eprintln!("stoch-membrane-daemon fatal: missing required env var {name}");
            process::exit(1);
        }
    }
}

fn require_hex_env(name: &str) -> [u8; 32] {
    let raw = match env::var(name) {
        Ok(v) => v,
        Err(_) => {
            eprintln!("stoch-membrane-daemon fatal: missing required env var {name}");
            process::exit(1);
        }
    };
    match decode_hex_bytes::<32>(&raw) {
        Ok(bytes) => bytes,
        Err(err) => {
            eprintln!("stoch-membrane-daemon fatal: invalid 32-byte hex in {name}: {err}");
            process::exit(1);
        }
    }
}

fn main() {
    let db_path = require_path_env("STOCH_MEMBRANE_DB");
    let sock_path = require_path_env("STOCH_MEMBRANE_SOCK");
    let mac_key = require_hex_env("STOCH_MEMBRANE_MAC_KEY_HEX");
    let session_token = require_hex_env("STOCH_MEMBRANE_TOKEN_HEX");
    let group_vk = require_hex_env("STOCH_MEMBRANE_GROUP_VK_HEX");
    let custodian_pk = require_hex_env("STOCH_MEMBRANE_CUSTODIAN_PK_HEX");

    let ledger = match CustodyLedger::open_with_key(&db_path, mac_key) {
        Ok(l) => l,
        Err(e) => {
            eprintln!("stoch-membrane-daemon failed to open custody ledger: {e}");
            process::exit(1);
        }
    };
    let mut state = match MembraneDaemonState::new(
        ledger,
        OcapPolicyConfig::default_calibrated(),
        group_vk,
        custodian_pk,
        session_token,
    ) {
        Ok(s) => s,
        Err(e) => {
            eprintln!("stoch-membrane-daemon init error: {e}");
            process::exit(1);
        }
    };
    if let Err(e) = serve_uds(&sock_path, &mut state, None) {
        eprintln!("stoch-membrane-daemon serve_uds error: {e}");
        process::exit(1);
    }
}
