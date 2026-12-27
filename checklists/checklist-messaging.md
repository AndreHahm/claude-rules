---
id: CHK-0010
name: checklist-messaging
description: Idempotency and deduplication, saga and cross-service coordination, event ordering and delivery guarantees, async processing resilience, event-driven architecture
categories: [18, 26, 27, 36, 57]
scopes: [events, webhook]
always-load: false
triggers: [idempotency, event, queue, webhook, saga, outbox]
tags: [messaging, concurrency]
enforced-by: [hooks/idempotency-guard.py, hooks/dedup-store-guard.py]
version: 1.0.0
---

# Messaging Checklist

Covers work that crosses a queue, an event or a webhook: idempotency, coordination, ordering and delivery. Load it for event handlers, queue consumers, publishers and webhooks. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** trace every idempotency key from source to storage to retry.
- **`/review`:** check each item against the diff.
- **`/assessment`:** check the delivery guarantees and failure handling of the implementation.

Category 26 is skipped when no transaction spans more than one service.

## Categories

### 18. Idempotency and Deduplication

- [ ] Every write operation, API, event handler, database safe to execute twice with the same input?
- [ ] Guard mechanism identified per layer?
  - API: `Idempotency-Key` header with cached response
  - Event handler: dedup by message ID before processing
  - Database: upsert, `ON CONFLICT DO NOTHING`, or conditional expression
  - State machine: check current state before transitioning
- [ ] Natural deduplication key identified such as request ID, event ID, or user+action+date?
- [ ] Dedup state stored durably, database, not in-memory? Survives restarts?
- [ ] Dedup window, TTL exceeds maximum retry/redelivery time?
- [ ] POST endpoints that create resources support `Idempotency-Key` header?

#### Idempotency key trace-through (MANDATORY for webhooks, event handlers, and async processors)

Do not check these items by reading the code in isolation. Trace the key from source to storage to retry.

- [ ] **Key derivation traced.** What exact input produces the idempotency key? Write it down: `key = f of timestamp and body` or `key = header value`. If the key is derived from request metadata, timestamp, nonce, signature, it changes on every retry by the external system. This is a broken idempotency mechanism that only catches network-level duplicates, not application-level retries
- [ ] **Key stability across retries verified.** Simulate the external system retrying: does the retry produce the same key? If the external system re-signs with a new timestamp, the derived key changes. If the external system sends a stable idempotency header, verify the code uses it. If neither is guaranteed, the idempotency key must be derived from semantically stable fields, email + sorted promotion codes, user ID + action type + date not from transport metadata
- [ ] **Key-consumed-before-completion recovery verified.** If the idempotency key is stored in Redis/DB before the protected operation completes, trace what happens when the operation fails after key storage. Is the key deleted on transient failure so retries can proceed? Is the key preserved on permanent failure to prevent re-execution? If the external system retries with a different, transport-derived key, does the retry bypass the consumed key entirely?
- [ ] **Multi-step mutation atomicity verified.** If the idempotent operation has multiple steps, void old data, create new data, are all steps in a single transaction? If step 2 fails after step 1 succeeded, is the state recoverable? A consumed idempotency key + partially completed mutation = permanently corrupted state if retries are blocked
- [ ] **Concurrent delivery with different keys verified.** If two deliveries for the same logical event arrive with different idempotency keys, different timestamps, different request IDs, do they both pass the dedup check? If yes, is there a secondary guard, per-entity mutex, database constraint that prevents double-processing?

- [ ] **Concurrent same-key requests do not both execute.** The loser receives a 409 or waits for the winner's stored response. The claim is an insert against a primary key, never a read followed by an insert
- [ ] **A reused key with a different body is rejected.** The stored request fingerprint is compared, and a mismatch returns 422 rather than replaying a response for work that never ran
- [ ] **The stored record can reproduce the original response.** Status code and body, not only the resource ID
- [ ] **The TTL exceeds the caller's full retry window.** Payment webhooks commonly re-send for three days; a 24-hour window permits a duplicate on day two

**Reference:** [`standards/code-style.md`](../standards/code-style.md) covering Data Safety, [`standards/idempotency.md`](../standards/idempotency.md) covering key sourcing, fingerprints, storage, and replay, [`standards/resilience.md`](../standards/resilience.md) covering the overview

### 26. Saga and Cross-Service Coordination

- [ ] Multi-service transactions use the saga pattern, not distributed transactions or 2PC?
- [ ] Each saga step has an explicit compensating action?
- [ ] Compensating actions are idempotent?
- [ ] Saga state persisted durably, can resume after crash?
- [ ] Saga timeout defined, compensation triggered if exceeded?
- [ ] Database write + event publish uses outbox pattern, single transaction?
- [ ] Outbox delivery mechanism chosen such as polling, CDC, or log tailing?
- [ ] No dual writes, DB + message broker in separate operations?

**Reference:** [`standards/distributed-systems.md`](../standards/distributed-systems.md) covering Saga Pattern, Outbox Pattern

### 27. Event Ordering and Delivery Guarantees

- [ ] Delivery guarantee chosen explicitly such as at-most-once, at-least-once, or exactly-once?
- [ ] At-least-once delivery paired with idempotent consumers?
- [ ] Ordering scope chosen such as per-entity, global, causal, or none?
- [ ] Partition key set for per-entity ordering such as Kafka partition key, or SQS FIFO group ID?
- [ ] Out-of-order events handled such as version check, last-write-wins, or buffer and reorder?
- [ ] Consumers handle message redelivery without duplicate side effects?

**Reference:** [`standards/distributed-systems.md`](../standards/distributed-systems.md) covering Event Ordering and Delivery Guarantees

### 36. Async Processing Resilience

- [ ] Dead letter queue configured on every queue and event source mapping?
- [ ] `maxReceiveCount` set based on retry policy, typically 3-5?
- [ ] Partial batch failures reported: return individual failure IDs so successful messages are not redelivered?
- [ ] DLQ depth monitored with alerts? Messages in DLQ mean data is not being processed.
- [ ] Reprocessing path built: DLQ messages can be replayed after root cause fix?
- [ ] Consumer processes each item independently? One failure does not abort the batch?
- [ ] Per-item success/failure tracked and reported?
- [ ] State consistent after partial failure, compensating actions or rollback?
- [ ] Background jobs have execution timeout with cleanup?
- [ ] Message visibility timeout aligned with expected processing time?

**Reference:** [`standards/resilience.md`](../standards/resilience.md) covering Dead Letter Queues, Partial Failure, Timeouts

### 57. Event-Driven Architecture

**Applies when:** implementing message-based or event-driven systems.

- [ ] All event handlers are idempotent with deduplication by event ID
- [ ] Event schemas versioned with backward-compatible handlers
- [ ] Partition keys use aggregate or entity IDs for ordering guarantees
- [ ] Failed events routed to dead-letter queues, never silently dropped
- [ ] Consumer lag monitored with alerts when exceeding threshold
- [ ] Outbox pattern used for transactional event publishing

**Reference:** [`standards/message-queues.md`](../standards/message-queues.md), [`standards/distributed-systems.md`](../standards/distributed-systems.md) covering Outbox Pattern, Event Ordering and Delivery Guarantees.

## Neighbours

| Concern | Owner |
|---------|-------|
| Retry and circuit breakers | [`checklist-resilience.md`](checklist-resilience.md) |
| Concurrent delivery and locks | [`checklist-concurrency.md`](checklist-concurrency.md) |

## Related Standards

- [`standards/idempotency.md`](../standards/idempotency.md): key sourcing, fingerprints, storage and replay
- [`standards/message-queues.md`](../standards/message-queues.md): queue and consumer rules
- [`standards/distributed-systems.md`](../standards/distributed-systems.md): sagas, outbox and delivery guarantees
