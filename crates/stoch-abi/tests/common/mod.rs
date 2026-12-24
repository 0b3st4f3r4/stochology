//! Shared wire fixtures for `stoch-abi` host integration tests.

use stoch_abi::{
    BilateralCouplingRec, BilateralOut, DiagnosisOut, RegimeOut, StateRec, StepTriple, VerdictOut,
};

/// A sealed state that takes the buffered branch: `l > c`, no floor, no latency.
pub fn buffered_record() -> StateRec {
    StateRec {
        instrument: 0,
        missing_slot: 0,
        l: 200,
        u: 400,
        c: 120,
        b: 0,
        r: 1000,
        tts: 101,
        ttr_eff: 100,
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
        guard: [900_000; 7],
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
        reserved1: [0u8; 28],
    }
}

/// A default valid bilateral coupling descriptor with tempo advantage for actor `A`.
pub fn bilateral_coupling() -> BilateralCouplingRec {
    BilateralCouplingRec {
        tau_loop_a: 10,
        tau_loop_b: 20,
        tau_dwell_a: 5,
        basin_tol_b: 100,
        basin_load_b: 20,
        spillover_a_to_b: 30,
    }
}

/// The sentinel bilateral output record a caller initializes before the call.
pub fn bilateral_out() -> BilateralOut {
    BilateralOut {
        regime_a_tag: -7,
        regime_b_tag: -7,
        regime_a: regime_out(),
        regime_b: regime_out(),
        basin_b_margin: -7,
        tempo_advantage_a: -7,
        basin_b_breached: -7,
        chattering_a: -7,
        reserved: [0x7F; 4],
    }
}

/// The empty regime record a caller writes into before the call.
pub fn regime_out() -> RegimeOut {
    RegimeOut {
        payload_0: -7,
        payload_1: -7,
        payload_2: -7,
        reserved: [0x7F; 48],
    }
}

/// The empty verdict record a caller writes into before the call.
pub fn verdict_out() -> VerdictOut {
    VerdictOut {
        proposition: -7,
        site: -7,
        margin: -7,
        at_step: -7,
        reason: -7,
        reserved: [0x7F; 36],
    }
}

/// The empty diagnosis record a caller writes into before the call.
pub fn diagnosis_out() -> DiagnosisOut {
    DiagnosisOut {
        binding_axis: -7,
        absorbed: -7,
        s_epi: -7,
        s_vital: -7,
        s_gov: -7,
        ruin_step: -7,
        terminal_reserve: -7,
        theta_basin: -7,
    }
}

/// Construct one [`StepTriple`] fixture row.
pub fn triple(
    s_epi: i64,
    s_vital: i64,
    s_gov: i64,
    theta_basin: i64,
    absorbed: i32,
    reserve: i32,
) -> StepTriple {
    StepTriple {
        s_epi,
        s_vital,
        s_gov,
        theta_basin,
        absorbed,
        reserve,
    }
}
