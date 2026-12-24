#define _GNU_SOURCE

#include "stoch_abi.h"

#include <ctype.h>
#include <dlfcn.h>
#include <errno.h>
#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>

/* -------------------------------------------------------------------------
 * Minimal FIPS 180-4 SHA-256 (zero external dependencies)
 * ------------------------------------------------------------------------- */

typedef struct {
    uint32_t state[8];
    uint64_t bitlen;
    uint8_t data[64];
    size_t datalen;
} sha256_ctx_t;

static inline uint32_t rotr32(uint32_t x, uint32_t n) {
    return (x >> n) | (x << (32u - n));
}

static void sha256_transform(sha256_ctx_t *ctx, const uint8_t block[64]) {
    static const uint32_t k[64] = {
        0x428a2f98u, 0x71374491u, 0xb5c0fbcfu, 0xe9b5dba5u,
        0x3956c25bu, 0x59f111f1u, 0x923f82a4u, 0xab1c5ed5u,
        0xd807aa98u, 0x12835b01u, 0x243185beu, 0x550c7dc3u,
        0x72be5d74u, 0x80deb1feu, 0x9bdc06a7u, 0xc19bf174u,
        0xe49b69c1u, 0xefbe4786u, 0x0fc19dc6u, 0x240ca1ccu,
        0x2de92c6fu, 0x4a7484aau, 0x5cb0a9dcu, 0x76f988dau,
        0x983e5152u, 0xa831c66du, 0xb00327c8u, 0xbf597fc7u,
        0xc6e00bf3u, 0xd5a79147u, 0x06ca6351u, 0x14292967u,
        0x27b70a85u, 0x2e1b2138u, 0x4d2c6dfcu, 0x53380d13u,
        0x650a7354u, 0x766a0abbu, 0x81c2c92eu, 0x92722c85u,
        0xa2bfe8a1u, 0xa81a664bu, 0xc24b8b70u, 0xc76c51a3u,
        0xd192e819u, 0xd6990624u, 0xf40e3585u, 0x106aa070u,
        0x19a4c116u, 0x1e376c08u, 0x2748774cu, 0x34b0bcb5u,
        0x391c0cb3u, 0x4ed8aa4au, 0x5b9cca4fu, 0x682e6ff3u,
        0x748f82eeu, 0x78a5636fu, 0x84c87814u, 0x8cc70208u,
        0x90befffau, 0xa4506cebu, 0xbef9a3f7u, 0xc67178f2u,
    };
    uint32_t m[64];
    for (size_t i = 0; i < 16; i++) {
        m[i] = ((uint32_t)block[i * 4] << 24) |
               ((uint32_t)block[i * 4 + 1] << 16) |
               ((uint32_t)block[i * 4 + 2] << 8) |
               ((uint32_t)block[i * 4 + 3]);
    }
    for (size_t i = 16; i < 64; i++) {
        uint32_t s0 = rotr32(m[i - 15], 7u) ^ rotr32(m[i - 15], 18u) ^ (m[i - 15] >> 3);
        uint32_t s1 = rotr32(m[i - 2], 17u) ^ rotr32(m[i - 2], 19u) ^ (m[i - 2] >> 10);
        m[i] = m[i - 16] + s0 + m[i - 7] + s1;
    }
    uint32_t a = ctx->state[0], b = ctx->state[1], c = ctx->state[2], d = ctx->state[3];
    uint32_t e = ctx->state[4], f = ctx->state[5], g = ctx->state[6], h = ctx->state[7];
    for (size_t i = 0; i < 64; i++) {
        uint32_t S1 = rotr32(e, 6u) ^ rotr32(e, 11u) ^ rotr32(e, 25u);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t temp1 = h + S1 + ch + k[i] + m[i];
        uint32_t S0 = rotr32(a, 2u) ^ rotr32(a, 13u) ^ rotr32(a, 22u);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t temp2 = S0 + maj;
        h = g; g = f; f = e; e = d + temp1;
        d = c; c = b; b = a; a = temp1 + temp2;
    }
    ctx->state[0] += a; ctx->state[1] += b; ctx->state[2] += c; ctx->state[3] += d;
    ctx->state[4] += e; ctx->state[5] += f; ctx->state[6] += g; ctx->state[7] += h;
}

static void sha256_init(sha256_ctx_t *ctx) {
    ctx->datalen = 0;
    ctx->bitlen = 0;
    ctx->state[0] = 0x6a09e667u; ctx->state[1] = 0xbb67ae85u;
    ctx->state[2] = 0x3c6ef372u; ctx->state[3] = 0xa54ff53au;
    ctx->state[4] = 0x510e527fu; ctx->state[5] = 0x9b05688cu;
    ctx->state[6] = 0x1f83d9abu; ctx->state[7] = 0x5be0cd19u;
}

static void sha256_update(sha256_ctx_t *ctx, const uint8_t *data, size_t len) {
    for (size_t i = 0; i < len; i++) {
        ctx->data[ctx->datalen++] = data[i];
        if (ctx->datalen == 64) {
            sha256_transform(ctx, ctx->data);
            ctx->bitlen += 512u;
            ctx->datalen = 0;
        }
    }
}

static void sha256_final(sha256_ctx_t *ctx, uint8_t hash[32]) {
    size_t i = ctx->datalen;
    if (ctx->datalen < 56) {
        ctx->data[i++] = 0x80u;
        while (i < 56) ctx->data[i++] = 0x00u;
    } else {
        ctx->data[i++] = 0x80u;
        while (i < 64) ctx->data[i++] = 0x00u;
        sha256_transform(ctx, ctx->data);
        memset(ctx->data, 0, 56);
    }
    ctx->bitlen += (uint64_t)ctx->datalen * 8u;
    for (int j = 0; j < 8; j++) {
        ctx->data[63 - j] = (uint8_t)((ctx->bitlen >> (j * 8)) & 0xffu);
    }
    sha256_transform(ctx, ctx->data);
    for (size_t j = 0; j < 8; j++) {
        hash[j * 4 + 0] = (uint8_t)((ctx->state[j] >> 24) & 0xffu);
        hash[j * 4 + 1] = (uint8_t)((ctx->state[j] >> 16) & 0xffu);
        hash[j * 4 + 2] = (uint8_t)((ctx->state[j] >> 8) & 0xffu);
        hash[j * 4 + 3] = (uint8_t)(ctx->state[j] & 0xffu);
    }
}

static void sha256_bytes(const uint8_t *data, size_t len, uint8_t out[32]) {
    sha256_ctx_t ctx;
    sha256_init(&ctx);
    sha256_update(&ctx, data, len);
    sha256_final(&ctx, out);
}

static void format_hex(const uint8_t *bytes, size_t len, char *out) {
    static const char hex[] = "0123456789abcdef";
    for (size_t i = 0; i < len; i++) {
        out[i * 2] = hex[(bytes[i] >> 4) & 0x0fu];
        out[i * 2 + 1] = hex[bytes[i] & 0x0fu];
    }
    out[len * 2] = '\0';
}

/* -------------------------------------------------------------------------
 * Low-31-bit POSIX mmap arena (safe round-trip through i32 wire pointers)
 * ------------------------------------------------------------------------- */

typedef struct {
    uint8_t *base;
    size_t size;
    stoch_state_rec_t *state_rec;
    stoch_regime_out_t *regime_out;
    stoch_verdict_out_t *verdict_out;
    stoch_diagnosis_out_t *diagnosis_out;
    uint8_t *digest;
    stoch_step_triple_t *triples;
} arena_t;

static int arena_init(arena_t *arena) {
    size_t triples_bytes = (size_t)STOCH_MAX_STEPS * sizeof(stoch_step_triple_t);
    size_t total = (size_t)STOCH_ARENA_HEADER_BYTES + triples_bytes + 4096u;
    void *mem = MAP_FAILED;

#ifdef MAP_32BIT
    mem = mmap(NULL, total, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_32BIT, -1, 0);
    if (mem != MAP_FAILED) {
        uintptr_t addr = (uintptr_t)mem;
        if (addr == 0 || addr + total > UINT64_C(0x7fffffff)) {
            munmap(mem, total);
            mem = MAP_FAILED;
        }
    }
#endif

    if (mem == MAP_FAILED) {
        for (uintptr_t hint = 0x10000000u; hint <= 0x60000000u; hint += 0x01000000u) {
            void *cand = mmap((void *)hint, total, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
            if (cand == MAP_FAILED) continue;
            uintptr_t addr = (uintptr_t)cand;
            if (addr > 0 && addr + total <= UINT64_C(0x7fffffff)) {
                mem = cand;
                break;
            }
            munmap(cand, total);
        }
    }

    if (mem == MAP_FAILED) {
        fprintf(stderr, "fatal: cannot allocate low-31-bit arena\n");
        return -1;
    }

    uintptr_t base_addr = (uintptr_t)mem;
    if ((base_addr & 7u) != 0) {
        munmap(mem, total);
        fprintf(stderr, "fatal: arena base is not 8-aligned\n");
        return -1;
    }

    memset(mem, 0, total);
    arena->base = (uint8_t *)mem;
    arena->size = total;
    arena->state_rec = (stoch_state_rec_t *)(arena->base + 0);
    arena->regime_out = (stoch_regime_out_t *)(arena->base + STOCH_STATE_REC_BYTES);
    arena->verdict_out = (stoch_verdict_out_t *)(arena->base + STOCH_STATE_REC_BYTES + STOCH_REGIME_OUT_BYTES);
    arena->diagnosis_out = (stoch_diagnosis_out_t *)(arena->base + STOCH_STATE_REC_BYTES +
                                                     STOCH_REGIME_OUT_BYTES + STOCH_VERDICT_OUT_BYTES);
    arena->digest = arena->base + STOCH_STATE_REC_BYTES + STOCH_REGIME_OUT_BYTES +
                    STOCH_VERDICT_OUT_BYTES + STOCH_DIAGNOSIS_OUT_BYTES;
    arena->triples = (stoch_step_triple_t *)(arena->base + STOCH_ARENA_HEADER_BYTES);
    return 0;
}

static void arena_free(arena_t *arena) {
    if (arena->base != NULL && arena->size > 0) {
        munmap(arena->base, arena->size);
    }
    memset(arena, 0, sizeof(*arena));
}

static bool arena_in_bounds(const arena_t *arena, const void *ptr, size_t len) {
    if (arena->base == NULL || ptr == NULL) return false;
    uintptr_t start = (uintptr_t)arena->base;
    uintptr_t end = start + arena->size;
    uintptr_t p = (uintptr_t)ptr;
    return p >= start && len <= (size_t)(end - p);
}

static int32_t arena_ptr_i32(const arena_t *arena, const void *ptr, size_t len) {
    if (!arena_in_bounds(arena, ptr, len)) {
        fprintf(stderr, "fatal: pointer out of arena bounds\n");
        exit(2);
    }
    uintptr_t addr = (uintptr_t)ptr;
    if (addr == 0 || addr + len > UINT64_C(0x7fffffff)) {
        fprintf(stderr, "fatal: pointer exceeds positive i32 address range\n");
        exit(2);
    }
    return (int32_t)addr;
}

/* -------------------------------------------------------------------------
 * POSIX dlopen symbol table
 * ------------------------------------------------------------------------- */

static const char *const REQUIRED_SYMBOLS[] = {
    "abi_version",
    "vectors_hash",
    "step",
    "step_bilateral",
    "accept",
    "accept_sentence",
    "diagnose",
};

static int load_symbol(void *handle, const char *name, void *dst_fn_ptr) {
    dlerror();
    void *sym = dlsym(handle, name);
    const char *err = dlerror();
    if (err != NULL || sym == NULL) {
        fprintf(stderr, "fatal: missing symbol %s (%s)\n", name, err ? err : "null");
        return -1;
    }
    memcpy(dst_fn_ptr, &sym, sizeof(sym));
    return 0;
}

static int load_abi(const char *so_path, stoch_abi_syms_t *syms) {
    memset(syms, 0, sizeof(*syms));
    void *handle = dlopen(so_path, RTLD_NOW | RTLD_LOCAL);
    if (handle == NULL) {
        fprintf(stderr, "fatal: dlopen(%s) failed: %s\n", so_path, dlerror());
        return -1;
    }
    syms->dl_handle = handle;

    void *dests[7] = {
        &syms->abi_version,
        &syms->vectors_hash,
        &syms->step,
        &syms->step_bilateral,
        &syms->accept,
        &syms->accept_sentence,
        &syms->diagnose,
    };
    size_t n_syms = sizeof(REQUIRED_SYMBOLS) / sizeof(REQUIRED_SYMBOLS[0]);
    for (size_t i = 0; i < n_syms; i++) {
        if (i >= 7 || load_symbol(handle, REQUIRED_SYMBOLS[i], dests[i]) != 0) {
            dlclose(handle);
            syms->dl_handle = NULL;
            return -1;
        }
    }

    int64_t ver = syms->abi_version();
    if (ver != STOCH_ABI_VERSION) {
        fprintf(stderr, "fatal: ABI version mismatch: module %" PRId64 ", consumer %" PRId64 "\n",
                ver, STOCH_ABI_VERSION);
        dlclose(handle);
        syms->dl_handle = NULL;
        return -1;
    }
    return 0;
}

static void close_abi(stoch_abi_syms_t *syms) {
    if (syms->dl_handle != NULL) {
        dlclose(syms->dl_handle);
        syms->dl_handle = NULL;
    }
}

/* -------------------------------------------------------------------------
 * File I/O and fixture parser (crates/stoch-core/vectors.kv, 37 columns)
 * ------------------------------------------------------------------------- */

enum {
    FN_STEP = 0,
    FN_ACCEPT = 1,
    FN_DIAGNOSE = 2,
    FN_SEAL = 3
};

#define DEFAULT_N_EFF            INT64_C(1000)
#define DEFAULT_DEFECT           INT64_C(0)
#define DEFAULT_ACCEPT_THRESHOLD INT64_C(100000)
#define DEFAULT_BAND_WIDTH       INT64_C(50000)
#define DEFAULT_BUDGET_LIMIT     INT64_C(1000)
#define DEFAULT_BUDGET_ELAPSED   INT64_C(10)
#define ABSENT_MARKER            INT64_C(-1)

typedef enum {
    COL_FN = 0,
    COL_TAPE,
    COL_INSTRUMENT,
    COL_MISSING_SLOT,
    COL_TTS,
    COL_TTR,
    COL_L,
    COL_U,
    COL_C,
    COL_R,
    COL_REVERSIBLE,
    COL_GOV_CORRUPT,
    COL_VITAL_FLOOR,
    COL_GOV_FLOOR,
    COL_EPI,
    COL_VITAL,
    COL_GOV,
    COL_SITE,
    COL_PROPOSITION,
    COL_STEP_INDEX,
    COL_M_EPI,
    COL_M_VITAL,
    COL_M_GOV,
    COL_ABSORBED,
    COL_LETHAL_OMISSION,
    COL_REOPEN_SEALED,
    COL_BASIN_UNVERIFIED,
    COL_BASIN,
    COL_EXPECT_VARIANT,
    COL_EXPECT_CAUSE,
    COL_EXPECT_CONSTRAINT,
    COL_EXPECT_FRACTION,
    COL_EXPECT_VERDICT,
    COL_EXPECT_BINDING_AXIS,
    COL_EXPECT_REASON,
    COL_EXPECT_ERROR,
    COL_COUNT
} col_t;

static const char *const COL_NAMES[COL_COUNT] = {
    "fn", "tape", "instrument", "missing_slot", "tts", "ttr", "l", "u", "c", "r",
    "reversible", "gov_corrupt", "vital_floor", "gov_floor", "epi", "vital", "gov",
    "site", "proposition", "step_index", "m_epi", "m_vital", "m_gov", "absorbed",
    "lethal_omission", "reopen_sealed", "basin_unverified", "basin",
    "expect_variant", "expect_cause", "expect_constraint", "expect_fraction",
    "expect_verdict", "expect_binding_axis", "expect_reason", "expect_error",
};

typedef struct {
    char id[32];
    int64_t val[COL_COUNT];
} kv_row_t;

static uint8_t *read_entire_file(const char *path, size_t *out_len) {
    FILE *fp = fopen(path, "rb");
    if (!fp) {
        fprintf(stderr, "fatal: cannot open %s: %s\n", path, strerror(errno));
        return NULL;
    }
    if (fseek(fp, 0, SEEK_END) != 0) {
        fclose(fp);
        return NULL;
    }
    long sz = ftell(fp);
    if (sz < 0) {
        fclose(fp);
        return NULL;
    }
    rewind(fp);
    uint8_t *buf = malloc((size_t)sz + 1u);
    if (!buf) {
        fclose(fp);
        return NULL;
    }
    size_t n = fread(buf, 1, (size_t)sz, fp);
    fclose(fp);
    if (n != (size_t)sz) {
        free(buf);
        return NULL;
    }
    buf[n] = '\0';
    *out_len = n;
    return buf;
}

static int parse_i64_strict(const char *s, int64_t *out) {
    if (*s == '\0') return -1;
    char *end = NULL;
    errno = 0;
    long long v = strtoll(s, &end, 10);
    if (errno != 0 || end == s || *end != '\0') return -1;
    *out = (int64_t)v;
    return 0;
}

static int parse_vectors(const char *text, kv_row_t *rows, size_t max_rows, size_t *out_count) {
    char *copy = malloc(strlen(text) + 1u);
    if (!copy) return -1;
    strcpy(copy, text);

    size_t count = 0;
    char *save_line = NULL;
    for (char *line = strtok_r(copy, "\r\n", &save_line);
         line != NULL;
         line = strtok_r(NULL, "\r\n", &save_line)) {
        while (*line == ' ' || *line == '\t') line++;
        if (*line == '\0' || *line == '#') continue;
        if (count >= max_rows) {
            free(copy);
            return -1;
        }
        kv_row_t *row = &rows[count];
        row->id[0] = '\0';
        for (size_t c = 0; c < COL_COUNT; c++) {
            row->val[c] = ABSENT_MARKER;
        }

        char *save_tok = NULL;
        for (char *tok = strtok_r(line, " \t", &save_tok);
             tok != NULL;
             tok = strtok_r(NULL, " \t", &save_tok)) {
            char *eq = strchr(tok, '=');
            if (!eq) {
                free(copy);
                return -1;
            }
            *eq = '\0';
            const char *key = tok;
            const char *val = eq + 1;
            if (strcmp(key, "id") == 0) {
                if (strlen(val) == 0 || strlen(val) >= sizeof(row->id)) {
                    free(copy);
                    return -1;
                }
                strcpy(row->id, val);
                continue;
            }
            int col_idx = -1;
            for (int c = 0; c < COL_COUNT; c++) {
                if (strcmp(key, COL_NAMES[c]) == 0) {
                    col_idx = c;
                    break;
                }
            }
            if (col_idx < 0 || parse_i64_strict(val, &row->val[col_idx]) != 0) {
                free(copy);
                return -1;
            }
        }
        if (row->id[0] == '\0') {
            free(copy);
            return -1;
        }
        count++;
    }

    free(copy);
    *out_count = count;
    return 0;
}

/* -------------------------------------------------------------------------
 * Canonical row mapping & line comparison (mirrors consumers/node/run.mjs)
 * ------------------------------------------------------------------------- */

static stoch_state_rec_t make_base_state(void) {
    stoch_state_rec_t rec;
    memset(&rec, 0, sizeof(rec));
    rec.n_eff = DEFAULT_N_EFF;
    rec.defect = DEFAULT_DEFECT;
    rec.reversible = 1;
    rec.tape = 1;
    rec.accept_threshold = DEFAULT_ACCEPT_THRESHOLD;
    rec.band_width = DEFAULT_BAND_WIDTH;
    for (size_t i = 0; i < 7; i++) {
        rec.guard[i] = INT64_C(500000);
    }
    rec.budget = DEFAULT_BUDGET_LIMIT;
    rec.elapsed = DEFAULT_BUDGET_ELAPSED;
    rec.step_index = -1;
    return rec;
}

static void state_from_row(const kv_row_t *row, stoch_state_rec_t *out) {
    *out = make_base_state();
    int64_t fn = row->val[COL_FN];
    int32_t instrument = (row->val[COL_INSTRUMENT] == 1) ? 1 : 0;
    out->instrument = instrument;
    out->missing_slot = (instrument == 1) ? (int32_t)row->val[COL_MISSING_SLOT] : 0;
    out->l = row->val[COL_L];
    out->u = row->val[COL_U];
    out->c = row->val[COL_C];
    int64_t r_val = row->val[COL_R];
    out->r = (fn == FN_ACCEPT || fn == FN_STEP) ? (r_val > 0 ? r_val : 0) : r_val;
    out->tts = row->val[COL_TTS];
    out->ttr_eff = row->val[COL_TTR];
    out->reversible = (row->val[COL_REVERSIBLE] == 1) ? 1 : 0;
    out->gov_corrupt = (row->val[COL_GOV_CORRUPT] == 1) ? 1 : 0;
    out->vital_floor = (row->val[COL_VITAL_FLOOR] == 1) ? 1 : 0;
    out->gov_floor = (row->val[COL_GOV_FLOOR] == 1) ? 1 : 0;
    out->tape = (row->val[COL_TAPE] == 0) ? 0 : 1;
    out->site = (row->val[COL_SITE] > 0) ? (int32_t)row->val[COL_SITE] : 0;
    out->proposition = (row->val[COL_PROPOSITION] > 0) ? (int32_t)row->val[COL_PROPOSITION] : 0;
    out->step_index = (int32_t)row->val[COL_STEP_INDEX];
    out->lethal_omission = (row->val[COL_LETHAL_OMISSION] == 1) ? 1 : 0;
    out->reopen_sealed = (row->val[COL_REOPEN_SEALED] == 1) ? 1 : 0;
    out->basin_unverified = (row->val[COL_BASIN_UNVERIFIED] == 1) ? 1 : 0;

    if (fn == FN_ACCEPT) {
        for (size_t i = 0; i < 7; i++) out->guard[i] = STOCH_SCORE_MISSING;
        if (row->val[COL_EPI] >= 1) {
            out->guard[0] = (row->val[COL_M_EPI] < 0) ? -1 : row->val[COL_M_EPI];
        }
        if (row->val[COL_VITAL] >= 1) {
            out->guard[3] = (row->val[COL_M_VITAL] < 0) ? -1 : row->val[COL_M_VITAL];
        }
        if (row->val[COL_GOV] >= 1) {
            out->guard[5] = (row->val[COL_M_GOV] < 0) ? -1 : row->val[COL_M_GOV];
        }
    } else {
        int64_t fill = (fn == FN_SEAL) ? INT64_C(500000) : (row->val[COL_M_EPI] > 0 ? row->val[COL_M_EPI] : 0);
        for (size_t i = 0; i < 7; i++) out->guard[i] = fill;
    }
}

static const char *inexpressible_reason(const kv_row_t *row, char *buf, size_t cap) {
    if (row->val[COL_FN] != FN_ACCEPT) return NULL;
    struct {
        const char *name;
        col_t count_col;
        col_t margin_col;
    } axes[3] = {
        { "epistemic", COL_EPI, COL_M_EPI },
        { "vital", COL_VITAL, COL_M_VITAL },
        { "governance", COL_GOV, COL_M_GOV },
    };
    for (size_t i = 0; i < 3; i++) {
        int64_t count = row->val[axes[i].count_col];
        int64_t margin = row->val[axes[i].margin_col];
        if (count > 1) {
            snprintf(buf, cap, "%s count %" PRId64 " > 1 is not derivable from seven readings",
                     axes[i].name, count);
            return buf;
        }
        if (count == 1 && margin < 0) {
            snprintf(buf, cap, "%s count 1 with an absent reading", axes[i].name);
            return buf;
        }
        if (count == 0 && margin >= 0) {
            snprintf(buf, cap, "%s count 0 with a present reading", axes[i].name);
            return buf;
        }
    }
    return NULL;
}

static const char *fn_name(int64_t fn) {
    switch (fn) {
    case FN_STEP: return "step";
    case FN_ACCEPT: return "accept";
    case FN_DIAGNOSE: return "diagnose";
    case FN_SEAL: return "seal";
    default: return "unknown";
    }
}

static void fmt_dash_i64(int64_t v, bool present, char *buf, size_t cap) {
    if (!present || v < 0) snprintf(buf, cap, "-");
    else snprintf(buf, cap, "%" PRId64, v);
}

static void format_expected_line(const kv_row_t *row, char *buf, size_t cap) {
    int64_t fn = row->val[COL_FN];
    int64_t err = row->val[COL_EXPECT_ERROR];
    if (err != 0) {
        snprintf(buf, cap, "%s err=%" PRId64, fn_name(fn), err);
        return;
    }
    if (fn == FN_STEP) {
        int64_t variant = row->val[COL_EXPECT_VARIANT];
        char c_buf[32], k_buf[32], f_buf[32], m_buf[32];
        fmt_dash_i64(row->val[COL_EXPECT_CAUSE], true, c_buf, sizeof(c_buf));
        fmt_dash_i64(row->val[COL_EXPECT_CONSTRAINT], true, k_buf, sizeof(k_buf));
        fmt_dash_i64(row->val[COL_EXPECT_FRACTION], true, f_buf, sizeof(f_buf));
        fmt_dash_i64(row->val[COL_MISSING_SLOT], variant == 3, m_buf, sizeof(m_buf));
        snprintf(buf, cap, "step regime=%" PRId64 " cause=%s constraint=%s fraction=%s missing=%s",
                 variant, c_buf, k_buf, f_buf, m_buf);
        return;
    }
    if (fn == FN_ACCEPT) {
        int64_t verdict = row->val[COL_EXPECT_VERDICT];
        if (verdict == 0) {
            snprintf(buf, cap, "accept verdict=0");
        } else if (verdict == 1) {
            int64_t site = row->val[COL_SITE];
            int64_t margin = (site <= 3) ? row->val[COL_M_EPI]
                           : (site <= 5) ? row->val[COL_M_VITAL]
                                         : row->val[COL_M_GOV];
            snprintf(buf, cap, "accept verdict=1 site=%" PRId64 " margin=%" PRId64, site, margin);
        } else if (verdict == 2) {
            snprintf(buf, cap, "accept verdict=2 proposition=%" PRId64 " site=%" PRId64 " step=%" PRId64,
                     row->val[COL_PROPOSITION], row->val[COL_SITE], row->val[COL_STEP_INDEX]);
        } else {
            snprintf(buf, cap, "accept verdict=%" PRId64 " reason=%" PRId64,
                     verdict, row->val[COL_EXPECT_REASON]);
        }
        return;
    }
    if (fn == FN_DIAGNOSE) {
        bool absorbed = row->val[COL_ABSORBED] == 1;
        int64_t binding = row->val[COL_EXPECT_BINDING_AXIS];
        int64_t r = row->val[COL_R];
        char b_buf[32], e_buf[32], v_buf[32], g_buf[32], bs_buf[32];
        fmt_dash_i64(binding, binding > 0, b_buf, sizeof(b_buf));
        fmt_dash_i64(row->val[COL_EPI], true, e_buf, sizeof(e_buf));
        fmt_dash_i64(row->val[COL_VITAL], !absorbed, v_buf, sizeof(v_buf));
        fmt_dash_i64(row->val[COL_GOV], true, g_buf, sizeof(g_buf));
        fmt_dash_i64(row->val[COL_BASIN], true, bs_buf, sizeof(bs_buf));
        snprintf(buf, cap,
                 "diagnose binding=%s absorbed=%d ruin=%s reserve=%" PRId64
                 " epi=%s vital=%s gov=%s basin=%s",
                 b_buf, absorbed ? 1 : 0, absorbed ? "0" : "-",
                 r > 0 ? r : INT64_C(0), e_buf, v_buf, g_buf, bs_buf);
        return;
    }
    if (fn == FN_SEAL) {
        snprintf(buf, cap, "seal sealed");
        return;
    }
    snprintf(buf, cap, "fn=%" PRId64, fn);
}

static int format_observed_line(
    const stoch_abi_syms_t *syms,
    const arena_t *arena,
    const kv_row_t *row,
    char *buf,
    size_t cap
) {
    int64_t fn = row->val[COL_FN];
    if (fn == FN_STEP || fn == FN_SEAL) {
        state_from_row(row, arena->state_rec);
        int32_t tag = syms->step(
            arena_ptr_i32(arena, arena->state_rec, sizeof(stoch_state_rec_t)),
            arena_ptr_i32(arena, arena->regime_out, sizeof(stoch_regime_out_t))
        );
        if (tag < 0) {
            snprintf(buf, cap, "%s err=%d", fn_name(fn), tag);
            return 0;
        }
        stoch_regime_t reg;
        int32_t dec = stoch_decode_regime(tag, arena->regime_out, &reg);
        if (dec < 0) return -1;
        if (fn == FN_SEAL) {
            snprintf(buf, cap, "seal sealed");
            return 0;
        }
        char c_buf[32], k_buf[32], f_buf[32], m_buf[32];
        fmt_dash_i64(reg.cause, reg.has_cause, c_buf, sizeof(c_buf));
        fmt_dash_i64(reg.constraint, reg.has_constraint, k_buf, sizeof(k_buf));
        fmt_dash_i64(reg.fraction, reg.has_fraction, f_buf, sizeof(f_buf));
        fmt_dash_i64(reg.missing, reg.has_missing, m_buf, sizeof(m_buf));
        snprintf(buf, cap, "step regime=%d cause=%s constraint=%s fraction=%s missing=%s",
                 reg.tag, c_buf, k_buf, f_buf, m_buf);
        return 0;
    }
    if (fn == FN_ACCEPT) {
        state_from_row(row, arena->state_rec);
        int32_t tag = syms->accept(
            arena_ptr_i32(arena, arena->state_rec, sizeof(stoch_state_rec_t)),
            arena_ptr_i32(arena, arena->verdict_out, sizeof(stoch_verdict_out_t))
        );
        if (tag < 0) {
            snprintf(buf, cap, "accept err=%d", tag);
            return 0;
        }
        stoch_verdict_t v;
        int32_t dec = stoch_decode_verdict(tag, arena->verdict_out, &v);
        if (dec < 0) return -1;
        if (v.tag == STOCH_VERDICT_INTERIOR) {
            snprintf(buf, cap, "accept verdict=0");
        } else if (v.tag == STOCH_VERDICT_BOUNDARY) {
            snprintf(buf, cap, "accept verdict=1 site=%d margin=%" PRId64, v.site, v.margin);
        } else if (v.tag == STOCH_VERDICT_COLLAPSE) {
            snprintf(buf, cap, "accept verdict=2 proposition=%d site=%d step=%" PRId64,
                     v.proposition, v.site, v.at_step);
        } else {
            snprintf(buf, cap, "accept verdict=%d reason=%d", v.tag, v.reason);
        }
        return 0;
    }
    if (fn == FN_DIAGNOSE) {
        int32_t absorbed = (row->val[COL_ABSORBED] == 1) ? 1 : 0;
        int64_t r_val = row->val[COL_R];
        arena->triples[0] = (stoch_step_triple_t){
            .s_epi = (row->val[COL_EPI] < 0) ? STOCH_SCORE_MISSING : row->val[COL_EPI],
            .s_vital = (row->val[COL_VITAL] < 0) ? STOCH_SCORE_MISSING : row->val[COL_VITAL],
            .s_gov = (row->val[COL_GOV] < 0) ? STOCH_SCORE_MISSING : row->val[COL_GOV],
            .theta_basin = (row->val[COL_BASIN] < 0) ? STOCH_SCORE_MISSING : row->val[COL_BASIN],
            .absorbed = absorbed,
            .reserve = (r_val > 0) ? (int32_t)r_val : 0,
        };
        int32_t rc = syms->diagnose(
            arena_ptr_i32(arena, arena->triples, sizeof(stoch_step_triple_t)),
            1,
            arena_ptr_i32(arena, arena->diagnosis_out, sizeof(stoch_diagnosis_out_t))
        );
        if (rc < 0) {
            snprintf(buf, cap, "diagnose err=%d", rc);
            return 0;
        }
        const stoch_diagnosis_view_t *view = stoch_diagnosis_view_observe(arena->diagnosis_out);
        if (view == NULL) {
            snprintf(buf, cap, "diagnose err=oom");
            return -1;
        }
        int32_t b_axis = stoch_diagnosis_view_binding_axis(view);
        int32_t v_abs = stoch_diagnosis_view_absorbed(view);
        char b_buf[32], rn_buf[32], rv_buf[32], e_buf[32], v_buf[32], g_buf[32], bs_buf[32];
        fmt_dash_i64(b_axis, b_axis > 0, b_buf, sizeof(b_buf));
        fmt_dash_i64(stoch_diagnosis_view_ruin_step(view), true, rn_buf, sizeof(rn_buf));
        fmt_dash_i64(stoch_diagnosis_view_terminal_reserve(view), true, rv_buf, sizeof(rv_buf));
        fmt_dash_i64(stoch_diagnosis_view_s_epi(view), true, e_buf, sizeof(e_buf));
        fmt_dash_i64(stoch_diagnosis_view_s_vital(view), v_abs == 0, v_buf, sizeof(v_buf));
        fmt_dash_i64(stoch_diagnosis_view_s_gov(view), true, g_buf, sizeof(g_buf));
        fmt_dash_i64(stoch_diagnosis_view_theta_basin(view), true, bs_buf, sizeof(bs_buf));
        stoch_diagnosis_view_free(view);
        snprintf(buf, cap,
                 "diagnose binding=%s absorbed=%d ruin=%s reserve=%s epi=%s vital=%s gov=%s basin=%s",
                 b_buf, v_abs, rn_buf, rv_buf, e_buf, v_buf, g_buf, bs_buf);
        return 0;
    }
    return -1;
}

/* -------------------------------------------------------------------------
 * Self-checks: AxisMask, binding_set_within, E_CALLER_CONTRACT, D1..D14
 * ------------------------------------------------------------------------- */

#define CHECK(cond)                                                                         \
    do {                                                                                    \
        if (!(cond)) {                                                                      \
            fprintf(stderr, "CHECK FAILED (%s:%d): %s\n", __FILE__, __LINE__, #cond);       \
            return -1;                                                                      \
        }                                                                                   \
    } while (0)

static bool all_bytes_equal(const void *buf, size_t len, uint8_t val) {
    const uint8_t *p = (const uint8_t *)buf;
    for (size_t i = 0; i < len; i++) {
        if (p[i] != val) return false;
    }
    return true;
}

static const stoch_diagnosis_view_t *run_diagnose_view(
    const stoch_abi_syms_t *syms,
    const arena_t *arena,
    int32_t len
) {
    int32_t triples_ptr = len > 0
        ? arena_ptr_i32(arena, arena->triples, (size_t)len * sizeof(stoch_step_triple_t))
        : arena_ptr_i32(arena, arena->triples, sizeof(stoch_step_triple_t));
    int32_t out_ptr = arena_ptr_i32(arena, arena->diagnosis_out, sizeof(stoch_diagnosis_out_t));
    if (syms->diagnose(triples_ptr, len, out_ptr) != 0) {
        return NULL;
    }
    return stoch_diagnosis_view_observe(arena->diagnosis_out);
}

static int verify_axis_mask_and_binding(const stoch_abi_syms_t *syms, const arena_t *arena) {
    int rc = -1;
    const stoch_diagnosis_view_t *tied = NULL;
    const stoch_diagnosis_view_t *all_tied = NULL;
    const stoch_diagnosis_view_t *step0_abs = NULL;
    const stoch_diagnosis_view_t *delayed = NULL;
    const stoch_diagnosis_view_t *empty = NULL;
    const stoch_diagnosis_view_t *vital_b = NULL;
    const stoch_diagnosis_view_t *gov_b = NULL;
    stoch_axis_mask_t mask = stoch_axis_mask_empty();

#define CHECK_VIEW(cond)                                                                    \
    do {                                                                                    \
        if (!(cond)) {                                                                      \
            fprintf(stderr, "CHECK FAILED (%s:%d): %s\n", __FILE__, __LINE__, #cond);       \
            goto cleanup;                                                                   \
        }                                                                                   \
    } while (0)

    /* 1. Tied EPI + VITAL with GOV within 50_000 */
    arena->triples[0] = (stoch_step_triple_t){
        .s_epi = 400000, .s_vital = 400000, .s_gov = 450000,
        .theta_basin = 500000, .absorbed = 0, .reserve = 10,
    };
    tied = run_diagnose_view(syms, arena, 1);
    CHECK_VIEW(tied != NULL);
    CHECK_VIEW(stoch_diagnosis_view_binding_axis(tied) == STOCH_AXIS_EPI);
    stoch_axis_mask_t bm = stoch_diagnosis_view_binding_mask(tied);
    CHECK_VIEW(stoch_axis_mask_bits(bm) == (STOCH_AXIS_MASK_EPI | STOCH_AXIS_MASK_VITAL));
    CHECK_VIEW(stoch_axis_mask_is_tied(bm));
    CHECK_VIEW(stoch_axis_mask_count(bm) == 2);
    CHECK_VIEW(stoch_axis_mask_contains(bm, STOCH_AXIS_EPI));
    CHECK_VIEW(stoch_axis_mask_contains(bm, STOCH_AXIS_VITAL));
    CHECK_VIEW(!stoch_axis_mask_contains(bm, STOCH_AXIS_GOV));

    CHECK_VIEW(stoch_binding_set_within(tied, 0, &mask) == 0);
    CHECK_VIEW(stoch_axis_mask_bits(mask) == stoch_axis_mask_bits(bm));
    CHECK_VIEW(stoch_binding_set_within(tied, 49999, &mask) == 0);
    CHECK_VIEW(stoch_axis_mask_bits(mask) == (STOCH_AXIS_MASK_EPI | STOCH_AXIS_MASK_VITAL));
    CHECK_VIEW(stoch_binding_set_within(tied, 50000, &mask) == 0);
    CHECK_VIEW(stoch_axis_mask_bits(mask) == (STOCH_AXIS_MASK_EPI | STOCH_AXIS_MASK_VITAL | STOCH_AXIS_MASK_GOV));

    /* Invalid fwer_band bounds */
    CHECK_VIEW(stoch_binding_set_within(tied, -1, &mask) == STOCH_E_SCALE_OVERFLOW);
    CHECK_VIEW(stoch_binding_set_within(tied, STOCH_MAX_ABS + 1, &mask) == STOCH_E_SCALE_OVERFLOW);

    /* 2. All three axes tied */
    arena->triples[0] = (stoch_step_triple_t){
        .s_epi = 300000, .s_vital = 300000, .s_gov = 300000,
        .theta_basin = 500000, .absorbed = 0, .reserve = 10,
    };
    all_tied = run_diagnose_view(syms, arena, 1);
    CHECK_VIEW(all_tied != NULL);
    CHECK_VIEW(stoch_axis_mask_bits(stoch_diagnosis_view_binding_mask(all_tied)) == 7u);
    CHECK_VIEW(stoch_axis_mask_count(stoch_diagnosis_view_binding_mask(all_tied)) == 3u);

    /* 3. Step-0 absorption -> binding_axis = 0, empty mask */
    arena->triples[0] = (stoch_step_triple_t){
        .s_epi = 400000, .s_vital = -1, .s_gov = 600000,
        .theta_basin = -1, .absorbed = 1, .reserve = 0,
    };
    step0_abs = run_diagnose_view(syms, arena, 1);
    CHECK_VIEW(step0_abs != NULL);
    CHECK_VIEW(stoch_diagnosis_view_ruin_step(step0_abs) == 0);
    CHECK_VIEW(stoch_diagnosis_view_binding_axis(step0_abs) == STOCH_AXIS_NONE);
    CHECK_VIEW(stoch_axis_mask_is_empty(stoch_diagnosis_view_binding_mask(step0_abs)));
    CHECK_VIEW(stoch_binding_set_within(step0_abs, 100000, &mask) == 0);
    CHECK_VIEW(stoch_axis_mask_is_empty(mask));

    /* 4. Delayed absorption -> VITAL never marked even under MAX_ABS */
    arena->triples[0] = (stoch_step_triple_t){
        .s_epi = 400000, .s_vital = 200000, .s_gov = 450000,
        .theta_basin = 500000, .absorbed = 0, .reserve = 20,
    };
    arena->triples[1] = (stoch_step_triple_t){
        .s_epi = 400000, .s_vital = -1, .s_gov = 450000,
        .theta_basin = 500000, .absorbed = 1, .reserve = 0,
    };
    delayed = run_diagnose_view(syms, arena, 2);
    CHECK_VIEW(delayed != NULL);
    CHECK_VIEW(stoch_diagnosis_view_binding_axis(delayed) == STOCH_AXIS_EPI);
    CHECK_VIEW(stoch_axis_mask_bits(stoch_diagnosis_view_binding_mask(delayed)) == STOCH_AXIS_MASK_EPI);
    CHECK_VIEW(stoch_binding_set_within(delayed, 50000, &mask) == 0);
    CHECK_VIEW(stoch_axis_mask_bits(mask) == (STOCH_AXIS_MASK_EPI | STOCH_AXIS_MASK_GOV));
    CHECK_VIEW(stoch_binding_set_within(delayed, STOCH_MAX_ABS, &mask) == 0);
    CHECK_VIEW(!stoch_axis_mask_contains(mask, STOCH_AXIS_VITAL));

    /* 5. Empty trajectory */
    empty = run_diagnose_view(syms, arena, 0);
    CHECK_VIEW(empty != NULL);
    CHECK_VIEW(stoch_diagnosis_view_binding_axis(empty) == STOCH_AXIS_NONE);
    CHECK_VIEW(stoch_axis_mask_is_empty(stoch_diagnosis_view_binding_mask(empty)));
    CHECK_VIEW(stoch_binding_set_within(empty, 0, &mask) == 0);
    CHECK_VIEW(stoch_axis_mask_is_empty(mask));

    /* 6. Single-axis VITAL and GOV bindings (kept live simultaneously to prove handle isolation) */
    arena->triples[0] = (stoch_step_triple_t){
        .s_epi = 700000, .s_vital = 300000, .s_gov = 600000,
        .theta_basin = 500000, .absorbed = 0, .reserve = 10,
    };
    vital_b = run_diagnose_view(syms, arena, 1);
    CHECK_VIEW(vital_b != NULL);
    CHECK_VIEW(stoch_diagnosis_view_binding_axis(vital_b) == STOCH_AXIS_VITAL);
    CHECK_VIEW(stoch_axis_mask_bits(stoch_diagnosis_view_binding_mask(vital_b)) == STOCH_AXIS_MASK_VITAL);

    arena->triples[0] = (stoch_step_triple_t){
        .s_epi = 700000, .s_vital = 600000, .s_gov = 300000,
        .theta_basin = 500000, .absorbed = 0, .reserve = 10,
    };
    gov_b = run_diagnose_view(syms, arena, 1);
    CHECK_VIEW(gov_b != NULL);
    CHECK_VIEW(stoch_diagnosis_view_binding_axis(gov_b) == STOCH_AXIS_GOV);
    CHECK_VIEW(stoch_axis_mask_bits(stoch_diagnosis_view_binding_mask(gov_b)) == STOCH_AXIS_MASK_GOV);
    CHECK_VIEW(stoch_diagnosis_view_binding_axis(vital_b) == STOCH_AXIS_VITAL);
    CHECK_VIEW(stoch_axis_mask_bits(stoch_diagnosis_view_binding_mask(vital_b)) == STOCH_AXIS_MASK_VITAL);

    rc = 0;
#undef CHECK_VIEW
cleanup:
    stoch_diagnosis_view_free(tied);
    stoch_diagnosis_view_free(all_tied);
    stoch_diagnosis_view_free(step0_abs);
    stoch_diagnosis_view_free(delayed);
    stoch_diagnosis_view_free(empty);
    stoch_diagnosis_view_free(vital_b);
    stoch_diagnosis_view_free(gov_b);
    return rc;
}

static int verify_caller_contract_and_d1_d14(
    const stoch_abi_syms_t *syms,
    const arena_t *arena,
    const uint8_t disk_digest[32]
) {
    int32_t rec_ptr = arena_ptr_i32(arena, arena->state_rec, sizeof(stoch_state_rec_t));
    int32_t reg_ptr = arena_ptr_i32(arena, arena->regime_out, sizeof(stoch_regime_out_t));
    int32_t ver_ptr = arena_ptr_i32(arena, arena->verdict_out, sizeof(stoch_verdict_out_t));
    int32_t tri_ptr = arena_ptr_i32(arena, arena->triples, sizeof(stoch_step_triple_t));
    int32_t dia_ptr = arena_ptr_i32(arena, arena->diagnosis_out, sizeof(stoch_diagnosis_out_t));

    /* D1: 64-bit integer precision end-to-end */
    CHECK(syms->abi_version() == STOCH_ABI_VERSION);
    *arena->state_rec = make_base_state();
    arena->state_rec->l = 0;
    arena->state_rec->u = 1000000000;
    arena->state_rec->c = 1;
    arena->state_rec->tts = 20;
    arena->state_rec->ttr_eff = 10;
    CHECK(syms->step(rec_ptr, reg_ptr) == STOCH_REGIME_REVERSIBLE_FRACTIONAL_PROBE);
    stoch_regime_t reg;
    CHECK(stoch_decode_regime(1, arena->regime_out, &reg) == 0);
    CHECK(reg.has_fraction && reg.fraction == INT64_C(999999));

    /* D2: probe fraction comes verbatim from module (714285, not modified) */
    *arena->state_rec = make_base_state();
    arena->state_rec->l = 0;
    arena->state_rec->u = 1400;
    arena->state_rec->c = 400;
    arena->state_rec->tts = 20;
    arena->state_rec->ttr_eff = 10;
    int32_t d2_tag = syms->step(rec_ptr, reg_ptr);
    CHECK(d2_tag == STOCH_REGIME_REVERSIBLE_FRACTIONAL_PROBE);
    CHECK(stoch_decode_regime(d2_tag, arena->regime_out, &reg) == 0);
    CHECK(reg.fraction == INT64_C(714285));

    /* D3: little-endian 64-bit record layout */
    *arena->state_rec = make_base_state();
    arena->state_rec->l = 1;
    arena->state_rec->u = 3;
    arena->state_rec->c = 2;
    arena->state_rec->tts = 20;
    arena->state_rec->ttr_eff = 10;
    CHECK(syms->step(rec_ptr, reg_ptr) == STOCH_REGIME_REVERSIBLE_FRACTIONAL_PROBE);
    CHECK(arena->regime_out->payload_0 == INT64_C(500000));
    /* Byte-swapped 1 and 3 (2**56 and 3 * 2**56) fail scale check with -5 */
    arena->state_rec->l = INT64_C(72057594037927936);
    arena->state_rec->u = INT64_C(216172782113783808);
    CHECK(syms->step(rec_ptr, reg_ptr) == STOCH_E_SCALE_OVERFLOW);

    /* D4: -1 is Missing sentinel and never coerced to 0 */
    *arena->state_rec = make_base_state();
    arena->state_rec->l = 200;
    arena->state_rec->u = 400;
    arena->state_rec->c = 120;
    arena->state_rec->tts = 20;
    arena->state_rec->ttr_eff = 10;
    for (size_t i = 0; i < 7; i++) arena->state_rec->guard[i] = STOCH_SCORE_MISSING;
    CHECK(syms->accept(rec_ptr, ver_ptr) == STOCH_VERDICT_UNPARSABLE);

    arena->triples[0] = (stoch_step_triple_t){
        .s_epi = 500000, .s_vital = STOCH_SCORE_MISSING, .s_gov = 600000,
        .theta_basin = 250000, .absorbed = 0, .reserve = 0,
    };
    const stoch_diagnosis_view_t *d4_view = run_diagnose_view(syms, arena, 1);
    CHECK(d4_view != NULL);
    int64_t d4_vital = stoch_diagnosis_view_s_vital(d4_view);
    int64_t d4_basin = stoch_diagnosis_view_theta_basin(d4_view);
    stoch_diagnosis_view_free(d4_view);
    CHECK(d4_vital == STOCH_SCORE_MISSING);
    CHECK(d4_vital != 0);
    CHECK(d4_basin == INT64_C(250000));

    /* D5: tag outside 0..=5 is refused */
    memset(arena->regime_out, 0, sizeof(*arena->regime_out));
    CHECK(stoch_decode_regime(6, arena->regime_out, &reg) == STOCH_E_UNKNOWN_TAG);
    CHECK(stoch_decode_regime(-1, arena->regime_out, &reg) == -1);

    /* D6: MAX_STEPS=1024 trajectory succeeds, MAX_STEPS+1 is refused with -14 */
    CHECK(arena_in_bounds(arena, arena->triples, STOCH_MAX_STEPS * sizeof(stoch_step_triple_t)));
    for (size_t i = 0; i < STOCH_MAX_STEPS; i++) {
        arena->triples[i] = (stoch_step_triple_t){
            .s_epi = 500000, .s_vital = 600000, .s_gov = 700000,
            .theta_basin = 800000, .absorbed = 0, .reserve = 10,
        };
    }
    const stoch_diagnosis_view_t *d6_view = run_diagnose_view(syms, arena, STOCH_MAX_STEPS);
    CHECK(d6_view != NULL);
    int32_t d6_axis = stoch_diagnosis_view_binding_axis(d6_view);
    stoch_diagnosis_view_free(d6_view);
    CHECK(d6_axis == STOCH_AXIS_EPI);
    CHECK(syms->diagnose(tri_ptr, STOCH_MAX_STEPS + 1, dia_ptr) == STOCH_E_CALLER_CONTRACT);

    /* D7: null and misaligned pointers return E_CALLER_CONTRACT (-14) and leave output untouched */
    memset(arena->regime_out, 0xA5, sizeof(*arena->regime_out));
    memset(arena->verdict_out, 0xA5, sizeof(*arena->verdict_out));
    memset(arena->diagnosis_out, 0xA5, sizeof(*arena->diagnosis_out));
    memset(arena->digest, 0xA5, STOCH_DIGEST_BYTES);

    CHECK(syms->vectors_hash(0) == STOCH_E_CALLER_CONTRACT);
    CHECK(all_bytes_equal(arena->digest, STOCH_DIGEST_BYTES, 0xA5));

    CHECK(syms->step(0, reg_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->step(rec_ptr, 0) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->step(rec_ptr + 1, reg_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->step(rec_ptr, reg_ptr + 4) == STOCH_E_CALLER_CONTRACT);
    CHECK(all_bytes_equal(arena->regime_out, sizeof(*arena->regime_out), 0xA5));

    CHECK(syms->accept(0, ver_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->accept(rec_ptr, 0) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->accept(rec_ptr + 1, ver_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->accept(rec_ptr, ver_ptr + 4) == STOCH_E_CALLER_CONTRACT);
    CHECK(all_bytes_equal(arena->verdict_out, sizeof(*arena->verdict_out), 0xA5));

    CHECK(syms->diagnose(0, 1, dia_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->diagnose(tri_ptr, 0, 0) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->diagnose(tri_ptr, -1, dia_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->diagnose(tri_ptr + 4, 1, dia_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->diagnose(tri_ptr, 1, dia_ptr + 1) == STOCH_E_CALLER_CONTRACT);
    CHECK(all_bytes_equal(arena->diagnosis_out, sizeof(*arena->diagnosis_out), 0xA5));

    /* D8: negative return codes are refusals; Ch. 41 boundaries answer valid tags */
    *arena->state_rec = make_base_state();
    arena->state_rec->l = 5; arena->state_rec->u = 10; arena->state_rec->c = 5;
    arena->state_rec->tts = 20; arena->state_rec->ttr_eff = 10;
    CHECK(syms->step(rec_ptr, reg_ptr) == STOCH_REGIME_BUFFERED_ACTION);

    arena->state_rec->l = 1; arena->state_rec->u = 5; arena->state_rec->c = 5;
    CHECK(syms->step(rec_ptr, reg_ptr) == STOCH_REGIME_NO_ACTION);

    arena->state_rec->l = 10; arena->state_rec->u = 5; arena->state_rec->c = 5;
    int32_t d8_err = syms->step(rec_ptr, reg_ptr);
    CHECK(d8_err == -2);
    CHECK(stoch_decode_regime(d8_err, arena->regime_out, &reg) == -2);

    /* D9: survival latency & channel corruption pre-empt quarantine */
    *arena->state_rec = make_base_state();
    arena->state_rec->l = 200; arena->state_rec->u = 400; arena->state_rec->c = 120;
    arena->state_rec->instrument = 1; arena->state_rec->missing_slot = 3;
    arena->state_rec->tts = 11; arena->state_rec->ttr_eff = 10;
    CHECK(syms->step(rec_ptr, reg_ptr) == STOCH_REGIME_QUARANTINE);
    CHECK(arena->regime_out->payload_1 == 3);

    arena->state_rec->tts = 5;
    CHECK(syms->step(rec_ptr, reg_ptr) == STOCH_REGIME_ALGEDONIC_HALT);
    CHECK(arena->regime_out->payload_1 == 0);

    /* D10: half-open acceptance band [threshold, threshold + band_width) */
    *arena->state_rec = make_base_state();
    arena->state_rec->l = 200; arena->state_rec->u = 400; arena->state_rec->c = 120;
    arena->state_rec->tts = 20; arena->state_rec->ttr_eff = 10;
    arena->state_rec->site = 1;
    for (size_t i = 0; i < 7; i++) arena->state_rec->guard[i] = 150000;
    CHECK(syms->accept(rec_ptr, ver_ptr) == STOCH_VERDICT_INTERIOR);
    for (size_t i = 0; i < 7; i++) arena->state_rec->guard[i] = 149999;
    CHECK(syms->accept(rec_ptr, ver_ptr) == STOCH_VERDICT_BOUNDARY);
    CHECK(arena->verdict_out->site == 1);
    CHECK(arena->verdict_out->margin == INT64_C(149999));

    /* D11 + D12: 7 closed exports loaded and SHA-256 fixture parity */
    CHECK(syms->abi_version != NULL && syms->vectors_hash != NULL &&
          syms->step != NULL && syms->step_bilateral != NULL &&
          syms->accept != NULL && syms->accept_sentence != NULL &&
          syms->diagnose != NULL);
    int32_t dig_ptr = arena_ptr_i32(arena, arena->digest, STOCH_DIGEST_BYTES);
    CHECK(syms->vectors_hash(dig_ptr) == 0);
    CHECK(memcmp(arena->digest, disk_digest, STOCH_DIGEST_BYTES) == 0);

    /* D13: ActionSet derived locally */
    const int32_t expected_actions[6] = {
        STOCH_ACTION_EXTERNAL,
        STOCH_ACTION_EXTERNAL,
        STOCH_ACTION_INWARD_ONLY,
        STOCH_ACTION_INWARD_ONLY,
        STOCH_ACTION_INWARD_ONLY,
        STOCH_ACTION_NONE,
    };
    for (int32_t t = 0; t < 6; t++) {
        CHECK(stoch_action_set(t) == expected_actions[t]);
    }
    CHECK(stoch_action_set(6) == STOCH_E_UNKNOWN_TAG);

    /* D14: unknown payloads refused */
    stoch_regime_out_t bad_reg = { .payload_0 = 0, .payload_1 = 2, .payload_2 = 0 };
    CHECK(stoch_decode_regime(STOCH_REGIME_INWARD_ACTION, &bad_reg, &reg) == STOCH_E_UNKNOWN_PAYLOAD);
    bad_reg.payload_1 = 0;
    CHECK(stoch_decode_regime(STOCH_REGIME_QUARANTINE, &bad_reg, &reg) == STOCH_E_UNKNOWN_PAYLOAD);
    bad_reg.payload_1 = 5;
    CHECK(stoch_decode_regime(STOCH_REGIME_ALGEDONIC_HALT, &bad_reg, &reg) == STOCH_E_UNKNOWN_PAYLOAD);

    stoch_verdict_out_t bad_ver = { .proposition = 1, .site = 1, .margin = 0, .at_step = 0, .reason = 0 };
    stoch_verdict_t ver_dec;
    CHECK(stoch_decode_verdict(STOCH_VERDICT_UNPARSABLE, &bad_ver, &ver_dec) == STOCH_E_UNKNOWN_PAYLOAD);
    bad_ver.reason = 1;
    CHECK(stoch_decode_verdict(STOCH_VERDICT_INTERIOR, &bad_ver, &ver_dec) == STOCH_E_UNKNOWN_PAYLOAD);

    /* ABI v2/v3 accept_sentence: empty skeleton, Pass 1 preemption, and E_CALLER_CONTRACT */
    CHECK(syms->accept_sentence(0, 0, ver_ptr) == STOCH_VERDICT_UNPARSABLE);
    CHECK(arena->verdict_out->reason == 1);
    stoch_state_rec_t *sent_recs = (stoch_state_rec_t *)(void *)arena->triples;
    int32_t sent_ptr = arena_ptr_i32(arena, sent_recs, 2 * sizeof(stoch_state_rec_t));
    sent_recs[0] = make_base_state();
    sent_recs[0].l = 200; sent_recs[0].u = 400; sent_recs[0].c = 120;
    sent_recs[0].tts = 20; sent_recs[0].ttr_eff = 10;
    sent_recs[0].site = 1; sent_recs[0].step_index = 0;
    for (size_t i = 0; i < 7; i++) sent_recs[0].guard[i] = 500000;
    sent_recs[0].guard[0] = 149999; /* Stage 4 Boundary on step 0 */
    sent_recs[1] = sent_recs[0];
    sent_recs[1].step_index = 1;
    sent_recs[1].guard[0] = STOCH_SCORE_MISSING;
    sent_recs[1].guard[1] = STOCH_SCORE_MISSING;
    sent_recs[1].guard[2] = STOCH_SCORE_MISSING; /* Stage 2 epistemic AxialCoverage on step 1 preempts */
    CHECK(syms->accept_sentence(sent_ptr, 2, ver_ptr) == STOCH_VERDICT_UNPARSABLE);
    CHECK(arena->verdict_out->reason == 2);
    CHECK(syms->accept_sentence(0, 1, ver_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->accept_sentence(sent_ptr + 1, 2, ver_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->accept_sentence(sent_ptr, -1, ver_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->accept_sentence(sent_ptr, 1, 0) == STOCH_E_CALLER_CONTRACT);

    return 0;
}

static int verify_initiative_and_bilateral(const stoch_abi_syms_t *syms, const arena_t *arena) {
    uint8_t *stride = (uint8_t *)(void *)arena->triples;
    stoch_state_rec_t *rec_a = (stoch_state_rec_t *)(void *)(stride + 0);
    stoch_state_rec_t *rec_b = (stoch_state_rec_t *)(void *)(stride + STOCH_STATE_REC_BYTES);
    stoch_bilateral_coupling_t *coupling =
        (stoch_bilateral_coupling_t *)(void *)(stride + 2u * STOCH_STATE_REC_BYTES);
    stoch_bilateral_out_t *out =
        (stoch_bilateral_out_t *)(void *)(stride + 2u * STOCH_STATE_REC_BYTES +
                                          STOCH_BILATERAL_COUPLING_BYTES);

    int32_t a_ptr = arena_ptr_i32(arena, rec_a, sizeof(*rec_a));
    int32_t b_ptr = arena_ptr_i32(arena, rec_b, sizeof(*rec_b));
    int32_t c_ptr = arena_ptr_i32(arena, coupling, sizeof(*coupling));
    int32_t o_ptr = arena_ptr_i32(arena, out, sizeof(*out));
    int32_t reg_ptr = arena_ptr_i32(arena, arena->regime_out, sizeof(*arena->regime_out));

    /* Initiative posture guards and caller-contract gates on StateRec (216..256) */
    *arena->state_rec = make_base_state();
    arena->state_rec->l = 400;
    arena->state_rec->u = 800;
    arena->state_rec->c = 200;
    arena->state_rec->tts = 11;
    arena->state_rec->ttr_eff = 10;
    arena->state_rec->initiative = 3; /* MetisIsolation */
    arena->state_rec->metis_firewall_breached = 0;
    arena->state_rec->commitment_unbonded = 0;
    CHECK(syms->step(arena_ptr_i32(arena, arena->state_rec, sizeof(*arena->state_rec)), reg_ptr) ==
          STOCH_REGIME_BUFFERED_ACTION);

    arena->state_rec->initiative = 0; /* unconditional metis_firewall_breached -> T3 */
    arena->state_rec->metis_firewall_breached = 1;
    CHECK(syms->step(arena_ptr_i32(arena, arena->state_rec, sizeof(*arena->state_rec)), reg_ptr) ==
          STOCH_REGIME_QUARANTINE);
    CHECK(arena->regime_out->payload_1 == 3);

    arena->state_rec->initiative = 3;
    CHECK(syms->step(arena_ptr_i32(arena, arena->state_rec, sizeof(*arena->state_rec)), reg_ptr) ==
          STOCH_REGIME_QUARANTINE);
    CHECK(arena->regime_out->payload_1 == 3);

    arena->state_rec->initiative = 4; /* CredibleCommitment */
    arena->state_rec->metis_firewall_breached = 0;
    arena->state_rec->commitment_unbonded = 0;
    CHECK(syms->step(arena_ptr_i32(arena, arena->state_rec, sizeof(*arena->state_rec)), reg_ptr) ==
          STOCH_REGIME_BUFFERED_ACTION);

    arena->state_rec->initiative = 0; /* unconditional commitment_unbonded -> T7 */
    arena->state_rec->commitment_unbonded = 1;
    CHECK(syms->step(arena_ptr_i32(arena, arena->state_rec, sizeof(*arena->state_rec)), reg_ptr) ==
          STOCH_REGIME_QUARANTINE);
    CHECK(arena->regime_out->payload_1 == 7);

    arena->state_rec->initiative = 4;
    CHECK(syms->step(arena_ptr_i32(arena, arena->state_rec, sizeof(*arena->state_rec)), reg_ptr) ==
          STOCH_REGIME_QUARANTINE);
    CHECK(arena->regime_out->payload_1 == 7);

    arena->state_rec->initiative = 5;
    CHECK(syms->step(arena_ptr_i32(arena, arena->state_rec, sizeof(*arena->state_rec)), reg_ptr) ==
          STOCH_E_CALLER_CONTRACT);
    arena->state_rec->initiative = -1;
    CHECK(syms->step(arena_ptr_i32(arena, arena->state_rec, sizeof(*arena->state_rec)), reg_ptr) ==
          STOCH_E_CALLER_CONTRACT);
    arena->state_rec->initiative = 0;
    arena->state_rec->metis_firewall_breached = 2;
    CHECK(syms->step(arena_ptr_i32(arena, arena->state_rec, sizeof(*arena->state_rec)), reg_ptr) ==
          STOCH_E_CALLER_CONTRACT);
    arena->state_rec->metis_firewall_breached = 0;
    arena->state_rec->commitment_unbonded = 2;
    CHECK(syms->step(arena_ptr_i32(arena, arena->state_rec, sizeof(*arena->state_rec)), reg_ptr) ==
          STOCH_E_CALLER_CONTRACT);
    arena->state_rec->commitment_unbonded = 0;
    arena->state_rec->reserved1[27] = 1u;
    CHECK(syms->step(arena_ptr_i32(arena, arena->state_rec, sizeof(*arena->state_rec)), reg_ptr) ==
          STOCH_E_CALLER_CONTRACT);
    arena->state_rec->reserved1[27] = 0u;

    /* 1. Strict tempo advantage on reversible probe against halted counterpart B */
    stoch_bilateral_t bilat;
    *rec_a = make_base_state();
    rec_a->l = 0; rec_a->u = 1400; rec_a->c = 400; rec_a->tts = 11; rec_a->ttr_eff = 10;
    *rec_b = make_base_state();
    rec_b->l = 400; rec_b->u = 800; rec_b->c = 200; rec_b->tts = 5; rec_b->ttr_eff = 10;
    *coupling = (stoch_bilateral_coupling_t){
        .tau_loop_a = 9, .tau_loop_b = 10, .tau_dwell_a = 5,
        .basin_tol_b = 100, .basin_load_b = 10, .spillover_a_to_b = 10,
    };
    memset(out, 0xA5, sizeof(*out));
    int32_t btag = syms->step_bilateral(a_ptr, b_ptr, c_ptr, o_ptr);
    CHECK(btag == STOCH_REGIME_REVERSIBLE_FRACTIONAL_PROBE);
    CHECK(stoch_decode_bilateral_out(btag, out, &bilat) == 0);
    CHECK(bilat.regime_a.tag == STOCH_REGIME_REVERSIBLE_FRACTIONAL_PROBE);
    CHECK(bilat.regime_b.tag == STOCH_REGIME_ALGEDONIC_HALT);
    CHECK(bilat.regime_a.has_fraction && bilat.regime_a.fraction == INT64_C(714285));
    CHECK(bilat.regime_b.has_cause && bilat.regime_b.cause == 0);
    CHECK(bilat.basin_b_margin == INT64_C(800000));
    CHECK(bilat.tempo_advantage_a && !bilat.basin_b_breached && !bilat.chattering_a);

    /* Decoder rejects non-zero reserved, tag mismatch, invalid flag, and out-of-range margin */
    stoch_bilateral_out_t bad_out = *out;
    bad_out.reserved[3] = 1u;
    CHECK(stoch_decode_bilateral_out(btag, &bad_out, &bilat) == STOCH_E_CALLER_CONTRACT);
    bad_out = *out;
    bad_out.regime_a_tag = STOCH_REGIME_BUFFERED_ACTION;
    CHECK(stoch_decode_bilateral_out(btag, &bad_out, &bilat) == STOCH_E_UNKNOWN_TAG);
    bad_out = *out;
    bad_out.tempo_advantage_a = 2;
    CHECK(stoch_decode_bilateral_out(btag, &bad_out, &bilat) == STOCH_E_CALLER_CONTRACT);
    bad_out = *out;
    bad_out.basin_b_margin = -1;
    CHECK(stoch_decode_bilateral_out(btag, &bad_out, &bilat) == STOCH_E_UNKNOWN_PAYLOAD);
    bad_out.basin_b_margin = STOCH_SCALE + 1;
    CHECK(stoch_decode_bilateral_out(btag, &bad_out, &bilat) == STOCH_E_UNKNOWN_PAYLOAD);

    /* 2. Tempo tie denies tempo advantage without altering external regime */
    coupling->tau_loop_a = 10;
    btag = syms->step_bilateral(a_ptr, b_ptr, c_ptr, o_ptr);
    CHECK(btag == STOCH_REGIME_REVERSIBLE_FRACTIONAL_PROBE);
    CHECK(stoch_decode_bilateral_out(btag, out, &bilat) == 0);
    CHECK(!bilat.tempo_advantage_a && !bilat.basin_b_breached && !bilat.chattering_a);

    /* 3. Chattering forces InwardAction(VitalFloor) on buffered A */
    rec_a->l = 400; rec_a->u = 800; rec_a->c = 200;
    *coupling = (stoch_bilateral_coupling_t){
        .tau_loop_a = 10, .tau_loop_b = 20, .tau_dwell_a = 10,
        .basin_tol_b = 100, .basin_load_b = 10, .spillover_a_to_b = 10,
    };
    btag = syms->step_bilateral(a_ptr, b_ptr, c_ptr, o_ptr);
    CHECK(btag == STOCH_REGIME_INWARD_ACTION);
    CHECK(stoch_decode_bilateral_out(btag, out, &bilat) == 0);
    CHECK(bilat.regime_a.has_constraint && bilat.regime_a.constraint == 0);
    CHECK(bilat.chattering_a && !bilat.basin_b_breached && !bilat.tempo_advantage_a);

    /* 4. Clean basin breach (non-chattering, tau_loop_a <= ttr_eff) -> Quarantine(T7) */
    coupling->tau_dwell_a = 5;
    coupling->basin_load_b = 40;
    coupling->spillover_a_to_b = 60;
    btag = syms->step_bilateral(a_ptr, b_ptr, c_ptr, o_ptr);
    CHECK(btag == STOCH_REGIME_QUARANTINE);
    CHECK(stoch_decode_bilateral_out(btag, out, &bilat) == 0);
    CHECK(bilat.regime_a.has_missing && bilat.regime_a.missing == 7);
    CHECK(bilat.basin_b_margin == 0 && bilat.basin_b_breached && !bilat.chattering_a && !bilat.tempo_advantage_a);

    /* 4b. Tightened precedence: VitalFloor (chattering) preempts T7 (basin breach) */
    coupling->tau_dwell_a = 10;
    btag = syms->step_bilateral(a_ptr, b_ptr, c_ptr, o_ptr);
    CHECK(btag == STOCH_REGIME_INWARD_ACTION);
    CHECK(stoch_decode_bilateral_out(btag, out, &bilat) == 0);
    CHECK(bilat.regime_a.has_constraint && bilat.regime_a.constraint == 0);
    CHECK(bilat.basin_b_breached && bilat.chattering_a && !bilat.tempo_advantage_a);

    /* 4c. Tightened precedence: T5 (tau_loop_a > ttr_eff, tts > tau_loop_a) preempts VitalFloor and T7 */
    rec_a->tts = 15;
    coupling->tau_loop_a = 11;
    coupling->tau_dwell_a = 11;
    btag = syms->step_bilateral(a_ptr, b_ptr, c_ptr, o_ptr);
    CHECK(btag == STOCH_REGIME_QUARANTINE);
    CHECK(stoch_decode_bilateral_out(btag, out, &bilat) == 0);
    CHECK(bilat.regime_a.has_missing && bilat.regime_a.missing == 5);
    CHECK(bilat.basin_b_breached && bilat.chattering_a && !bilat.tempo_advantage_a);

    /* 4d. Tightened precedence: SurvivalLatency (tts <= tau_loop_a) preempts T5, VitalFloor, and T7 */
    rec_a->tts = 11;
    btag = syms->step_bilateral(a_ptr, b_ptr, c_ptr, o_ptr);
    CHECK(btag == STOCH_REGIME_ALGEDONIC_HALT);
    CHECK(stoch_decode_bilateral_out(btag, out, &bilat) == 0);
    CHECK(bilat.regime_a.has_cause && bilat.regime_a.cause == 0);
    CHECK(bilat.basin_b_breached && bilat.chattering_a && !bilat.tempo_advantage_a);

    /* 5. Sub-quantum positive headroom floors margin to 0 without breaching */
    *coupling = (stoch_bilateral_coupling_t){
        .tau_loop_a = 10, .tau_loop_b = 20, .tau_dwell_a = 5,
        .basin_tol_b = STOCH_MAX_ABS, .basin_load_b = STOCH_MAX_ABS - 1, .spillover_a_to_b = 0,
    };
    btag = syms->step_bilateral(a_ptr, b_ptr, c_ptr, o_ptr);
    CHECK(btag == STOCH_REGIME_BUFFERED_ACTION);
    CHECK(stoch_decode_bilateral_out(btag, out, &bilat) == 0);
    CHECK(bilat.basin_b_margin == 0 && !bilat.basin_b_breached && bilat.tempo_advantage_a);

    /* 6. Aliasing rec_a == rec_b is allowed when out is disjoint */
    btag = syms->step_bilateral(a_ptr, a_ptr, c_ptr, o_ptr);
    CHECK(btag == STOCH_REGIME_BUFFERED_ACTION);
    CHECK(stoch_decode_bilateral_out(btag, out, &bilat) == 0);
    CHECK(bilat.regime_b.tag == STOCH_REGIME_BUFFERED_ACTION);

    /* 7. Non-weakening preserves existing AlgedonicHalt under hostile coupling */
    rec_a->tts = 5;
    coupling->basin_tol_b = 100; coupling->basin_load_b = 80; coupling->spillover_a_to_b = 30;
    coupling->tau_dwell_a = 10;
    btag = syms->step_bilateral(a_ptr, b_ptr, c_ptr, o_ptr);
    CHECK(btag == STOCH_REGIME_ALGEDONIC_HALT);
    CHECK(stoch_decode_bilateral_out(btag, out, &bilat) == 0);
    CHECK(bilat.regime_a.has_cause && bilat.regime_a.cause == 0);
    CHECK(bilat.basin_b_breached && bilat.chattering_a && !bilat.tempo_advantage_a);

    /* 8. Refusal cases leave 0xA5-filled output buffer untouched */
    memset(out, 0xA5, sizeof(*out));
    CHECK(syms->step_bilateral(0, b_ptr, c_ptr, o_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->step_bilateral(a_ptr, 0, c_ptr, o_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->step_bilateral(a_ptr, b_ptr, 0, o_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->step_bilateral(a_ptr, b_ptr, c_ptr, 0) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->step_bilateral(a_ptr + 1, b_ptr, c_ptr, o_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->step_bilateral(a_ptr, b_ptr, c_ptr, a_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->step_bilateral(a_ptr, b_ptr, c_ptr, b_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(syms->step_bilateral(a_ptr, b_ptr, c_ptr, c_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(all_bytes_equal(out, sizeof(*out), 0xA5));

    *coupling = (stoch_bilateral_coupling_t){
        .tau_loop_a = 0, .tau_loop_b = 20, .tau_dwell_a = 5,
        .basin_tol_b = 100, .basin_load_b = 0, .spillover_a_to_b = 0,
    };
    CHECK(syms->step_bilateral(a_ptr, b_ptr, c_ptr, o_ptr) == -3);
    coupling->tau_loop_a = 10;
    coupling->basin_load_b = -1;
    CHECK(syms->step_bilateral(a_ptr, b_ptr, c_ptr, o_ptr) == STOCH_E_SCALE_OVERFLOW);
    coupling->basin_load_b = 0;
    coupling->spillover_a_to_b = STOCH_MAX_ABS + 1;
    CHECK(syms->step_bilateral(a_ptr, b_ptr, c_ptr, o_ptr) == STOCH_E_SCALE_OVERFLOW);
    coupling->spillover_a_to_b = 0;
    rec_b->reserved1[0] = 1u;
    CHECK(syms->step_bilateral(a_ptr, b_ptr, c_ptr, o_ptr) == STOCH_E_CALLER_CONTRACT);
    CHECK(all_bytes_equal(out, sizeof(*out), 0xA5));

    return 0;
}

/* -------------------------------------------------------------------------
 * Path probing and CLI entry point
 * ------------------------------------------------------------------------- */

static bool file_exists(const char *path) {
    FILE *fp = fopen(path, "rb");
    if (!fp) return false;
    fclose(fp);
    return true;
}

static const char *resolve_default(const char *local, const char *from_consumer) {
    if (file_exists(local)) return local;
    return from_consumer;
}

int main(int argc, char **argv) {
    const char *so_path = NULL;
    const char *vectors_path = NULL;

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--so") == 0) {
            if (i + 1 >= argc) {
                fprintf(stderr, "--so requires a path argument\n");
                return 2;
            }
            so_path = argv[++i];
        } else if (strcmp(argv[i], "--vectors") == 0) {
            if (i + 1 >= argc) {
                fprintf(stderr, "--vectors requires a path argument\n");
                return 2;
            }
            vectors_path = argv[++i];
        } else {
            fprintf(stderr, "unknown argument: %s\n", argv[i]);
            return 2;
        }
    }

    if (!so_path) {
        so_path = resolve_default("target/release/libstoch_abi.so", "../../target/release/libstoch_abi.so");
    }
    if (!vectors_path) {
        vectors_path = resolve_default("crates/stoch-core/vectors.kv", "../../crates/stoch-core/vectors.kv");
    }

    stoch_abi_syms_t syms;
    if (load_abi(so_path, &syms) != 0) {
        return 1;
    }

    arena_t arena;
    if (arena_init(&arena) != 0) {
        close_abi(&syms);
        return 1;
    }

    size_t raw_len = 0;
    uint8_t *vectors_raw = read_entire_file(vectors_path, &raw_len);
    if (!vectors_raw) {
        arena_free(&arena);
        close_abi(&syms);
        return 1;
    }

    uint8_t disk_digest[STOCH_DIGEST_BYTES];
    sha256_bytes(vectors_raw, raw_len, disk_digest);

    int32_t dig_ptr = arena_ptr_i32(&arena, arena.digest, STOCH_DIGEST_BYTES);
    if (syms.vectors_hash(dig_ptr) != 0) {
        fprintf(stderr, "fatal: vectors_hash failed\n");
        free(vectors_raw);
        arena_free(&arena);
        close_abi(&syms);
        return 1;
    }
    if (memcmp(arena.digest, disk_digest, STOCH_DIGEST_BYTES) != 0) {
        char mod_hex[65], disk_hex[65];
        format_hex(arena.digest, 32, mod_hex);
        format_hex(disk_digest, 32, disk_hex);
        fprintf(stderr, "fixture digest diverges: module %s, file %s\n", mod_hex, disk_hex);
        free(vectors_raw);
        arena_free(&arena);
        close_abi(&syms);
        return 1;
    }

    kv_row_t rows[256];
    size_t row_count = 0;
    if (parse_vectors((const char *)vectors_raw, rows, 256, &row_count) != 0) {
        fprintf(stderr, "fatal: failed to parse %s\n", vectors_path);
        free(vectors_raw);
        arena_free(&arena);
        close_abi(&syms);
        return 1;
    }
    free(vectors_raw);

    char digest_hex[65];
    format_hex(disk_digest, 32, digest_hex);
    printf("--- consumer C11: %zu rows over libstoch_abi.so, digest %.12s... ---\n",
           row_count, digest_hex);

    size_t compared = 0;
    size_t skipped = 0;
    size_t diverged = 0;
    bool saw_a10 = false;
    bool saw_a11 = false;
    bool unexpected_skip = false;

    for (size_t i = 0; i < row_count; i++) {
        char reason_buf[128];
        const char *skip_reason = inexpressible_reason(&rows[i], reason_buf, sizeof(reason_buf));
        if (skip_reason != NULL) {
            skipped++;
            if (strcmp(rows[i].id, "a10") == 0) saw_a10 = true;
            else if (strcmp(rows[i].id, "a11") == 0) saw_a11 = true;
            else unexpected_skip = true;
            printf("%s SKIP %s\n", rows[i].id, skip_reason);
            continue;
        }

        char expected[512];
        char observed[512];
        format_expected_line(&rows[i], expected, sizeof(expected));
        if (format_observed_line(&syms, &arena, &rows[i], observed, sizeof(observed)) != 0) {
            fprintf(stderr, "MISMATCH %s: failed to decode observed output\n", rows[i].id);
            diverged++;
            continue;
        }
        compared++;
        if (strcmp(expected, observed) != 0) {
            diverged++;
            fprintf(stderr, "MISMATCH %s\n  declared: %s\n  returned: %s\n",
                    rows[i].id, expected, observed);
        }
    }

    printf("%zu rows compared, %zu declared inexpressible, %zu diverging\n",
           compared, skipped, diverged);

    if (!saw_a10 || !saw_a11 || unexpected_skip || skipped != 2) {
        fprintf(stderr, "fatal: inexpressible row set drifted from {a10, a11}\n");
        arena_free(&arena);
        close_abi(&syms);
        return 1;
    }
    if (diverged != 0) {
        arena_free(&arena);
        close_abi(&syms);
        return 1;
    }

    if (verify_axis_mask_and_binding(&syms, &arena) != 0) {
        fprintf(stderr, "fatal: AxisMask / binding_set_within parity check failed\n");
        arena_free(&arena);
        close_abi(&syms);
        return 1;
    }

    if (verify_caller_contract_and_d1_d14(&syms, &arena, disk_digest) != 0) {
        fprintf(stderr, "fatal: E_CALLER_CONTRACT or D1-D14 check failed\n");
        arena_free(&arena);
        close_abi(&syms);
        return 1;
    }

    if (verify_initiative_and_bilateral(&syms, &arena) != 0) {
        fprintf(stderr, "fatal: initiative posture or step_bilateral parity check failed\n");
        arena_free(&arena);
        close_abi(&syms);
        return 1;
    }

    printf("consumer C11 agrees with the normative vectors, AxisMask parity, step_bilateral, and D1-D14\n");

    arena_free(&arena);
    close_abi(&syms);
    return 0;
}

/* -------------------------------------------------------------------------
 * Isolated ex-post DiagnosisView definition (invisible to main and tests above)
 * ------------------------------------------------------------------------- */

struct stoch_diagnosis_view {
    stoch_diagnosis_out_t wire;
};

const stoch_diagnosis_view_t *stoch_diagnosis_view_observe(const stoch_diagnosis_out_t *wire) {
    if (wire == NULL) return NULL;
    struct stoch_diagnosis_view *view = malloc(sizeof(*view));
    if (view == NULL) return NULL;
    view->wire = *wire;
    return view;
}

void stoch_diagnosis_view_free(const stoch_diagnosis_view_t *view) {
    free((void *)view);
}

int32_t stoch_diagnosis_view_binding_axis(const stoch_diagnosis_view_t *view) {
    return view ? view->wire.binding_axis : STOCH_AXIS_NONE;
}

stoch_axis_mask_t stoch_diagnosis_view_binding_mask(const stoch_diagnosis_view_t *view) {
    stoch_axis_mask_t mask = stoch_axis_mask_empty();
    if (view == NULL) return mask;
    (void)stoch_out_binding_set_within(&view->wire, 0, &mask);
    return mask;
}

int32_t stoch_diagnosis_view_absorbed(const stoch_diagnosis_view_t *view) {
    return view ? view->wire.absorbed : 0;
}

int64_t stoch_diagnosis_view_s_epi(const stoch_diagnosis_view_t *view) {
    return view ? view->wire.s_epi : STOCH_SCORE_MISSING;
}

int64_t stoch_diagnosis_view_s_vital(const stoch_diagnosis_view_t *view) {
    return view ? view->wire.s_vital : STOCH_SCORE_MISSING;
}

int64_t stoch_diagnosis_view_s_gov(const stoch_diagnosis_view_t *view) {
    return view ? view->wire.s_gov : STOCH_SCORE_MISSING;
}

int64_t stoch_diagnosis_view_ruin_step(const stoch_diagnosis_view_t *view) {
    return view ? view->wire.ruin_step : -1;
}

int64_t stoch_diagnosis_view_terminal_reserve(const stoch_diagnosis_view_t *view) {
    return view ? view->wire.terminal_reserve : -1;
}

int64_t stoch_diagnosis_view_theta_basin(const stoch_diagnosis_view_t *view) {
    return view ? view->wire.theta_basin : STOCH_SCORE_MISSING;
}

int32_t stoch_binding_set_within(
    const stoch_diagnosis_view_t *view,
    int64_t fwer_band,
    stoch_axis_mask_t *out_mask
) {
    if (view == NULL) return STOCH_E_CALLER_CONTRACT;
    return stoch_out_binding_set_within(&view->wire, fwer_band, out_mask);
}
