//! Isolated Hardware Security Module (`PKCS#11`-style) strict-verification boundary.
//!
//! Defines the safe [`HsmBackend`] trait and [`StrictHsmSigner`] wrapper enforcing
//! [`VerifyingKey::verify_strict`] immediately after every signature to catch hardware
//! fault injection before releasing bytes to the protocol layer.
//!
//! The in-memory simulated C-ABI FFI mock (`OpaqueHsmSlot` and `HsmSigner`) is strictly
//! gated behind the `simulated-hsm-ffi` feature so default production builds contain zero
//! `unsafe` regions and zero `#[no_mangle]` exports.

use core::sync::atomic::Ordering;

use ed25519_dalek::{Signature, VerifyingKey};

use crate::metrics::LockFreeMetrics;
use crate::HostError;

/// Abstract signing backend whose private scalar material remains non-extractable.
pub trait HsmBackend {
    /// Returns the 32-byte public verifying key held by this slot.
    fn verifying_key(&self) -> VerifyingKey;

    /// Signs `msg` inside the isolated hardware/FFI domain and returns a raw 64-byte signature.
    fn sign_raw(&self, msg: &[u8]) -> Result<[u8; 64], HostError>;
}

/// Safe host custody wrapper unconditionally running [`VerifyingKey::verify_strict`] after every signature.
pub struct StrictHsmSigner<B: HsmBackend> {
    backend: B,
    verifying_key: VerifyingKey,
}

impl<B: HsmBackend> StrictHsmSigner<B> {
    /// Wraps an isolated [`HsmBackend`] and caches its public verifying key.
    #[must_use]
    pub fn new(backend: B) -> Self {
        let verifying_key = backend.verifying_key();
        Self {
            backend,
            verifying_key,
        }
    }

    /// Returns the public verifying key of this HSM slot.
    #[must_use]
    pub fn verifying_key(&self) -> VerifyingKey {
        self.verifying_key
    }

    /// Borrows the underlying backend handle.
    #[must_use]
    pub fn backend(&self) -> &B {
        &self.backend
    }

    /// Signs `msg` via `backend` and immediately enforces [`VerifyingKey::verify_strict`].
    ///
    /// On verification failure, increments `LockFreeMetrics::hsm_fault_injections_total` and
    /// refuses to release the corrupted signature.
    pub fn sign_and_verify_strict(
        &self,
        msg: &[u8],
        metrics: &LockFreeMetrics,
    ) -> Result<[u8; 64], HostError> {
        let sig_bytes = self.backend.sign_raw(msg)?;
        let sig = Signature::from_bytes(&sig_bytes);
        if self.verifying_key.verify_strict(msg, &sig).is_err() {
            metrics
                .hsm_fault_injections_total
                .fetch_add(1, Ordering::Relaxed);
            return Err(HostError::HsmFaultInjectionDetected);
        }
        Ok(sig_bytes)
    }
}

#[cfg(feature = "simulated-hsm-ffi")]
#[allow(unsafe_code)]
mod ffi {
    use core::ffi::c_int;
    use core::sync::atomic::{AtomicBool, Ordering};
    #[cfg(not(kani))]
    use ed25519_dalek::{Signer, SigningKey};

    #[cfg(not(kani))]
    type SlotKey = SigningKey;
    #[cfg(kani)]
    type SlotKey = [u8; 32];

    /// Opaque C-ABI handle holding a non-extractable simulated Ed25519 signing key.
    pub struct OpaqueHsmSlot {
        signing_key: SlotKey,
        inject_next_fault: AtomicBool,
    }

    pub const HSM_OK: c_int = 0;
    pub const HSM_ERR_ARG: c_int = -1;
    pub const HSM_ERR_PANIC: c_int = -2;

    #[cfg(all(test, not(kani)))]
    static DESTROYED_SLOTS: core::sync::atomic::AtomicUsize =
        core::sync::atomic::AtomicUsize::new(0);

    #[cfg(all(test, not(kani)))]
    pub fn destroyed_slot_count() -> usize {
        DESTROYED_SLOTS.load(Ordering::Relaxed)
    }

    fn slot_key_from_seed(seed: &[u8; 32]) -> SlotKey {
        #[cfg(not(kani))]
        {
            SigningKey::from_bytes(seed)
        }
        #[cfg(kani)]
        {
            *seed
        }
    }

    fn derive_verifying_key_bytes(key: &SlotKey) -> [u8; 32] {
        #[cfg(not(kani))]
        {
            key.verifying_key().to_bytes()
        }
        #[cfg(kani)]
        {
            *key
        }
    }

    fn sign_raw_bytes(key: &SlotKey, msg: &[u8]) -> [u8; 64] {
        #[cfg(not(kani))]
        {
            key.sign(msg).to_bytes()
        }
        #[cfg(kani)]
        {
            let _ = (key, msg);
            [0x42_u8; 64]
        }
    }

    /// Symbolic FFI core: allocates an opaque slot without `catch_unwind` (FFI shell handles `U_escape`).
    ///
    /// # Safety
    /// Caller must ensure `seed_ptr` is null or points to at least 32 valid initialized bytes.
    unsafe fn create_slot_inner(seed_ptr: *const u8) -> *mut OpaqueHsmSlot {
        if seed_ptr.is_null() {
            return core::ptr::null_mut();
        }
        // SAFETY: caller guarantees `seed_ptr` points to 32 readable bytes.
        let seed_slice = unsafe { core::slice::from_raw_parts(seed_ptr, 32) };
        let mut seed_arr = zeroize::Zeroizing::new([0_u8; 32]);
        seed_arr.copy_from_slice(seed_slice);
        let slot = Box::new(OpaqueHsmSlot {
            signing_key: slot_key_from_seed(&seed_arr),
            inject_next_fault: AtomicBool::new(false),
        });
        Box::into_raw(slot)
    }

    /// Symbolic FFI core: destroys a slot without `catch_unwind`.
    ///
    /// # Safety
    /// Caller must ensure `slot` is null or a valid, unfreed pointer returned by
    /// [`stoch_hsm_create_slot`] with exclusive ownership.
    unsafe fn destroy_slot_inner(slot: *mut OpaqueHsmSlot) {
        if !slot.is_null() {
            #[cfg(all(test, not(kani)))]
            DESTROYED_SLOTS.fetch_add(1, Ordering::Relaxed);
            // SAFETY: `slot` originated from `Box::into_raw` and is freed once on Drop.
            unsafe {
                drop(Box::from_raw(slot));
            }
        }
    }

    /// Symbolic FFI core: reads the 32-byte public verifying key without `catch_unwind`.
    ///
    /// # Safety
    /// Caller must ensure `slot` is null or points to a valid live [`OpaqueHsmSlot`], and
    /// `out_pk` is null or points to at least 32 writable bytes.
    unsafe fn public_key_inner(slot: *const OpaqueHsmSlot, out_pk: *mut u8) -> c_int {
        if slot.is_null() || out_pk.is_null() {
            return HSM_ERR_ARG;
        }
        // SAFETY: both pointers validated non-null for caller lifetime; slot carries 32B vk.
        let slot_ref = unsafe { &*slot };
        let vk_bytes = derive_verifying_key_bytes(&slot_ref.signing_key);
        // SAFETY: caller guarantees `out_pk` points to 32 writable bytes.
        let out_slice = unsafe { core::slice::from_raw_parts_mut(out_pk, 32) };
        out_slice.copy_from_slice(&vk_bytes);
        HSM_OK
    }

    /// Symbolic FFI core: arms the simulated one-shot fault latch without `catch_unwind`.
    ///
    /// # Safety
    /// Caller must ensure `slot` is null or points to a valid live [`OpaqueHsmSlot`].
    unsafe fn arm_fault_glitch_inner(slot: *const OpaqueHsmSlot) -> c_int {
        if slot.is_null() {
            return HSM_ERR_ARG;
        }
        // SAFETY: pointer checked non-null; field is lock-free `AtomicBool`.
        let slot_ref = unsafe { &*slot };
        slot_ref.inject_next_fault.store(true, Ordering::Release);
        HSM_OK
    }

    /// Symbolic FFI core: validates lengths/pointers and signs `msg_ptr[..msg_len]` without `catch_unwind`.
    ///
    /// # Safety
    /// Caller must ensure `slot` is null or points to a valid live [`OpaqueHsmSlot`],
    /// `out_sig` is null or points to at least 64 writable bytes, and when `msg_len > 0`
    /// `msg_ptr` points to `msg_len` valid initialized bytes (`msg_len <= isize::MAX`).
    unsafe fn sign_ed25519_inner(
        slot: *const OpaqueHsmSlot,
        msg_ptr: *const u8,
        msg_len: usize,
        out_sig: *mut u8,
    ) -> c_int {
        if slot.is_null()
            || out_sig.is_null()
            || msg_len > isize::MAX as usize
            || (msg_len > 0 && msg_ptr.is_null())
        {
            return HSM_ERR_ARG;
        }
        // SAFETY: validated non-null pointers and slice extents for the FFI call duration.
        let slot_ref = unsafe { &*slot };
        let msg = if msg_len == 0 {
            &[]
        } else {
            // SAFETY: caller guarantees `msg_ptr` spans `msg_len` initialized bytes.
            unsafe { core::slice::from_raw_parts(msg_ptr, msg_len) }
        };
        let mut sig_bytes = sign_raw_bytes(&slot_ref.signing_key, msg);
        if slot_ref.inject_next_fault.swap(false, Ordering::AcqRel) {
            // Simulate hardware bit-flip glitch inside signing arithmetic.
            sig_bytes[17] ^= 0x80;
        }
        // SAFETY: caller guarantees `out_sig` points to 64 writable bytes.
        let out_slice = unsafe { core::slice::from_raw_parts_mut(out_sig, 64) };
        out_slice.copy_from_slice(&sig_bytes);
        HSM_OK
    }

    /// Allocates an opaque non-extractable Ed25519 key slot from 32-byte seed material.
    ///
    /// Note (`U_escape`): the `catch_unwind` FFI unwind guard belongs to the residual dynamic boundary
    /// exercised by ASan/TSan, while Kani verifies [`create_slot_inner`] symbolically.
    ///
    /// # Safety
    /// Caller must ensure `seed_ptr` is null or points to at least 32 valid initialized bytes.
    #[no_mangle]
    pub unsafe extern "C" fn stoch_hsm_create_slot(seed_ptr: *const u8) -> *mut OpaqueHsmSlot {
        std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| unsafe {
            create_slot_inner(seed_ptr)
        }))
        .unwrap_or(core::ptr::null_mut())
    }

    /// Destroys a previously created [`OpaqueHsmSlot`].
    ///
    /// Note (`U_escape`): thin `catch_unwind` FFI shell over [`destroy_slot_inner`].
    ///
    /// # Safety
    /// Caller must ensure `slot` is null or a valid, unfreed pointer returned by
    /// [`stoch_hsm_create_slot`] with exclusive ownership.
    #[no_mangle]
    pub unsafe extern "C" fn stoch_hsm_destroy_slot(slot: *mut OpaqueHsmSlot) {
        let _ = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| unsafe {
            destroy_slot_inner(slot);
        }));
    }

    /// Reads the 32-byte public verifying key without exposing private scalar bytes.
    ///
    /// Note (`U_escape`): thin `catch_unwind` FFI shell over [`public_key_inner`].
    ///
    /// # Safety
    /// Caller must ensure `slot` is null or points to a valid live [`OpaqueHsmSlot`], and
    /// `out_pk` is null or points to at least 32 writable bytes.
    #[no_mangle]
    pub unsafe extern "C" fn stoch_hsm_public_key(
        slot: *const OpaqueHsmSlot,
        out_pk: *mut u8,
    ) -> c_int {
        std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| unsafe {
            public_key_inner(slot, out_pk)
        }))
        .unwrap_or(HSM_ERR_PANIC)
    }

    /// Arms a one-shot simulated physical fault glitch inside the HSM module for self-check tests.
    ///
    /// Note (`U_escape`): thin `catch_unwind` FFI shell over [`arm_fault_glitch_inner`].
    ///
    /// # Safety
    /// Caller must ensure `slot` is null or points to a valid live [`OpaqueHsmSlot`].
    #[no_mangle]
    pub unsafe extern "C" fn stoch_hsm_arm_fault_glitch(slot: *const OpaqueHsmSlot) -> c_int {
        std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| unsafe {
            arm_fault_glitch_inner(slot)
        }))
        .unwrap_or(HSM_ERR_PANIC)
    }

    /// Signs `msg_ptr[..msg_len]` across the C ABI boundary (`out_sig` must hold 64 bytes).
    ///
    /// Note (`U_escape`): thin `catch_unwind` FFI shell over [`sign_ed25519_inner`].
    ///
    /// # Safety
    /// Caller must ensure `slot` is null or points to a valid live [`OpaqueHsmSlot`],
    /// `out_sig` is null or points to at least 64 writable bytes, and when `msg_len > 0`
    /// `msg_ptr` points to `msg_len` valid initialized bytes (`msg_len <= isize::MAX`).
    #[no_mangle]
    pub unsafe extern "C" fn stoch_hsm_sign_ed25519(
        slot: *const OpaqueHsmSlot,
        msg_ptr: *const u8,
        msg_len: usize,
        out_sig: *mut u8,
    ) -> c_int {
        std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| unsafe {
            sign_ed25519_inner(slot, msg_ptr, msg_len, out_sig)
        }))
        .unwrap_or(HSM_ERR_PANIC)
    }

    #[cfg(kani)]
    mod kani_proofs {
        use super::*;

        #[kani::proof]
        fn verify_hsm_null_and_length_guards() {
            let seed: [u8; 32] = kani::any();
            let mut pk = [0_u8; 32];
            let mut sig = [0_u8; 64];
            let msg: [u8; 8] = kani::any();

            unsafe {
                assert!(create_slot_inner(core::ptr::null()).is_null());
                destroy_slot_inner(core::ptr::null_mut());
                assert_eq!(
                    public_key_inner(core::ptr::null(), pk.as_mut_ptr()),
                    HSM_ERR_ARG
                );
                assert_eq!(arm_fault_glitch_inner(core::ptr::null()), HSM_ERR_ARG);
                assert_eq!(
                    sign_ed25519_inner(core::ptr::null(), msg.as_ptr(), msg.len(), sig.as_mut_ptr()),
                    HSM_ERR_ARG
                );

                let slot = create_slot_inner(seed.as_ptr());
                assert!(!slot.is_null());

                assert_eq!(public_key_inner(slot, core::ptr::null_mut()), HSM_ERR_ARG);
                assert_eq!(
                    sign_ed25519_inner(slot, msg.as_ptr(), msg.len(), core::ptr::null_mut()),
                    HSM_ERR_ARG
                );
                assert_eq!(
                    sign_ed25519_inner(slot, core::ptr::null(), 1, sig.as_mut_ptr()),
                    HSM_ERR_ARG
                );
                let bad_len: usize = kani::any();
                kani::assume(bad_len > isize::MAX as usize);
                assert_eq!(
                    sign_ed25519_inner(slot, msg.as_ptr(), bad_len, sig.as_mut_ptr()),
                    HSM_ERR_ARG
                );
                assert_eq!(
                    sign_ed25519_inner(slot, core::ptr::null(), 0, sig.as_mut_ptr()),
                    HSM_OK
                );

                destroy_slot_inner(slot);
            }
        }

        #[kani::proof]
        fn verify_hsm_slot_lifecycle_and_fault_glitch() {
            let seed: [u8; 32] = kani::any();
            let msg: [u8; 4] = kani::any();
            let mut pk = [0_u8; 32];
            let mut sig = [0_u8; 64];

            unsafe {
                let slot = create_slot_inner(seed.as_ptr());
                assert!(!slot.is_null());
                assert_eq!(public_key_inner(slot, pk.as_mut_ptr()), HSM_OK);
                assert_eq!(pk, seed);

                assert_eq!(arm_fault_glitch_inner(slot), HSM_OK);
                assert_eq!(
                    sign_ed25519_inner(slot, msg.as_ptr(), msg.len(), sig.as_mut_ptr()),
                    HSM_OK
                );
                assert_eq!(sig[17], 0x42 ^ 0x80);

                // Subsequent signature sees the one-shot fault latch cleared.
                assert_eq!(
                    sign_ed25519_inner(slot, msg.as_ptr(), msg.len(), sig.as_mut_ptr()),
                    HSM_OK
                );
                assert_eq!(sig[17], 0x42);

                destroy_slot_inner(slot);
            }
        }
    }
}

#[cfg(feature = "simulated-hsm-ffi")]
mod simulated_ffi {
    use core::ptr::NonNull;

    use ed25519_dalek::VerifyingKey;

    use crate::hsm::{ffi, HsmBackend, StrictHsmSigner};
    use crate::metrics::LockFreeMetrics;
    use crate::HostError;

    /// Safe Rust custody handle over the isolated C-ABI simulated HSM slot (`verify_strict` mandatory).
    pub struct HsmSigner {
        inner: StrictHsmSigner<SimulatedFfiBackend>,
    }

    pub(super) struct SlotHandle(NonNull<ffi::OpaqueHsmSlot>);

    // SAFETY: `OpaqueHsmSlot` holds immutable `SigningKey` bytes and lock-free `AtomicBool`.
    #[allow(unsafe_code)]
    unsafe impl Send for SlotHandle {}
    // SAFETY: `OpaqueHsmSlot` uses exclusively immutable reads plus atomic `swap`/`store`.
    #[allow(unsafe_code)]
    unsafe impl Sync for SlotHandle {}

    impl Drop for SlotHandle {
        fn drop(&mut self) {
            #[allow(unsafe_code)]
            unsafe {
                ffi::stoch_hsm_destroy_slot(self.0.as_ptr());
            }
        }
    }

    impl SlotHandle {
        const fn as_ptr(&self) -> *mut ffi::OpaqueHsmSlot {
            self.0.as_ptr()
        }
    }

    pub(super) struct SimulatedFfiBackend {
        handle: SlotHandle,
        verifying_key: VerifyingKey,
    }

    impl HsmBackend for SimulatedFfiBackend {
        fn verifying_key(&self) -> VerifyingKey {
            self.verifying_key
        }

        fn sign_raw(&self, msg: &[u8]) -> Result<[u8; 64], HostError> {
            let mut sig_bytes = [0_u8; 64];
            #[allow(unsafe_code)]
            let rc = unsafe {
                ffi::stoch_hsm_sign_ed25519(
                    self.handle.as_ptr(),
                    msg.as_ptr(),
                    msg.len(),
                    sig_bytes.as_mut_ptr(),
                )
            };
            if rc != ffi::HSM_OK {
                return Err(HostError::HsmFfi("HSM C-ABI sign call returned error"));
            }
            Ok(sig_bytes)
        }
    }

    impl HsmSigner {
        /// Initializes an opaque HSM slot from 32-byte seed bytes (non-extractable afterwards).
        pub fn from_seed(seed: [u8; 32]) -> Result<Self, HostError> {
            let seed = zeroize::Zeroizing::new(seed);
            #[allow(unsafe_code)]
            let raw = unsafe { ffi::stoch_hsm_create_slot(seed.as_ptr()) };
            let handle = SlotHandle(
                NonNull::new(raw)
                    .ok_or(HostError::HsmFfi("HSM slot allocation returned null"))?,
            );

            let mut pk_bytes = [0_u8; 32];
            #[allow(unsafe_code)]
            let rc = unsafe { ffi::stoch_hsm_public_key(handle.as_ptr(), pk_bytes.as_mut_ptr()) };
            if rc != ffi::HSM_OK {
                return Err(HostError::HsmFfi("failed reading HSM public key"));
            }
            let verifying_key = VerifyingKey::from_bytes(&pk_bytes)
                .map_err(|_| HostError::HsmFfi("invalid Ed25519 public key from HSM"))?;
            Ok(Self {
                inner: StrictHsmSigner::new(SimulatedFfiBackend {
                    handle,
                    verifying_key,
                }),
            })
        }

        /// Returns the 32-byte public verifying key of this hardware slot.
        #[must_use]
        pub fn verifying_key(&self) -> VerifyingKey {
            self.inner.verifying_key()
        }

        /// Injects a single-call simulated hardware glitch inside the C-ABI slot for fault-detection tests.
        pub fn arm_simulated_fault_glitch(&self) -> Result<(), HostError> {
            #[allow(unsafe_code)]
            let rc = unsafe { ffi::stoch_hsm_arm_fault_glitch(self.inner.backend().handle.as_ptr()) };
            if rc == ffi::HSM_OK {
                Ok(())
            } else {
                Err(HostError::HsmFfi("failed arming simulated fault glitch"))
            }
        }

        /// Signs `msg` across the C-ABI boundary and immediately runs [`VerifyingKey::verify_strict`].
        pub fn sign_and_verify_strict(
            &self,
            msg: &[u8],
            metrics: &LockFreeMetrics,
        ) -> Result<[u8; 64], HostError> {
            self.inner.sign_and_verify_strict(msg, metrics)
        }
    }
}

#[cfg(feature = "simulated-hsm-ffi")]
pub use simulated_ffi::HsmSigner;

#[cfg(all(test, feature = "simulated-hsm-ffi"))]
mod tests {
    use super::ffi;

    static SLOT_COUNT_LOCK: std::sync::Mutex<()> = std::sync::Mutex::new(());

    #[test]
    fn ffi_rejects_oversized_msg_len_and_nulls_without_panicking() {
        let _guard = SLOT_COUNT_LOCK.lock().expect("slot count lock");
        #[allow(unsafe_code)]
        unsafe {
            assert!(ffi::stoch_hsm_create_slot(core::ptr::null()).is_null());
            ffi::stoch_hsm_destroy_slot(core::ptr::null_mut());
            let slot = ffi::stoch_hsm_create_slot([0x11_u8; 32].as_ptr());
            assert!(!slot.is_null());
            let mut sig = [0_u8; 64];
            let byte = 0xAA_u8;
            let rc = ffi::stoch_hsm_sign_ed25519(
                slot,
                &raw const byte,
                (isize::MAX as usize).saturating_add(1),
                sig.as_mut_ptr(),
            );
            assert_eq!(rc, ffi::HSM_ERR_ARG);
            ffi::stoch_hsm_destroy_slot(slot);
        }
    }

    #[test]
    fn hsm_signer_verifying_key_error_codes_and_drop_cleanup() {
        let _guard = SLOT_COUNT_LOCK.lock().expect("slot count lock");
        assert_eq!(ffi::HSM_ERR_ARG, -1);
        assert_eq!(ffi::HSM_ERR_PANIC, -2);

        let seed = [0x22_u8; 32];
        let expected_vk = ed25519_dalek::SigningKey::from_bytes(&seed).verifying_key();
        let before = ffi::destroyed_slot_count();
        let signer = super::HsmSigner::from_seed(seed).expect("init hsm slot");
        assert_eq!(signer.verifying_key(), expected_vk);
        drop(signer);
        assert_eq!(ffi::destroyed_slot_count(), before + 1);
    }
}
