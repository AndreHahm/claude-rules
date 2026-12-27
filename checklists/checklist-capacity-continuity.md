---
id: CHK-0014
name: checklist-capacity-continuity
description: Capacity planning, cost awareness, backups and recovery, disaster recovery, vendor and third-party risk
categories: [40, 42, 63, 64, 68]
scopes: [infra, backend]
always-load: false
triggers: [capacity, cost, backup, "disaster recovery", vendor, scaling]
tags: [reliability, infrastructure]
enforced-by: []
version: 1.0.0
---

# Capacity and Continuity Checklist

Covers whether a system can grow, afford itself and survive loss: capacity, cost, backups, disaster recovery and vendor risk. Load it for infrastructure work, new data stores and new vendors. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** state the capacity and cost effect of a change that adds load or a store.
- **`/review`:** check each item against the diff.
- **`/assessment`:** check the forecasts, backup tests and recovery plan of the implementation.

Category 68 is skipped when no vendor is added or changed.

## Categories

### 40. Capacity Planning

- [ ] Storage growth rate estimated? Data volume projected for 1 year, 3 years.
- [ ] Read/write ratio understood? Informs caching strategy, replica topology, and index design.
- [ ] Bottleneck identified? CPU-bound, memory-bound, I/O-bound, or network-bound under expected load.
- [ ] Horizontal scaling path exists? No single-instance assumptions baked into the design, local file storage, in-memory state, sticky sessions.
- [ ] Hot spots identified? Uneven distribution of load across partitions, shards, or instances.
- [ ] Data retention and archival strategy defined? Old data moved to cold storage or deleted on schedule.
- [ ] Connection and thread pool limits sized for expected concurrency, with headroom for spikes?
- [ ] Cost of the current design at 10x scale estimated? No surprise bills from unbounded resources.
- [ ] Auto-scaling validated under load? Scale-up and scale-down behavior tested, not just configured.
- [ ] Storage IOPS and throughput sized for peak? Capacity and performance under concurrent access.

#### Forecast

- [ ] Growth model exists for users, requests, and storage
- [ ] Capacity headroom of at least 30% for traffic spikes
- [ ] Load test confirms peak forecast plus 50% margin

#### Scaling triggers

- [ ] Auto-scaling rules tied to a leading indicator such as queue depth, or latency p95
- [ ] Scale-up faster than scale-down to avoid thrashing
- [ ] Manual override available for unusual events

#### Cost versus capacity

- [ ] Reserved or committed capacity used for predictable baseline
- [ ] On-demand capacity for spikes
- [ ] Capacity unused at 50% review for downsizing

**Reference:** [`standards/database.md`](../standards/database.md) covering Connection Management, NoSQL Key Design, [`standards/resilience.md`](../standards/resilience.md) covering Back Pressure, [`standards/infrastructure.md`](../standards/infrastructure.md) covering Cloud Architecture

### 42. Cost Awareness

- [ ] Query cost understood? Expensive queries identified and optimized or cached.
- [ ] Compute right-sized? Instance types, Lambda memory, and container resources match actual usage, not guesses.
- [ ] Storage tiers used appropriately? Hot data on fast storage, cold data on archive, S3 IA, Glacier, equivalent.
- [ ] Batch vs real-time chosen deliberately? Real-time processing only when the use case requires it.
- [ ] Egress costs considered? Cross-region and cross-AZ traffic minimized. CDN for static assets.
- [ ] Cache ROI positive? The cost of the cache infrastructure is less than the cost of hitting the origin.
- [ ] Unused resources cleaned up? No orphaned volumes, snapshots, or idle load balancers accumulating charges.
- [ ] Cost alerts configured? Budget thresholds with notifications before spending spirals.

**Reference:** [`standards/caching.md`](../standards/caching.md) covering When to Cache, [`standards/database.md`](../standards/database.md) covering Query Optimization

### 63. Backups and Recovery

#### Frequency

- [ ] Backup interval matches the recovery point objective. RPO
- [ ] Continuous WAL archiving for any database with RPO under 1 hour
- [ ] Application-level snapshots when database backup is insufficient

#### Verification

- [ ] Backups restored to a clean environment at least monthly
- [ ] Restore time tested against the recovery time objective. RTO
- [ ] Backup integrity, checksum or hash verified before declaring success

#### Storage

- [ ] Backups encrypted at rest
- [ ] Off-site copies in a separate region or cloud account
- [ ] Retention policy documented and enforced

### 64. Disaster Recovery

#### Plan

- [ ] DR plan exists and names a recovery owner per service
- [ ] Tabletop exercise run every 6 months
- [ ] Runbook for the last-known-good restore is current

#### Failover

- [ ] Primary and secondary regions tested for failover end-to-end
- [ ] DNS, certificates, and IAM roles function in the secondary region
- [ ] Data replication lag monitored with alerts

#### Recovery

- [ ] Application can boot from backup within RTO
- [ ] Customer notification template ready for an extended outage
- [ ] Post-incident review captures what was lost and why

### 68. Vendor and Third-Party Risk

#### Selection

- [ ] Vendor evaluated on security posture, certifications, SOC 2, ISO 27001, uptime SLA
- [ ] Data processing agreement signed before sending personal data
- [ ] Sub-processor list reviewed and tracked

#### Operational

- [ ] Vendor outage runbook documented such as graceful degradation, or fallback
- [ ] Vendor SLA metrics tracked against contractual targets
- [ ] Renewal calendar prevents auto-renewal of underperforming vendors

#### Exit

- [ ] Data export format documented and tested
- [ ] Migration path to an alternative vendor estimated
- [ ] Vendor lock-in, proprietary protocols, custom data formats flagged in ADR

## Neighbours

| Concern | Owner |
|---------|-------|
| Multi-region failover | [`checklist-infrastructure.md`](checklist-infrastructure.md) |
| Load management and degradation | [`checklist-resilience.md`](checklist-resilience.md) |

## Related Standards

- [`standards/database.md`](../standards/database.md): connection management and storage sizing
- [`standards/cost-awareness.md`](../standards/cost-awareness.md): cost rules behind category 42
- [`standards/sre-practices.md`](../standards/sre-practices.md): backups, recovery and capacity practice
