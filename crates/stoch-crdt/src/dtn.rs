//! Bounded delay-tolerant store-carry-forward bundle queues with Kingman backpressure.

use alloc::collections::VecDeque;

use crate::{CrdtError, UNIT};

/// Bundle held in delay-tolerant custody across intermittent partitions.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct StoreCarryBundle<T> {
    /// Payload held in custody.
    pub payload: T,
    /// Last epoch during which delivery remains valid.
    pub expiry_epoch: u64,
    /// Marks critical safety/algedonic bundles prioritized over routine telemetry.
    pub urgent: bool,
}

/// Bounded delay-tolerant store-carry-forward queue with Kingman congestion backpressure.
///
/// When buffered occupancy reaches `shed_threshold`, routine non-urgent telemetry is refused
/// (`Err(CrdtError::CapacityFull)`) while preserving headroom up to `capacity` for urgent
/// survival signals; stale expired bundles are evicted deterministically ahead of insertion.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct StoreCarryQueue<T> {
    capacity: usize,
    shed_threshold: usize,
    items: VecDeque<StoreCarryBundle<T>>,
}

impl<T> StoreCarryQueue<T> {
    /// Creates a bounded DTN custody queue with Kingman backpressure shedding above `shed_threshold`.
    pub fn new(capacity: usize, shed_threshold: usize) -> Result<Self, CrdtError> {
        if capacity == 0 || shed_threshold == 0 || shed_threshold > capacity {
            return Err(CrdtError::InvalidDomain(
                "StoreCarryQueue requires 1 <= shed_threshold <= capacity",
            ));
        }
        Ok(Self {
            capacity,
            shed_threshold,
            items: VecDeque::with_capacity(capacity),
        })
    }

    /// Number of bundles currently buffered.
    #[must_use]
    pub fn len(&self) -> usize {
        self.items.len()
    }

    /// Returns `true` when no bundles are stored.
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.items.is_empty()
    }

    /// Fixed-point utilization in millionths (`0..=UNIT`).
    pub fn utilization_millionths(&self) -> Result<i64, CrdtError> {
        let len_i = i64::try_from(self.items.len())
            .map_err(|_| CrdtError::InvalidDomain("queue length exceeds i64"))?;
        let cap_i = i64::try_from(self.capacity)
            .map_err(|_| CrdtError::InvalidDomain("queue capacity exceeds i64"))?;
        let scaled = i128::from(len_i) * i128::from(UNIT) / i128::from(cap_i);
        i64::try_from(scaled).map_err(|_| CrdtError::InvalidDomain("utilization overflow"))
    }

    /// Purges bundles strictly past `now_epoch` (`expiry_epoch < now_epoch`), returning purged count.
    pub fn purge_expired(&mut self, now_epoch: u64) -> usize {
        let before = self.items.len();
        self.items.retain(|b| b.expiry_epoch >= now_epoch);
        before - self.items.len()
    }

    /// Enqueues `bundle` at `now_epoch`, shedding expired entries first and applying Kingman
    /// backpressure (`len >= shed_threshold` sheds non-urgent payloads).
    pub fn enqueue(&mut self, bundle: StoreCarryBundle<T>, now_epoch: u64) -> Result<(), CrdtError> {
        self.purge_expired(now_epoch);
        if bundle.expiry_epoch < now_epoch {
            return Err(CrdtError::InvalidDomain("bundle already expired"));
        }
        if !bundle.urgent && self.items.len() >= self.shed_threshold {
            return Err(CrdtError::CapacityFull);
        }
        if self.items.len() >= self.capacity {
            if bundle.urgent {
                if let Some(idx) = self.items.iter().position(|b| !b.urgent) {
                    let _ = self.items.remove(idx);
                } else {
                    return Err(CrdtError::CapacityFull);
                }
            } else {
                return Err(CrdtError::CapacityFull);
            }
        }
        self.items.push_back(bundle);
        Ok(())
    }

    /// Pops the oldest non-expired bundle, preferring urgent signals when saturated at or above
    /// `shed_threshold`.
    pub fn pop_ready(&mut self, now_epoch: u64) -> Option<StoreCarryBundle<T>> {
        self.purge_expired(now_epoch);
        if self.items.len() >= self.shed_threshold {
            if let Some(idx) = self.items.iter().position(|b| b.urgent) {
                return self.items.remove(idx);
            }
        }
        self.items.pop_front()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn dtn_backpressure_preserves_urgent_headroom() {
        let mut dtn = StoreCarryQueue::new(3, 2).expect("valid");
        dtn.enqueue(
            StoreCarryBundle {
                payload: 1_u8,
                expiry_epoch: 10,
                urgent: false,
            },
            1,
        )
        .expect("slot 1");
        dtn.enqueue(
            StoreCarryBundle {
                payload: 2_u8,
                expiry_epoch: 10,
                urgent: false,
            },
            1,
        )
        .expect("slot 2");
        assert_eq!(
            dtn.enqueue(
                StoreCarryBundle {
                    payload: 3_u8,
                    expiry_epoch: 10,
                    urgent: false
                },
                1
            ),
            Err(CrdtError::CapacityFull)
        );
        dtn.enqueue(
            StoreCarryBundle {
                payload: 99_u8,
                expiry_epoch: 10,
                urgent: true,
            },
            1,
        )
        .expect("urgent bypass");
        assert_eq!(dtn.pop_ready(1).map(|b| b.payload), Some(99));
    }
}
