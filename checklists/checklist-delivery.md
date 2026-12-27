---
id: CHK-0012
name: checklist-delivery
description: Observability, deployment readiness, CI/CD pipeline design, deployment verification
categories: [32, 37, 48, 51]
scopes: [infra, backend]
always-load: false
triggers: [deploy, observability, logging, metrics, pipeline, release]
tags: [infrastructure, observability]
enforced-by: [hooks/workflow-guard.py]
version: 1.0.0
---

# Delivery Checklist

Covers getting a change into production and seeing it work there: observability, deployment readiness, pipelines and post-deploy verification. Load it for infrastructure, CI and backend changes that ship to an environment. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** confirm the change can be observed and rolled back before declaring done.
- **`/review`:** check each item against the diff.
- **`/assessment`:** check the pipeline, telemetry and rollout process of the implementation.

Category 51 applies only after the change is deployed.

## Categories

### 32. Observability

- [ ] Structured JSON logging with required fields such as level, message, timestamp, requestId, or service?
- [ ] Log levels correct such as error for failures, warn for handled-but-unexpected, or info for business events?
- [ ] Correlation ID, requestId propagated across all service calls via `X-Request-Id` header?
- [ ] No sensitive data logged, passwords, tokens, PII? Redaction patterns applied?
- [ ] No logging inside tight loops?
- [ ] Health check endpoints present: liveness, process alive, no deps + readiness, all deps reachable with latency?
- [ ] Metrics for request rate, error rate, latency at p50, p95, and p99, and saturation?
- [ ] Metric labels low-cardinality such as never user IDs, request IDs, or timestamps?
- [ ] Distributed tracing: W3C Trace Context headers, spans for inbound/outbound calls, DB queries, and queue ops?
- [ ] Alerts on symptoms, not causes? Tied to SLO violations? Runbook links on every alert?
- [ ] SLIs defined, availability, latency, error rate? SLOs set based on measured data, not guesses?
- [ ] Error budget tracked? Reliability prioritized over features when budget is spent?
- [ ] Every alert has a runbook with: what it means, how to diagnose, how to mitigate, and who to escalate to?
- [ ] Distributed debugging path documented? Given a requestId, can an engineer trace the full request across services?
- [ ] On-call handoff includes: known fragile areas, recent incidents, pending deployments, and alert context?
- [ ] Business metrics instrumented? Conversion rates, feature adoption, funnel drop-off tracked alongside technical metrics.
- [ ] A/B test observability? Experiment assignment logged, metrics split by variant, statistical significance tracked.
- [ ] Incident severity classification defined? SEV1-SEV4 with response time expectations and escalation paths.
- [ ] Communication protocol during incidents? Status page updates, stakeholder notifications, war room coordination.
- [ ] Blameless postmortem conducted within 48h of SEV1/SEV2? Timeline, root cause, contributing factors, action items with owners.

**Reference:** [`standards/observability.md`](../standards/observability.md)

### 37. Deployment Readiness

- [ ] Backward compatibility: old and new versions coexist during rollout via rolling update, blue/green, or canary?
- [ ] Database migrations run before deployment? Old code works with new schema?
- [ ] Safe migration patterns used: nullable columns first, no renames or type changes in one step?
- [ ] Liveness probe: returns 200 if process is running, no dependency checks?
- [ ] Readiness probe: returns 200 only when all critical dependencies are reachable?
- [ ] Graceful shutdown: stop accepting new requests, finish in-flight within timeout, then exit?
- [ ] Feature flags for user-facing behavior changes that need gradual rollout?
- [ ] Rollback plan: can revert deployment without data loss or manual intervention?
- [ ] No hardcoded config: all environment-specific values from env vars or config service?
- [ ] Canary promotion criteria defined? Metrics checked before widening rollout such as error rate, latency, or business KPIs?
- [ ] Rollback tested, not just planned? The rollback path has been exercised at least once?
- [ ] Deployment frequency sustainable? Can the team ship this change independently without coordinating with other teams?

**Reference:** [`standards/distributed-systems.md`](../standards/distributed-systems.md) covering Zero-Downtime Deployments, [`standards/database.md`](../standards/database.md) covering Safe Migrations

### 48. CI/CD Pipeline Design

- [ ] Pipeline stages ordered by feedback speed? Lint and static analysis first, deploy last.
- [ ] Artifact built once and promoted through environments? No rebuilding for production.
- [ ] Artifacts tagged with git SHA? No `latest` as a deployment strategy.
- [ ] Artifacts signed and verified before deployment?
- [ ] Environment promotion strategy explicit? Push-based, GitOps, or manual promotion?
- [ ] Progressive delivery configured? Canary with auto-promote/rollback based on metrics, feature flags, or dark launching.
- [ ] Pipeline security: secrets injected at runtime, not in repo or build logs? Least-privilege credentials per stage.
- [ ] DORA metrics tracked? Deployment frequency, lead time, change failure rate, MTTR.
- [ ] Rollback automated or one-click? Not a multi-step manual process.
- [ ] Every job runs on the newest GA Ubuntu LTS label? No macOS runner and no `-latest` label.
- [ ] `step-security/harden-runner` is the first step of every job?
- [ ] `actions/*` and `github/*` pinned to a version tag, every third-party action to a full commit SHA with the version in a trailing comment?
- [ ] Every `push` or `pull_request` workflow has a top-level `concurrency` group with `cancel-in-progress: true`?
- [ ] CI calls the same Makefile or package-script targets as the local gate, and the local gate ran from a fresh clone of the commit with locked installs?

**Reference:** [`standards/infrastructure.md`](../standards/infrastructure.md) covering CI/CD Pipeline Design

### 51. Deployment Verification

**Applies when:** the change is merged and deployed. Verify the deployed code works in production.

- [ ] Health endpoint returns 200 after deployment
- [ ] Key user flows verified in production such as login, core feature, or checkout
- [ ] Error rate compared against pre-deploy baseline, no increase
- [ ] No new console errors or warnings in browser
- [ ] Performance metrics, response time, LCP within acceptable range vs baseline
- [ ] Rollback plan documented and verified such as revert commit identified, or rollback command ready
- [ ] Deployment logs clean, no warnings or deprecation notices
- [ ] Database migrations applied successfully. If applicable

**Reference:** `/deploy` skill.

## Neighbours

| Concern | Owner |
|---------|-------|
| Zero-downtime migrations | [`checklist-schema-change.md`](checklist-schema-change.md) |
| Infrastructure as code and containers | [`checklist-infrastructure.md`](checklist-infrastructure.md) |

## Related Standards

- [`standards/observability.md`](../standards/observability.md): logging, metrics and tracing
- [`standards/opentelemetry.md`](../standards/opentelemetry.md): OpenTelemetry specifics
- [`standards/infrastructure.md`](../standards/infrastructure.md): CI/CD pipeline design
- [`standards/distributed-systems.md`](../standards/distributed-systems.md): zero-downtime deployment
