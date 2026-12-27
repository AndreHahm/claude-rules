---
id: CHK-0013
name: checklist-infrastructure
description: Infrastructure as code, networking and service discovery, container orchestration, cloud architecture, multi-region
categories: [45, 46, 47, 49, 66]
scopes: [infra]
always-load: false
triggers: [terraform, kubernetes, docker, network, cloud, region]
tags: [infrastructure]
enforced-by: [hooks/dockerfile-compose-quality.py, hooks/terraform-workspace-guard.py]
version: 1.0.0
---

# Infrastructure Checklist

Covers the platform a system runs on: infrastructure code, networking, containers, cloud architecture and multi-region setups. Load it for Dockerfile, Terraform, Kubernetes and cloud config changes. The routing tables are in [`README.md`](README.md).

## How to Apply

- **Completion gates:** plan or dry-run every infrastructure change before declaring done.
- **`/review`:** check each item against the diff.
- **`/assessment`:** check the platform design and region strategy of the implementation.

Category 66 is skipped for a single-region system.

## Categories

### 45. Infrastructure as Code

- [ ] All infrastructure defined in code, Terraform, Pulumi, CloudFormation? No manually provisioned resources?
- [ ] Provisioning idempotent? Running the same code twice produces the same infrastructure with no orphaned resources.
- [ ] State managed remotely with locking? No local state files for shared infrastructure.
- [ ] State isolation: separate state per environment and per service? One blast radius per state file.
- [ ] Immutable infrastructure: dependencies baked into images, instances replaced not patched?
- [ ] Environment parity: dev, staging, production from the same templates with environment-specific variables?
- [ ] Drift detection automated? Scheduled `plan` runs alert on manual changes to infrastructure.
- [ ] Modules versioned and pinned? No unintentional module updates during apply.
- [ ] Secrets not stored in IaC state or templates? Sensitive values from a vault or secrets manager.
- [ ] Plan reviewed before apply? No blind applies in production.

**Reference:** [`standards/infrastructure.md`](../standards/infrastructure.md) covering Infrastructure as Code

### 46. Networking and Service Discovery

- [ ] Service discovery mechanism chosen? DNS-based, client-side, server-side LB, or service mesh?
- [ ] Load balancing algorithm appropriate? Round-robin for stateless, least-connections for variable duration, consistent hashing for stateful.
- [ ] DNS TTL configured for failover requirements? Low enough for fast failover, not so low it hammers DNS.
- [ ] mTLS between services? Service-to-service traffic encrypted, not relying on network trust.
- [ ] Network policies / security groups follow least privilege? Default deny, explicit allow only for required traffic.
- [ ] VPC / subnet design isolates tiers? Public, private, and data subnets. Databases never in public subnets.
- [ ] CDN configured for static assets and cacheable responses? Cache invalidation strategy defined.
- [ ] Ingress and egress controls defined? Known set of external endpoints. Unexpected egress investigated.

**Reference:** [`standards/infrastructure.md`](../standards/infrastructure.md) covering Networking and Service Discovery

### 47. Container Orchestration

- [ ] Resource requests and limits set on every container? Requests based on actual usage, limits with headroom for peaks.
- [ ] Horizontal pod autoscaling configured? Metric, CPU, custom chosen, min/max replicas set, cooldown tuned.
- [ ] Pod disruption budgets defined? Minimum available during voluntary disruptions, node drain, upgrade.
- [ ] Anti-affinity spreads replicas across nodes and availability zones? No single-point-of-failure co-location.
- [ ] Rolling update strategy tuned? maxUnavailable and maxSurge set for zero-downtime deploys.
- [ ] Health probes configured correctly? Liveness, restart on hang, readiness, remove from LB on unready, startup, slow-starting apps.
- [ ] Graceful shutdown: preStop hook, terminationGracePeriodSeconds long enough to drain connections?
- [ ] Resource quotas and limit ranges per namespace? One team cannot consume the entire cluster.
- [ ] Sidecar pattern used for cross-cutting concerns such as mesh proxy, log collector, or secrets injector?

**Reference:** [`standards/infrastructure.md`](../standards/infrastructure.md) covering Container Orchestration

### 49. Cloud Architecture

- [ ] Multi-region strategy chosen? Single, active-passive, or active-active? Trade-offs, cost, complexity, RTO understood.
- [ ] Blast radius contained at infrastructure level? Account/project isolation per environment and workload class.
- [ ] AZ-independent? Losing one availability zone does not degrade service. Resources spread across 2+ AZs.
- [ ] Cell-based architecture where appropriate? Independent cells by geography, customer segment, or shard.
- [ ] Service quotas known and monitored? Hitting a cloud provider limit in production is an outage.
- [ ] Auto-scaling validated? Scale-up and scale-down tested under load. Predictive scaling for known patterns.
- [ ] DDoS mitigation: WAF, rate limiting at edge, cloud-native shield on public load balancers?
- [ ] Data residency requirements met? Storage and processing regions comply with regulations, GDPR, LGPD.
- [ ] Cost allocation tags on all resources? Environment, team, service, cost center.
- [ ] Reserved capacity or savings plans for stable workloads? Spot/preemptible for fault-tolerant jobs.

**Reference:** [`standards/infrastructure.md`](../standards/infrastructure.md) covering Cloud Architecture

### 66. Multi-Region

#### Data Locality

- [ ] User data stored in the region matching their locale or compliance requirement
- [ ] Cross-region replication topology documented
- [ ] Read paths prefer local region; writes route to primary

#### Latency

- [ ] Inter-region calls minimized; cross-region in the request path is rare
- [ ] DNS routes users to the nearest healthy region
- [ ] Cache layers regional, not global

#### Failover

- [ ] Region failure does not lose committed writes. Sync replication or accept RPO
- [ ] Read replicas in secondary regions stay current within RPO
- [ ] Backups exist in a region separate from the primary

## Neighbours

| Concern | Owner |
|---------|-------|
| Pipelines and deployment | [`checklist-delivery.md`](checklist-delivery.md) |
| Disaster recovery and backups | [`checklist-capacity-continuity.md`](checklist-capacity-continuity.md) |
| Infrastructure security | [`checklist-security.md`](checklist-security.md) |

## Related Standards

- [`standards/infrastructure.md`](../standards/infrastructure.md): IaC, networking, containers and cloud architecture
- [`standards/container-security.md`](../standards/container-security.md): container hardening
- [`standards/terraform-testing.md`](../standards/terraform-testing.md): Terraform tests
- [`standards/twelve-factor.md`](../standards/twelve-factor.md): twelve-factor configuration
