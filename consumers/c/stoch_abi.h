#ifndef STOCH_ABI_H
#define STOCH_ABI_H

#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

/* -------------------------------------------------------------------------
 * ABI v3 constants (pinned against crates/stoch-abi/abi.toml and stoch-core)
 * ------------------------------------------------------------------------- */

#define STOCH_ABI_VERSION          INT64_C(3)
#define STOCH_E_CALLER_CONTRACT    (-14)
#define STOCH_E_SCALE_OVERFLOW     (-5)
#define STOCH_E_UNKNOWN_TAG        (-101)
#define STOCH_E_UNKNOWN_PAYLOAD    (-102)

#define STOCH_STATE_REC_BYTES          256
#define STOCH_REGIME_OUT_BYTES         64
#define STOCH_VERDICT_OUT_BYTES        64
#define STOCH_STEP_TRIPLE_BYTES        40
#define STOCH_DIAGNOSIS_OUT_BYTES      56
#define STOCH_BILATERAL_COUPLING_BYTES 48
#define STOCH_BILATERAL_OUT_BYTES      160
#define STOCH_DIGEST_BYTES             32
#define STOCH_ARENA_STEP_BYTES         320
#define STOCH_ARENA_HEADER_BYTES       472
#define STOCH_MAX_STEPS                1024

#define STOCH_SCALE                INT64_C(1000000)
#define STOCH_MAX_ABS              INT64_C(1000000000)
#define STOCH_SCORE_MISSING        INT64_C(-1)

/* Regime tags (0..=5) */
enum {
    STOCH_REGIME_BUFFERED_ACTION           = 0,
    STOCH_REGIME_REVERSIBLE_FRACTIONAL_PROBE = 1,
    STOCH_REGIME_INWARD_ACTION             = 2,
    STOCH_REGIME_QUARANTINE                = 3,
    STOCH_REGIME_ALGEDONIC_HALT            = 4,
    STOCH_REGIME_NO_ACTION                 = 5
};

/* ActionSet tags (0..=2) */
enum {
    STOCH_ACTION_EXTERNAL    = 0,
    STOCH_ACTION_INWARD_ONLY = 1,
    STOCH_ACTION_NONE        = 2
};

/* Verdict tags (0..=3) */
enum {
    STOCH_VERDICT_INTERIOR   = 0,
    STOCH_VERDICT_BOUNDARY   = 1,
    STOCH_VERDICT_COLLAPSE   = 2,
    STOCH_VERDICT_UNPARSABLE = 3
};

/* Axis tags (0..=3) */
enum {
    STOCH_AXIS_NONE  = 0,
    STOCH_AXIS_EPI   = 1,
    STOCH_AXIS_VITAL = 2,
    STOCH_AXIS_GOV   = 3
};

/* AxisMask bit flags (1=epi, 2=vital, 4=gov) */
enum {
    STOCH_AXIS_MASK_EPI   = 1u,
    STOCH_AXIS_MASK_VITAL = 2u,
    STOCH_AXIS_MASK_GOV   = 4u
};

/* -------------------------------------------------------------------------
 * Wire record structs (#[repr(C)], little-endian, 8-byte aligned)
 * ------------------------------------------------------------------------- */

typedef struct {
    int32_t instrument;
    int32_t missing_slot;
    int64_t l;
    int64_t u;
    int64_t c;
    int64_t b;
    int64_t r;
    int64_t tts;
    int64_t ttr_eff;
    int64_t n_eff;
    int64_t defect;
    int32_t reversible;
    int32_t gov_corrupt;
    int32_t vital_floor;
    int32_t gov_floor;
    int32_t tape;
    int32_t site;
    int64_t accept_threshold;
    int64_t band_width;
    int64_t guard[7];
    int64_t budget;
    int64_t elapsed;
    int32_t proposition;
    int32_t step_index;
    int32_t lethal_omission;
    int32_t reopen_sealed;
    int32_t clocks_missing;
    int32_t basin_unverified;
    int32_t initiative;
    int32_t metis_firewall_breached;
    int32_t commitment_unbonded;
    uint8_t reserved1[28];
} stoch_state_rec_t;

typedef struct {
    int64_t payload_0;
    int32_t payload_1;
    int32_t payload_2;
    uint8_t reserved[48];
} stoch_regime_out_t;

typedef struct {
    int32_t proposition;
    int32_t site;
    int64_t margin;
    int64_t at_step;
    int32_t reason;
    uint8_t reserved[36];
} stoch_verdict_out_t;

typedef struct {
    int64_t s_epi;
    int64_t s_vital;
    int64_t s_gov;
    int64_t theta_basin;
    int32_t absorbed;
    int32_t reserve;
} stoch_step_triple_t;

typedef struct {
    int32_t binding_axis;
    int32_t absorbed;
    int64_t s_epi;
    int64_t s_vital;
    int64_t s_gov;
    int64_t ruin_step;
    int64_t terminal_reserve;
    int64_t theta_basin;
} stoch_diagnosis_out_t;

typedef struct {
    int64_t tau_loop_a;
    int64_t tau_loop_b;
    int64_t tau_dwell_a;
    int64_t basin_tol_b;
    int64_t basin_load_b;
    int64_t spillover_a_to_b;
} stoch_bilateral_coupling_t;

typedef struct {
    int32_t regime_a_tag;
    int32_t regime_b_tag;
    stoch_regime_out_t regime_a;
    stoch_regime_out_t regime_b;
    int64_t basin_b_margin;
    int32_t tempo_advantage_a;
    int32_t basin_b_breached;
    int32_t chattering_a;
    uint8_t reserved[4];
} stoch_bilateral_out_t;

/* -------------------------------------------------------------------------
 * Compile-time ABI layout pins against crates/stoch-abi/abi.toml
 * ------------------------------------------------------------------------- */

_Static_assert(sizeof(stoch_state_rec_t) == STOCH_STATE_REC_BYTES, "StateRec size must be 256");
_Static_assert(_Alignof(stoch_state_rec_t) == 8, "StateRec align must be 8");
_Static_assert(offsetof(stoch_state_rec_t, instrument) == 0, "StateRec.instrument offset");
_Static_assert(offsetof(stoch_state_rec_t, missing_slot) == 4, "StateRec.missing_slot offset");
_Static_assert(offsetof(stoch_state_rec_t, l) == 8, "StateRec.l offset");
_Static_assert(offsetof(stoch_state_rec_t, u) == 16, "StateRec.u offset");
_Static_assert(offsetof(stoch_state_rec_t, c) == 24, "StateRec.c offset");
_Static_assert(offsetof(stoch_state_rec_t, b) == 32, "StateRec.b offset");
_Static_assert(offsetof(stoch_state_rec_t, r) == 40, "StateRec.r offset");
_Static_assert(offsetof(stoch_state_rec_t, tts) == 48, "StateRec.tts offset");
_Static_assert(offsetof(stoch_state_rec_t, ttr_eff) == 56, "StateRec.ttr_eff offset");
_Static_assert(offsetof(stoch_state_rec_t, n_eff) == 64, "StateRec.n_eff offset");
_Static_assert(offsetof(stoch_state_rec_t, defect) == 72, "StateRec.defect offset");
_Static_assert(offsetof(stoch_state_rec_t, reversible) == 80, "StateRec.reversible offset");
_Static_assert(offsetof(stoch_state_rec_t, gov_corrupt) == 84, "StateRec.gov_corrupt offset");
_Static_assert(offsetof(stoch_state_rec_t, vital_floor) == 88, "StateRec.vital_floor offset");
_Static_assert(offsetof(stoch_state_rec_t, gov_floor) == 92, "StateRec.gov_floor offset");
_Static_assert(offsetof(stoch_state_rec_t, tape) == 96, "StateRec.tape offset");
_Static_assert(offsetof(stoch_state_rec_t, site) == 100, "StateRec.site offset");
_Static_assert(offsetof(stoch_state_rec_t, accept_threshold) == 104, "StateRec.accept_threshold offset");
_Static_assert(offsetof(stoch_state_rec_t, band_width) == 112, "StateRec.band_width offset");
_Static_assert(offsetof(stoch_state_rec_t, guard) == 120, "StateRec.guard offset");
_Static_assert(offsetof(stoch_state_rec_t, budget) == 176, "StateRec.budget offset");
_Static_assert(offsetof(stoch_state_rec_t, elapsed) == 184, "StateRec.elapsed offset");
_Static_assert(offsetof(stoch_state_rec_t, proposition) == 192, "StateRec.proposition offset");
_Static_assert(offsetof(stoch_state_rec_t, step_index) == 196, "StateRec.step_index offset");
_Static_assert(offsetof(stoch_state_rec_t, lethal_omission) == 200, "StateRec.lethal_omission offset");
_Static_assert(offsetof(stoch_state_rec_t, reopen_sealed) == 204, "StateRec.reopen_sealed offset");
_Static_assert(offsetof(stoch_state_rec_t, clocks_missing) == 208, "StateRec.clocks_missing offset");
_Static_assert(offsetof(stoch_state_rec_t, basin_unverified) == 212, "StateRec.basin_unverified offset");
_Static_assert(offsetof(stoch_state_rec_t, initiative) == 216, "StateRec.initiative offset");
_Static_assert(offsetof(stoch_state_rec_t, metis_firewall_breached) == 220, "StateRec.metis_firewall_breached offset");
_Static_assert(offsetof(stoch_state_rec_t, commitment_unbonded) == 224, "StateRec.commitment_unbonded offset");
_Static_assert(offsetof(stoch_state_rec_t, reserved1) == 228, "StateRec.reserved1 offset");

_Static_assert(sizeof(stoch_regime_out_t) == STOCH_REGIME_OUT_BYTES, "RegimeOut size must be 64");
_Static_assert(_Alignof(stoch_regime_out_t) == 8, "RegimeOut align must be 8");
_Static_assert(offsetof(stoch_regime_out_t, payload_0) == 0, "RegimeOut.payload_0 offset");
_Static_assert(offsetof(stoch_regime_out_t, payload_1) == 8, "RegimeOut.payload_1 offset");
_Static_assert(offsetof(stoch_regime_out_t, payload_2) == 12, "RegimeOut.payload_2 offset");
_Static_assert(offsetof(stoch_regime_out_t, reserved) == 16, "RegimeOut.reserved offset");

_Static_assert(sizeof(stoch_verdict_out_t) == STOCH_VERDICT_OUT_BYTES, "VerdictOut size must be 64");
_Static_assert(_Alignof(stoch_verdict_out_t) == 8, "VerdictOut align must be 8");
_Static_assert(offsetof(stoch_verdict_out_t, proposition) == 0, "VerdictOut.proposition offset");
_Static_assert(offsetof(stoch_verdict_out_t, site) == 4, "VerdictOut.site offset");
_Static_assert(offsetof(stoch_verdict_out_t, margin) == 8, "VerdictOut.margin offset");
_Static_assert(offsetof(stoch_verdict_out_t, at_step) == 16, "VerdictOut.at_step offset");
_Static_assert(offsetof(stoch_verdict_out_t, reason) == 24, "VerdictOut.reason offset");
_Static_assert(offsetof(stoch_verdict_out_t, reserved) == 28, "VerdictOut.reserved offset");

_Static_assert(sizeof(stoch_step_triple_t) == STOCH_STEP_TRIPLE_BYTES, "StepTriple size must be 40");
_Static_assert(_Alignof(stoch_step_triple_t) == 8, "StepTriple align must be 8");
_Static_assert(offsetof(stoch_step_triple_t, s_epi) == 0, "StepTriple.s_epi offset");
_Static_assert(offsetof(stoch_step_triple_t, s_vital) == 8, "StepTriple.s_vital offset");
_Static_assert(offsetof(stoch_step_triple_t, s_gov) == 16, "StepTriple.s_gov offset");
_Static_assert(offsetof(stoch_step_triple_t, theta_basin) == 24, "StepTriple.theta_basin offset");
_Static_assert(offsetof(stoch_step_triple_t, absorbed) == 32, "StepTriple.absorbed offset");
_Static_assert(offsetof(stoch_step_triple_t, reserve) == 36, "StepTriple.reserve offset");

_Static_assert(sizeof(stoch_diagnosis_out_t) == STOCH_DIAGNOSIS_OUT_BYTES, "DiagnosisOut size must be 56");
_Static_assert(_Alignof(stoch_diagnosis_out_t) == 8, "DiagnosisOut align must be 8");
_Static_assert(offsetof(stoch_diagnosis_out_t, binding_axis) == 0, "DiagnosisOut.binding_axis offset");
_Static_assert(offsetof(stoch_diagnosis_out_t, absorbed) == 4, "DiagnosisOut.absorbed offset");
_Static_assert(offsetof(stoch_diagnosis_out_t, s_epi) == 8, "DiagnosisOut.s_epi offset");
_Static_assert(offsetof(stoch_diagnosis_out_t, s_vital) == 16, "DiagnosisOut.s_vital offset");
_Static_assert(offsetof(stoch_diagnosis_out_t, s_gov) == 24, "DiagnosisOut.s_gov offset");
_Static_assert(offsetof(stoch_diagnosis_out_t, ruin_step) == 32, "DiagnosisOut.ruin_step offset");
_Static_assert(offsetof(stoch_diagnosis_out_t, terminal_reserve) == 40, "DiagnosisOut.terminal_reserve offset");
_Static_assert(offsetof(stoch_diagnosis_out_t, theta_basin) == 48, "DiagnosisOut.theta_basin offset");

_Static_assert(sizeof(stoch_bilateral_coupling_t) == STOCH_BILATERAL_COUPLING_BYTES, "BilateralCouplingRec size must be 48");
_Static_assert(_Alignof(stoch_bilateral_coupling_t) == 8, "BilateralCouplingRec align must be 8");
_Static_assert(offsetof(stoch_bilateral_coupling_t, tau_loop_a) == 0, "BilateralCouplingRec.tau_loop_a offset");
_Static_assert(offsetof(stoch_bilateral_coupling_t, tau_loop_b) == 8, "BilateralCouplingRec.tau_loop_b offset");
_Static_assert(offsetof(stoch_bilateral_coupling_t, tau_dwell_a) == 16, "BilateralCouplingRec.tau_dwell_a offset");
_Static_assert(offsetof(stoch_bilateral_coupling_t, basin_tol_b) == 24, "BilateralCouplingRec.basin_tol_b offset");
_Static_assert(offsetof(stoch_bilateral_coupling_t, basin_load_b) == 32, "BilateralCouplingRec.basin_load_b offset");
_Static_assert(offsetof(stoch_bilateral_coupling_t, spillover_a_to_b) == 40, "BilateralCouplingRec.spillover_a_to_b offset");

_Static_assert(sizeof(stoch_bilateral_out_t) == STOCH_BILATERAL_OUT_BYTES, "BilateralOut size must be 160");
_Static_assert(_Alignof(stoch_bilateral_out_t) == 8, "BilateralOut align must be 8");
_Static_assert(offsetof(stoch_bilateral_out_t, regime_a_tag) == 0, "BilateralOut.regime_a_tag offset");
_Static_assert(offsetof(stoch_bilateral_out_t, regime_b_tag) == 4, "BilateralOut.regime_b_tag offset");
_Static_assert(offsetof(stoch_bilateral_out_t, regime_a) == 8, "BilateralOut.regime_a offset");
_Static_assert(offsetof(stoch_bilateral_out_t, regime_b) == 72, "BilateralOut.regime_b offset");
_Static_assert(offsetof(stoch_bilateral_out_t, basin_b_margin) == 136, "BilateralOut.basin_b_margin offset");
_Static_assert(offsetof(stoch_bilateral_out_t, tempo_advantage_a) == 144, "BilateralOut.tempo_advantage_a offset");
_Static_assert(offsetof(stoch_bilateral_out_t, basin_b_breached) == 148, "BilateralOut.basin_b_breached offset");
_Static_assert(offsetof(stoch_bilateral_out_t, chattering_a) == 152, "BilateralOut.chattering_a offset");
_Static_assert(offsetof(stoch_bilateral_out_t, reserved) == 156, "BilateralOut.reserved offset");

_Static_assert(
    sizeof(stoch_state_rec_t) + sizeof(stoch_regime_out_t) == STOCH_ARENA_STEP_BYTES,
    "Arena step stride must equal StateRec + RegimeOut"
);
_Static_assert(
    sizeof(stoch_state_rec_t) + sizeof(stoch_regime_out_t) + sizeof(stoch_verdict_out_t) +
        sizeof(stoch_diagnosis_out_t) + STOCH_DIGEST_BYTES == STOCH_ARENA_HEADER_BYTES,
    "Arena header must match abi.toml"
);

/* -------------------------------------------------------------------------
 * Shared library export signatures (linear i32 pointer convention)
 * ------------------------------------------------------------------------- */

typedef int64_t (*stoch_abi_version_fn)(void);
typedef int32_t (*stoch_vectors_hash_fn)(int32_t out_ptr);
typedef int32_t (*stoch_step_fn)(int32_t rec_ptr, int32_t out_ptr);
typedef int32_t (*stoch_step_bilateral_fn)(
    int32_t rec_a_ptr,
    int32_t rec_b_ptr,
    int32_t coupling_ptr,
    int32_t out_ptr
);
typedef int32_t (*stoch_accept_fn)(int32_t rec_ptr, int32_t out_ptr);
typedef int32_t (*stoch_accept_sentence_fn)(int32_t recs_ptr, int32_t len, int32_t out_ptr);
typedef int32_t (*stoch_diagnose_fn)(int32_t triples_ptr, int32_t len, int32_t out_ptr);

typedef struct {
    void *dl_handle;
    stoch_abi_version_fn abi_version;
    stoch_vectors_hash_fn vectors_hash;
    stoch_step_fn step;
    stoch_step_bilateral_fn step_bilateral;
    stoch_accept_fn accept;
    stoch_accept_sentence_fn accept_sentence;
    stoch_diagnose_fn diagnose;
} stoch_abi_syms_t;

/* -------------------------------------------------------------------------
 * Decoded regime / verdict and ActionSet helpers
 * ------------------------------------------------------------------------- */

typedef struct {
    int32_t tag;
    bool has_fraction;
    int64_t fraction;
    bool has_constraint;
    int32_t constraint;
    bool has_missing;
    int32_t missing;
    bool has_cause;
    int32_t cause;
} stoch_regime_t;

typedef struct {
    int32_t tag;
    int32_t proposition;
    int32_t site;
    int64_t margin;
    int64_t at_step;
    int32_t reason;
} stoch_verdict_t;

typedef struct {
    stoch_regime_t regime_a;
    stoch_regime_t regime_b;
    int64_t basin_b_margin;
    bool tempo_advantage_a;
    bool basin_b_breached;
    bool chattering_a;
} stoch_bilateral_t;

static inline int32_t stoch_action_set(int32_t regime_tag) {
    if (regime_tag < 0 || regime_tag > 5) {
        return STOCH_E_UNKNOWN_TAG;
    }
    if (regime_tag == STOCH_REGIME_NO_ACTION) {
        return STOCH_ACTION_NONE;
    }
    if (regime_tag == STOCH_REGIME_INWARD_ACTION ||
        regime_tag == STOCH_REGIME_QUARANTINE ||
        regime_tag == STOCH_REGIME_ALGEDONIC_HALT) {
        return STOCH_ACTION_INWARD_ONLY;
    }
    return STOCH_ACTION_EXTERNAL;
}

static inline int32_t stoch_decode_regime(
    int32_t tag,
    const stoch_regime_out_t *raw,
    stoch_regime_t *out
) {
    if (!raw || !out) {
        return STOCH_E_CALLER_CONTRACT;
    }
    if (tag < 0) { return tag; } /* preserve negative regime/caller refusal */
    if (tag > 5) {
        return STOCH_E_UNKNOWN_TAG;
    }
    *out = (stoch_regime_t){ .tag = tag };
    if (tag == STOCH_REGIME_REVERSIBLE_FRACTIONAL_PROBE) {
        out->has_fraction = true;
        out->fraction = raw->payload_0;
    } else if (tag == STOCH_REGIME_INWARD_ACTION) {
        if (raw->payload_1 < 0 || raw->payload_1 > 1) {
            return STOCH_E_UNKNOWN_PAYLOAD;
        }
        out->has_constraint = true;
        out->constraint = raw->payload_1;
    } else if (tag == STOCH_REGIME_QUARANTINE) {
        if (raw->payload_1 < 1 || raw->payload_1 > 7) {
            return STOCH_E_UNKNOWN_PAYLOAD;
        }
        out->has_missing = true;
        out->missing = raw->payload_1;
    } else if (tag == STOCH_REGIME_ALGEDONIC_HALT) {
        if (raw->payload_1 < 0 || raw->payload_1 > 4) {
            return STOCH_E_UNKNOWN_PAYLOAD;
        }
        out->has_cause = true;
        out->cause = raw->payload_1;
    }
    return 0;
}

static inline int32_t stoch_decode_verdict(
    int32_t tag,
    const stoch_verdict_out_t *raw,
    stoch_verdict_t *out
) {
    if (!raw || !out) {
        return STOCH_E_CALLER_CONTRACT;
    }
    if (tag < 0) { return tag; } /* preserve negative verdict/caller refusal */
    if (tag > 3) {
        return STOCH_E_UNKNOWN_TAG;
    }
    if (tag == STOCH_VERDICT_UNPARSABLE) {
        if (raw->reason < 1 || raw->reason > 5) {
            return STOCH_E_UNKNOWN_PAYLOAD;
        }
    } else if (raw->reason != 0) {
        return STOCH_E_UNKNOWN_PAYLOAD;
    }
    out->tag = tag;
    out->proposition = raw->proposition;
    out->site = raw->site;
    out->margin = raw->margin;
    out->at_step = raw->at_step;
    out->reason = raw->reason;
    return 0;
}

static inline int32_t stoch_decode_bilateral_out(
    int32_t tag,
    const stoch_bilateral_out_t *raw,
    stoch_bilateral_t *out
) {
    if (!raw || !out) {
        return STOCH_E_CALLER_CONTRACT;
    }
    if (tag < 0) { return tag; }
    if (tag > STOCH_REGIME_NO_ACTION) {
        return STOCH_E_UNKNOWN_TAG;
    }
    if (raw->reserved[0] != 0u || raw->reserved[1] != 0u ||
        raw->reserved[2] != 0u || raw->reserved[3] != 0u) {
        return STOCH_E_CALLER_CONTRACT;
    }
    if (raw->regime_a_tag != tag) {
        return STOCH_E_UNKNOWN_TAG;
    }
    if (raw->basin_b_margin < 0 || raw->basin_b_margin > STOCH_SCALE) {
        return STOCH_E_UNKNOWN_PAYLOAD;
    }
    if ((raw->tempo_advantage_a != 0 && raw->tempo_advantage_a != 1) ||
        (raw->basin_b_breached != 0 && raw->basin_b_breached != 1) ||
        (raw->chattering_a != 0 && raw->chattering_a != 1)) {
        return STOCH_E_CALLER_CONTRACT;
    }
    stoch_bilateral_t decoded;
    int32_t rc = stoch_decode_regime(raw->regime_a_tag, &raw->regime_a, &decoded.regime_a);
    if (rc != 0) { return rc; }
    rc = stoch_decode_regime(raw->regime_b_tag, &raw->regime_b, &decoded.regime_b);
    if (rc != 0) { return rc; }
    decoded.basin_b_margin = raw->basin_b_margin;
    decoded.tempo_advantage_a = raw->tempo_advantage_a == 1;
    decoded.basin_b_breached = raw->basin_b_breached == 1;
    decoded.chattering_a = raw->chattering_a == 1;
    *out = decoded;
    return 0;
}

/* -------------------------------------------------------------------------
 * AxisMask & binding_set_within helpers (mirrors stoch_core::AxisMask)
 * ------------------------------------------------------------------------- */

typedef struct {
    uint8_t bits;
} stoch_axis_mask_t;

static inline stoch_axis_mask_t stoch_axis_mask_empty(void) {
    stoch_axis_mask_t m = { 0u };
    return m;
}

static inline stoch_axis_mask_t stoch_axis_mask_from_bits(uint8_t bits) {
    stoch_axis_mask_t m = {
        (uint8_t)(bits & (STOCH_AXIS_MASK_EPI | STOCH_AXIS_MASK_VITAL | STOCH_AXIS_MASK_GOV))
    };
    return m;
}

static inline uint8_t stoch_axis_mask_bits(stoch_axis_mask_t mask) {
    return (uint8_t)(mask.bits & 0x07u);
}

static inline bool stoch_axis_mask_contains(stoch_axis_mask_t mask, int32_t axis) {
    uint8_t bit = 0u;
    if (axis == STOCH_AXIS_EPI) {
        bit = STOCH_AXIS_MASK_EPI;
    } else if (axis == STOCH_AXIS_VITAL) {
        bit = STOCH_AXIS_MASK_VITAL;
    } else if (axis == STOCH_AXIS_GOV) {
        bit = STOCH_AXIS_MASK_GOV;
    }
    return (mask.bits & bit) != 0u;
}

static inline uint8_t stoch_axis_mask_count(stoch_axis_mask_t mask) {
    return (uint8_t)((mask.bits & STOCH_AXIS_MASK_EPI) +
                     ((mask.bits & STOCH_AXIS_MASK_VITAL) >> 1) +
                     ((mask.bits & STOCH_AXIS_MASK_GOV) >> 2));
}

static inline bool stoch_axis_mask_is_empty(stoch_axis_mask_t mask) {
    return (mask.bits & 0x07u) == 0u;
}

static inline bool stoch_axis_mask_is_tied(stoch_axis_mask_t mask) {
    return stoch_axis_mask_count(mask) > 1u;
}

static inline int32_t stoch_out_binding_set_within(
    const stoch_diagnosis_out_t *d,
    int64_t fwer_band,
    stoch_axis_mask_t *out_mask
) {
    if (!d || !out_mask) {
        return STOCH_E_CALLER_CONTRACT;
    }
    if (fwer_band < 0 || fwer_band > STOCH_MAX_ABS) {
        return STOCH_E_SCALE_OVERFLOW;
    }
    if (d->binding_axis == STOCH_AXIS_NONE || d->ruin_step == 0) {
        *out_mask = stoch_axis_mask_empty();
        return 0;
    }
    int64_t m_min = STOCH_SCORE_MISSING;
    if (d->binding_axis == STOCH_AXIS_EPI) {
        m_min = d->s_epi;
    } else if (d->binding_axis == STOCH_AXIS_VITAL) {
        m_min = d->s_vital;
    } else if (d->binding_axis == STOCH_AXIS_GOV) {
        m_min = d->s_gov;
    } else {
        return STOCH_E_UNKNOWN_TAG;
    }
    if (m_min < 0) {
        *out_mask = stoch_axis_mask_empty();
        return 0;
    }
    if (m_min > INT64_MAX - fwer_band) {
        return STOCH_E_SCALE_OVERFLOW;
    }
    int64_t threshold = m_min + fwer_band;
    uint8_t bits = 0u;
    if (d->s_epi >= 0 && d->s_epi <= threshold) {
        bits |= STOCH_AXIS_MASK_EPI;
    }
    if (d->absorbed == 0 && d->s_vital >= 0 && d->s_vital <= threshold) {
        bits |= STOCH_AXIS_MASK_VITAL;
    }
    if (d->s_gov >= 0 && d->s_gov <= threshold) {
        bits |= STOCH_AXIS_MASK_GOV;
    }
    *out_mask = stoch_axis_mask_from_bits(bits);
    return 0;
}

/* -------------------------------------------------------------------------
 * Opaque ex-post DiagnosisView separation (diagnostic, never a control law)
 *
 * `stoch_diagnosis_view_t` is intentionally an incomplete type here: callers
 * hold only `const stoch_diagnosis_view_t *` and cannot allocate, mutate, or
 * convert an ex-post diagnosis into `stoch_state_rec_t` or a regime.
 * `stoch_diagnosis_view_observe` returns a freshly heap-allocated handle (or
 * `NULL` on `NULL` input or allocation failure) owned by the caller; callers
 * must release it via `stoch_diagnosis_view_free` (safe to call with `NULL`).
 * ------------------------------------------------------------------------- */

typedef struct stoch_diagnosis_view stoch_diagnosis_view_t;

const stoch_diagnosis_view_t *stoch_diagnosis_view_observe(const stoch_diagnosis_out_t *wire);
void stoch_diagnosis_view_free(const stoch_diagnosis_view_t *view);
int32_t stoch_diagnosis_view_binding_axis(const stoch_diagnosis_view_t *view);
stoch_axis_mask_t stoch_diagnosis_view_binding_mask(const stoch_diagnosis_view_t *view);
int32_t stoch_diagnosis_view_absorbed(const stoch_diagnosis_view_t *view);
int64_t stoch_diagnosis_view_s_epi(const stoch_diagnosis_view_t *view);
int64_t stoch_diagnosis_view_s_vital(const stoch_diagnosis_view_t *view);
int64_t stoch_diagnosis_view_s_gov(const stoch_diagnosis_view_t *view);
int64_t stoch_diagnosis_view_ruin_step(const stoch_diagnosis_view_t *view);
int64_t stoch_diagnosis_view_terminal_reserve(const stoch_diagnosis_view_t *view);
int64_t stoch_diagnosis_view_theta_basin(const stoch_diagnosis_view_t *view);
int32_t stoch_binding_set_within(
    const stoch_diagnosis_view_t *view,
    int64_t fwer_band,
    stoch_axis_mask_t *out_mask
);

#ifdef __cplusplus
}
#endif

#endif /* STOCH_ABI_H */
