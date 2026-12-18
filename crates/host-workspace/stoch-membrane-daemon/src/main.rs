//! Binary entrypoint for `stoch-membrane-daemon`.

#![deny(unsafe_code)]
#![deny(missing_docs)]
#![deny(clippy::float_arithmetic)]
#![forbid(clippy::cast_possible_truncation)]

use std::collections::BTreeSet;
use std::env;
use std::path::PathBuf;
use std::process;

use stoch_custody::CustodyLedger;
use stoch_host::config::OcapPolicyConfig;
use stoch_host::vault::ExternalCustodyPolicy;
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

fn parse_hex_list_env(name: &str) -> BTreeSet<[u8; 32]> {
    match env::var(name) {
        Ok(raw) => {
            let mut set = BTreeSet::new();
            for entry in raw.split(',').map(str::trim).filter(|s| !s.is_empty()) {
                match decode_hex_bytes::<32>(entry) {
                    Ok(pk) => {
                        set.insert(pk);
                    }
                    Err(err) => {
                        eprintln!(
                            "stoch-membrane-daemon fatal: invalid 32-byte hex in {name}: {err}"
                        );
                        process::exit(1);
                    }
                }
            }
            set
        }
        Err(_) => BTreeSet::new(),
    }
}

fn optional_hex_env(name: &str) -> Option<[u8; 32]> {
    let raw = env::var(name).ok()?;
    let trimmed = raw.trim();
    if trimmed.is_empty() {
        return None;
    }
    match decode_hex_bytes::<32>(trimmed) {
        Ok(bytes) => Some(bytes),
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
    let technical_verifier_pk = require_hex_env("STOCH_MEMBRANE_TECH_VERIFIER_PK_HEX");
    let collegiate_certifier_pk = require_hex_env("STOCH_MEMBRANE_COLL_CERTIFIER_PK_HEX");

    let attested_issuers = parse_hex_list_env("STOCH_MEMBRANE_ATTESTED_ISSUERS_HEX");
    let attested_community_issuers = parse_hex_list_env("STOCH_MEMBRANE_COMMUNITY_ISSUERS_HEX");
    let attested_watchdogs = parse_hex_list_env("STOCH_MEMBRANE_WATCHDOGS_HEX");
    let attested_sovereigns = parse_hex_list_env("STOCH_MEMBRANE_ATTESTED_SOVEREIGNS_HEX");
    let attested_external_forums = parse_hex_list_env("STOCH_MEMBRANE_EXTERNAL_FORUMS_HEX");
    let allostatic_care_cfg: Option<(u64, u64, u64)> = match env::var("STOCH_MEMBRANE_ALLOSTATIC_CARE") {
        Ok(raw) if !raw.trim().is_empty() => {
            let parts: Vec<&str> = raw.split(',').map(str::trim).filter(|s| !s.is_empty()).collect();
            if parts.len() != 3 {
                eprintln!(
                    "stoch-membrane-daemon fatal: STOCH_MEMBRANE_ALLOSTATIC_CARE requires r0,floor,wake"
                );
                process::exit(1);
            }
            let parse_part = |s: &str| -> u64 {
                match s.parse::<u64>() {
                    Ok(v) => v,
                    Err(err) => {
                        eprintln!(
                            "stoch-membrane-daemon fatal: invalid STOCH_MEMBRANE_ALLOSTATIC_CARE value: {err}"
                        );
                        process::exit(1);
                    }
                }
            };
            Some((parse_part(parts[0]), parse_part(parts[1]), parse_part(parts[2])))
        }
        _ => None,
    };
    let s3_star_auditor_pk = optional_hex_env("STOCH_MEMBRANE_S3_STAR_AUDITOR_PK_HEX");
    let ext_custodians = parse_hex_list_env("STOCH_MEMBRANE_EXTERNAL_CUSTODIANS_HEX");
    let tsa_pk = optional_hex_env("STOCH_MEMBRANE_TSA_PK_HEX");
    let vault_quorum: usize = match env::var("STOCH_MEMBRANE_VAULT_QUORUM") {
        Ok(raw) if !raw.trim().is_empty() => match raw.trim().parse::<usize>() {
            Ok(q) => q,
            Err(err) => {
                eprintln!(
                    "stoch-membrane-daemon fatal: invalid STOCH_MEMBRANE_VAULT_QUORUM: {err}"
                );
                process::exit(1);
            }
        },
        _ => 2,
    };
    let waiver_policy_cfg = match env::var("STOCH_MEMBRANE_WAIVER_POLICY") {
        Ok(raw) if !raw.trim().is_empty() => {
            let parts: Vec<&str> = raw.split(',').map(str::trim).filter(|s| !s.is_empty()).collect();
            if parts.len() != 8 {
                eprintln!(
                    "stoch-membrane-daemon fatal: STOCH_MEMBRANE_WAIVER_POLICY requires 8 fields (forum_pk,perim_id,rolling_win,max_waivers,max_dwell,annual_win,max_annual_budget,policy_sig)"
                );
                process::exit(1);
            }
            let parse_hex32 = |s: &str, lbl: &str| -> [u8; 32] {
                decode_hex_bytes::<32>(s).unwrap_or_else(|e| {
                    eprintln!("stoch-membrane-daemon fatal: invalid {lbl} in STOCH_MEMBRANE_WAIVER_POLICY: {e}");
                    process::exit(1);
                })
            };
            let parse_u64 = |s: &str, lbl: &str| -> u64 {
                s.parse::<u64>().unwrap_or_else(|e| {
                    eprintln!("stoch-membrane-daemon fatal: invalid {lbl} in STOCH_MEMBRANE_WAIVER_POLICY: {e}");
                    process::exit(1);
                })
            };
            let parse_usize = |s: &str, lbl: &str| -> usize {
                s.parse::<usize>().unwrap_or_else(|e| {
                    eprintln!("stoch-membrane-daemon fatal: invalid {lbl} in STOCH_MEMBRANE_WAIVER_POLICY: {e}");
                    process::exit(1);
                })
            };
            let sig = decode_hex_bytes::<64>(parts[7]).unwrap_or_else(|e| {
                eprintln!("stoch-membrane-daemon fatal: invalid policy_sig in STOCH_MEMBRANE_WAIVER_POLICY: {e}");
                process::exit(1);
            });
            Some((
                parse_hex32(parts[0], "forum_pk"),
                parse_hex32(parts[1], "perim_id"),
                parse_u64(parts[2], "rolling_win"),
                parse_usize(parts[3], "max_waivers"),
                parse_u64(parts[4], "max_dwell"),
                parse_u64(parts[5], "annual_win"),
                parse_u64(parts[6], "max_annual_budget"),
                sig,
            ))
        }
        _ => None,
    };
    let partition_groups = parse_hex_list_env("STOCH_MEMBRANE_PARTITION_GROUPS_HEX");
    let partition_policy_cfg = match env::var("STOCH_MEMBRANE_PARTITION_POLICY") {
        Ok(raw) if !raw.trim().is_empty() => {
            let parts: Vec<&str> = raw.split(',').map(str::trim).filter(|s| !s.is_empty()).collect();
            if parts.len() != 8 {
                eprintln!(
                    "stoch-membrane-daemon fatal: STOCH_MEMBRANE_PARTITION_POLICY requires 8 fields (corr_pk,s3_pk,d_max,rolling_win,max_duty,max_events,base_probation,policy_sig)"
                );
                process::exit(1);
            }
            let parse_hex32 = |s: &str, lbl: &str| -> [u8; 32] {
                decode_hex_bytes::<32>(s).unwrap_or_else(|e| {
                    eprintln!("stoch-membrane-daemon fatal: invalid {lbl} in STOCH_MEMBRANE_PARTITION_POLICY: {e}");
                    process::exit(1);
                })
            };
            let parse_u64 = |s: &str, lbl: &str| -> u64 {
                s.parse::<u64>().unwrap_or_else(|e| {
                    eprintln!("stoch-membrane-daemon fatal: invalid {lbl} in STOCH_MEMBRANE_PARTITION_POLICY: {e}");
                    process::exit(1);
                })
            };
            let parse_usize = |s: &str, lbl: &str| -> usize {
                s.parse::<usize>().unwrap_or_else(|e| {
                    eprintln!("stoch-membrane-daemon fatal: invalid {lbl} in STOCH_MEMBRANE_PARTITION_POLICY: {e}");
                    process::exit(1);
                })
            };
            let sig = decode_hex_bytes::<64>(parts[7]).unwrap_or_else(|e| {
                eprintln!("stoch-membrane-daemon fatal: invalid policy_sig in STOCH_MEMBRANE_PARTITION_POLICY: {e}");
                process::exit(1);
            });
            Some((
                parse_hex32(parts[0], "corr_pk"),
                parse_hex32(parts[1], "s3_pk"),
                parse_u64(parts[2], "d_max"),
                parse_u64(parts[3], "rolling_win"),
                parse_u64(parts[4], "max_duty"),
                parse_usize(parts[5], "max_events"),
                parse_u64(parts[6], "base_probation"),
                sig,
            ))
        }
        _ => None,
    };

    let ledger = match CustodyLedger::open_with_key(&db_path, mac_key) {
        Ok(l) => l,
        Err(e) => {
            eprintln!("stoch-membrane-daemon failed to open custody ledger: {e}");
            process::exit(1);
        }
    };
    let state_res = MembraneDaemonState::new(
        ledger,
        OcapPolicyConfig::default_calibrated(),
        group_vk,
        custodian_pk,
        technical_verifier_pk,
        collegiate_certifier_pk,
        session_token,
    )
    .and_then(|s| s.with_attested_sovereigns(attested_sovereigns))
    .and_then(|s| {
        s.with_attested_dtn_and_novelty(attested_issuers, attested_watchdogs, s3_star_auditor_pk)
    })
    .and_then(|s| {
        if attested_community_issuers.is_empty() {
            Ok(s)
        } else {
            s.with_attested_community_issuers(attested_community_issuers)
        }
    })
    .and_then(|s| {
        if attested_external_forums.is_empty() {
            Ok(s)
        } else {
            s.with_attested_external_forums(attested_external_forums)
        }
    })
    .and_then(|s| match allostatic_care_cfg {
        Some((r0, floor, wake)) => s.with_allostatic_care(r0, floor, wake),
        None => Ok(s),
    })
    .and_then(|s| match waiver_policy_cfg {
        Some((forum_pk, perim_id, r_win, max_w, max_dwell, a_win, max_ann, sig)) => {
            s.with_waiver_policy(forum_pk, perim_id, r_win, max_w, max_dwell, a_win, max_ann, &sig)
        }
        None => Ok(s),
    });
    let state_res = match state_res {
        Ok(s) => match (partition_policy_cfg, partition_groups.is_empty()) {
            (None, true) => Ok(s),
            (Some((corr_pk, s3_pk, d_max, r_win, max_duty, max_ev, base_prob, sig)), false) => s
                .with_partition_policy(
                    d_max,
                    r_win,
                    max_duty,
                    max_ev,
                    base_prob,
                    corr_pk,
                    s3_pk,
                    partition_groups,
                    &sig,
                ),
            _ => {
                eprintln!("stoch-membrane-daemon fatal: partition policy requires both STOCH_MEMBRANE_PARTITION_POLICY and STOCH_MEMBRANE_PARTITION_GROUPS_HEX");
                process::exit(1);
            }
        },
        Err(e) => Err(e),
    };
    let state_res = match state_res {
        Ok(s) => match (ext_custodians.is_empty(), tsa_pk) {
            (true, None) => Ok(s),
            (false, Some(tpk)) => {
                ExternalCustodyPolicy::new(custodian_pk, ext_custodians, tpk, vault_quorum)
                    .and_then(|policy| s.with_vault_anchor(policy))
            }
            _ => {
                eprintln!("stoch-membrane-daemon fatal: external vault requires both STOCH_MEMBRANE_EXTERNAL_CUSTODIANS_HEX and STOCH_MEMBRANE_TSA_PK_HEX");
                process::exit(1);
            }
        },
        Err(e) => Err(e),
    };
    let mut state = match state_res {
        Ok(s) => s,
        Err(e) => {
            eprintln!("stoch-membrane-daemon init error: {e}");
            process::exit(1);
        }
    };
    if let Err(e) = state.verify_persisted_subsystems_configured() {
        eprintln!("stoch-membrane-daemon fatal preflight error (persisted subsystem stripped): {e}");
        process::exit(1);
    }
    if let Err(e) = serve_uds(&sock_path, &mut state, None) {
        eprintln!("stoch-membrane-daemon serve_uds error: {e}");
        process::exit(1);
    }
}
