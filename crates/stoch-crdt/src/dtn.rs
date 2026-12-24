//! Bounded delay-tolerant store-carry-forward bundle queues with Kingman backpressure.

use alloc::collections::VecDeque;

use crate::{CrdtError, UNIT};

/// Priority tier for delay-tolerant custody bundles.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Debug)]
pub enum BundlePriority {
    /// Routine telemetry admitted strictly below `shed_threshold`.
    Routine,
    /// Discretionary urgent alert admitted below `capacity - sentinel_reserve`.
    DiscretionaryUrgent,
    /// Non-preemptible physical sentinel (`TTS <= TTR_eff`, hardware/channel fault) with
    /// exclusive access to the reserved `[capacity - sentinel_reserve, capacity)` band.
    PhysicalSentinel,
}

/// Priority-tagged bundle held in delay-tolerant custody across intermittent partitions.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct PriorityBundle<T> {
    /// Payload held in custody.
    pub payload: T,
    /// Last epoch during which delivery remains valid.
    pub expiry_epoch: u64,
    /// Three-tier scheduling and non-preemption priority.
    pub priority: BundlePriority,
}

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

/// Bounded delay-tolerant store-carry-forward queue with Kingman congestion backpressure
/// and optional non-preemptible headroom reserved exclusively for [`BundlePriority::PhysicalSentinel`].
///
/// When buffered occupancy reaches `shed_threshold`, routine non-urgent telemetry is refused
/// (`Err(CrdtError::CapacityFull)`) while preserving headroom up to `capacity - sentinel_reserve`
/// for discretionary urgent signals and `[capacity - sentinel_reserve, capacity)` exclusively for
/// physical sentinels; stale expired bundles are evicted deterministically ahead of insertion.
#[derive(Clone, Debug)]
pub struct StoreCarryQueue<T> {
    capacity: usize,
    shed_threshold: usize,
    sentinel_reserve: usize,
    min_expiry_epoch: u64,
    items: VecDeque<PriorityBundle<T>>,
}

impl<T: PartialEq> PartialEq for StoreCarryQueue<T> {
    fn eq(&self, other: &Self) -> bool {
        self.capacity == other.capacity
            && self.shed_threshold == other.shed_threshold
            && self.sentinel_reserve == other.sentinel_reserve
            && self.items == other.items
    }
}

impl<T: Eq> Eq for StoreCarryQueue<T> {}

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
            sentinel_reserve: 0,
            min_expiry_epoch: u64::MAX,
            items: VecDeque::with_capacity(capacity),
        })
    }

    /// Creates a bounded DTN custody queue reserving `sentinel_reserve` slots exclusively for
    /// [`BundlePriority::PhysicalSentinel`] signals so discretionary alerts cannot starve `TTS <= TTR`.
    pub fn new_with_reserve(
        capacity: usize,
        shed_threshold: usize,
        sentinel_reserve: usize,
    ) -> Result<Self, CrdtError> {
        if sentinel_reserve == 0 || capacity <= sentinel_reserve {
            return Err(CrdtError::InvalidDomain(
                "StoreCarryQueue requires sentinel_reserve >= 1 and capacity > sentinel_reserve",
            ));
        }
        let non_sentinel_cap = capacity - sentinel_reserve;
        if shed_threshold == 0 || shed_threshold > non_sentinel_cap {
            return Err(CrdtError::InvalidDomain(
                "StoreCarryQueue requires 1 <= shed_threshold <= capacity - sentinel_reserve",
            ));
        }
        Ok(Self {
            capacity,
            shed_threshold,
            sentinel_reserve,
            min_expiry_epoch: u64::MAX,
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
        if now_epoch <= self.min_expiry_epoch {
            return 0;
        }
        let before = self.items.len();
        self.items.retain(|b| b.expiry_epoch >= now_epoch);
        self.min_expiry_epoch = self
            .items
            .iter()
            .map(|b| b.expiry_epoch)
            .min()
            .unwrap_or(u64::MAX);
        before - self.items.len()
    }

    /// Enqueues `bundle` at `now_epoch`, shedding expired entries first and enforcing
    /// non-preemptible [`BundlePriority::PhysicalSentinel`] reserve headroom.
    pub fn enqueue_priority(
        &mut self,
        bundle: PriorityBundle<T>,
        now_epoch: u64,
    ) -> Result<(), CrdtError> {
        self.purge_expired(now_epoch);
        if bundle.expiry_epoch < now_epoch {
            return Err(CrdtError::InvalidDomain("bundle already expired"));
        }
        let non_sentinel_cap = self.capacity - self.sentinel_reserve;
        let non_sentinel_count = self
            .items
            .iter()
            .filter(|b| b.priority != BundlePriority::PhysicalSentinel)
            .count();

        match bundle.priority {
            BundlePriority::Routine => {
                if self.items.len() >= self.shed_threshold || non_sentinel_count >= non_sentinel_cap {
                    return Err(CrdtError::CapacityFull);
                }
            }
            BundlePriority::DiscretionaryUrgent => {
                if non_sentinel_count >= non_sentinel_cap || self.items.len() >= self.capacity {
                    if let Some(idx) = self
                        .items
                        .iter()
                        .position(|b| b.priority == BundlePriority::Routine)
                    {
                        let _ = self.items.remove(idx);
                    } else {
                        return Err(CrdtError::CapacityFull);
                    }
                }
            }
            BundlePriority::PhysicalSentinel => {
                if self.items.len() >= self.capacity {
                    if let Some(idx) = self
                        .items
                        .iter()
                        .position(|b| b.priority == BundlePriority::Routine)
                        .or_else(|| {
                            self.items
                                .iter()
                                .position(|b| b.priority == BundlePriority::DiscretionaryUrgent)
                        })
                    {
                        let _ = self.items.remove(idx);
                    } else {
                        return Err(CrdtError::CapacityFull);
                    }
                }
            }
        }
        self.min_expiry_epoch = self.min_expiry_epoch.min(bundle.expiry_epoch);
        self.items.push_back(bundle);
        Ok(())
    }

    /// Enqueues a legacy [`StoreCarryBundle`] at `now_epoch` (`urgent: true` maps to
    /// [`BundlePriority::DiscretionaryUrgent`], preserving sentinel reserve headroom).
    pub fn enqueue(&mut self, bundle: StoreCarryBundle<T>, now_epoch: u64) -> Result<(), CrdtError> {
        self.enqueue_priority(
            PriorityBundle {
                payload: bundle.payload,
                expiry_epoch: bundle.expiry_epoch,
                priority: if bundle.urgent {
                    BundlePriority::DiscretionaryUrgent
                } else {
                    BundlePriority::Routine
                },
            },
            now_epoch,
        )
    }

    /// Pops the next non-expired [`PriorityBundle`], always prioritizing
    /// [`BundlePriority::PhysicalSentinel`] ahead of discretionary urgent and routine items.
    pub fn pop_ready_priority(&mut self, now_epoch: u64) -> Option<PriorityBundle<T>> {
        self.purge_expired(now_epoch);
        let popped = if let Some(idx) = self
            .items
            .iter()
            .position(|b| b.priority == BundlePriority::PhysicalSentinel)
        {
            self.items.remove(idx)
        } else if self.items.len() >= self.shed_threshold {
            if let Some(idx) = self
                .items
                .iter()
                .position(|b| b.priority == BundlePriority::DiscretionaryUrgent)
            {
                self.items.remove(idx)
            } else {
                self.items.pop_front()
            }
        } else {
            self.items.pop_front()
        };
        if self.items.is_empty() {
            self.min_expiry_epoch = u64::MAX;
        }
        popped
    }

    /// Pops the oldest non-expired bundle, preferring urgent signals when saturated at or above
    /// `shed_threshold`.
    pub fn pop_ready(&mut self, now_epoch: u64) -> Option<StoreCarryBundle<T>> {
        self.pop_ready_priority(now_epoch).map(|b| StoreCarryBundle {
            payload: b.payload,
            expiry_epoch: b.expiry_epoch,
            urgent: b.priority != BundlePriority::Routine,
        })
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

    #[test]
    fn dtn_validation_utilization_eviction_and_expiry_paths() {
        assert!(matches!(StoreCarryQueue::<u8>::new(0, 1), Err(CrdtError::InvalidDomain(_))));
        assert!(matches!(StoreCarryQueue::<u8>::new(2, 0), Err(CrdtError::InvalidDomain(_))));
        assert!(matches!(StoreCarryQueue::<u8>::new(2, 3), Err(CrdtError::InvalidDomain(_))));

        let mut q = StoreCarryQueue::new(2, 1).expect("valid");
        assert!(q.is_empty());
        assert_eq!(q.len(), 0);
        assert_eq!(q.utilization_millionths(), Ok(0));

        // Already expired bundle is refused.
        assert!(matches!(
            q.enqueue(StoreCarryBundle { payload: 1_u8, expiry_epoch: 4, urgent: false }, 5),
            Err(CrdtError::InvalidDomain(_))
        ));

        // Fill capacity=2 with 1 routine + 1 urgent; then a 2nd urgent evicts the routine item.
        q.enqueue(StoreCarryBundle { payload: 10, expiry_epoch: 20, urgent: false }, 5).unwrap();
        assert!(!q.is_empty());
        assert_eq!(q.len(), 1);
        assert_eq!(q.utilization_millionths(), Ok(500_000));

        q.enqueue(StoreCarryBundle { payload: 20, expiry_epoch: 20, urgent: true }, 5).unwrap();
        assert_eq!(q.utilization_millionths(), Ok(UNIT));

        q.enqueue(StoreCarryBundle { payload: 30, expiry_epoch: 20, urgent: true }, 5).unwrap();
        assert_eq!(q.len(), 2);

        // Once all slots are urgent, another urgent bundle hits CapacityFull.
        assert_eq!(
            q.enqueue(StoreCarryBundle { payload: 40, expiry_epoch: 20, urgent: true }, 5),
            Err(CrdtError::CapacityFull)
        );

        // Pop urgent items, then test routine pop_front when below shed_threshold=2.
        assert_eq!(q.pop_ready(5).map(|b| b.payload), Some(20));
        assert_eq!(q.pop_ready(5).map(|b| b.payload), Some(30));
        assert_eq!(q.pop_ready(5), None);

        let mut q2 = StoreCarryQueue::new(2, 2).expect("valid");
        q2.enqueue(StoreCarryBundle { payload: 7, expiry_epoch: 10, urgent: false }, 1).unwrap();
        q2.enqueue(StoreCarryBundle { payload: 8, expiry_epoch: 10, urgent: false }, 1).unwrap();
        // Saturated at shed_threshold=2 with no urgent bundles -> falls through to pop_front.
        assert_eq!(q2.pop_ready(1).map(|b| b.payload), Some(7));
        assert_eq!(q2.pop_ready(11), None);
    }

    #[test]
    fn sentinel_reserve_cannot_be_starved_by_discretionary_urgent_flood() {
        assert!(matches!(
            StoreCarryQueue::<u8>::new_with_reserve(3, 1, 0),
            Err(CrdtError::InvalidDomain(_))
        ));
        assert!(matches!(
            StoreCarryQueue::<u8>::new_with_reserve(2, 1, 2),
            Err(CrdtError::InvalidDomain(_))
        ));
        assert!(matches!(
            StoreCarryQueue::<u8>::new_with_reserve(3, 3, 1),
            Err(CrdtError::InvalidDomain(_))
        ));

        let mut q = StoreCarryQueue::new_with_reserve(4, 2, 1).expect("valid reserve queue");
        // Fill non-sentinel cap (3) with DiscretionaryUrgent flood.
        for payload in [10_u8, 20, 30] {
            q.enqueue_priority(
                PriorityBundle {
                    payload,
                    expiry_epoch: 50,
                    priority: BundlePriority::DiscretionaryUrgent,
                },
                1,
            )
            .expect("within non-sentinel cap");
        }
        // 4th DiscretionaryUrgent MUST be rejected rather than eating the sentinel reserve.
        assert_eq!(
            q.enqueue_priority(
                PriorityBundle {
                    payload: 40,
                    expiry_epoch: 50,
                    priority: BundlePriority::DiscretionaryUrgent,
                },
                1,
            ),
            Err(CrdtError::CapacityFull)
        );
        // PhysicalSentinel MUST still be admitted and popped ahead of DiscretionaryUrgent!
        q.enqueue_priority(
            PriorityBundle {
                payload: 255,
                expiry_epoch: 50,
                priority: BundlePriority::PhysicalSentinel,
            },
            1,
        )
        .expect("sentinel reserve guaranteed");
        assert_eq!(q.pop_ready_priority(1).map(|b| b.payload), Some(255));
        assert_eq!(q.pop_ready_priority(1).map(|b| b.payload), Some(10));
    }
}
