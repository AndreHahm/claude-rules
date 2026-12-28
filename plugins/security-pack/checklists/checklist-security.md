---
id: CHK-0006
name: checklist-security
description: Security, security and access control, LLM trust boundary, supply chain security, cybersecurity baseline
categories: [2, 33, 53, 56, 75]
scopes: [auth, api, backend, deps, llm, webhook, config]
always-load: true
triggers: [security, auth, secret, injection, dependency, llm, csp, tls]
tags: [security]
enforced-by: [hooks/secret-scanner.py, hooks/package-manager-guard.py, hooks/env-file-guard.py]
version: 1.0.0
---

# Security Checklist

Covers threats to the system: input handling, access control, secrets, LLM output, the supply chain and the cybersecurity baseline. Always loaded, and checked in depth for auth, API, dependency, LLM, webhook and config changes. The routing tables are in [`README.md`](https://github.com/AndreHahm/claude-rules/blob/main/checklists/README.md).

## How to Apply

- **Completion gates:** check every new input, route, secret and dependency in the change.
- **`/review`:** check each item against the diff.
- **`/assessment`:** check the access control, secret handling and dependency policy of the implementation.

Category 53 is skipped when no LLM output is processed. Category 56 is skipped when no dependency changed.

## Categories

### 2. Security

- [ ] Full OWASP top 10 lens applied: injection, broken auth, sensitive data exposure, XXE, broken access control, misconfig, XSS, insecure deserialization, known vulnerable components, insufficient logging
- [ ] No secrets, tokens, or credentials in the diff
- [ ] Auth and authorization enforced on every new route. No IDOR
- [ ] Input validated and sanitized at every system boundary
- [ ] No sensitive data in responses, logs, or error messages
- [ ] No open redirects from user-controlled URLs
- [ ] No SSRF: server-side fetches validate destination against allowlist
- [ ] CSRF protection on state-changing endpoints

### 33. Security and Access Control

#### Injection and input handling
- [ ] SQL injection: all queries parameterized or using ORM? No string concatenation in queries?
- [ ] XSS: all user input escaped before rendering? Framework auto-escaping not bypassed?
- [ ] Command injection: no user input passed to `exec`, `spawn`, or shell commands without sanitization?
- [ ] Path traversal: no user input used in file paths without validation? `../` sequences blocked?
- [ ] SSRF: no user-controlled URLs fetched without allowlist validation?
- [ ] Header injection: no user input in HTTP headers without sanitization?
- [ ] Template injection: no user input in template strings evaluated server-side?
- [ ] Input sanitization at all system boundaries such as user input, or external APIs?

#### Authentication and authorization
- [ ] Passwords hashed with bcrypt or argon2, never MD5 or SHA?
- [ ] Rate limiting on auth endpoints such as login, register, or password reset?
- [ ] Token expiration configured? Refresh token rotation?
- [ ] Tokens validated for expiration, signature, and audience?
- [ ] Session management: tokens rotated after auth state changes? Proper invalidation on logout?
- [ ] CSRF protection on state-changing endpoints such as SameSite cookies, CSRF tokens, or origin validation?
- [ ] Access control: default deny? Permissions explicitly granted, never explicitly denied?
- [ ] Per-resource authorization checked, not just per-role, IDOR prevention?
- [ ] Authorization logic centralized, not scattered across controllers?

#### Data protection
- [ ] Encryption in transit: TLS 1.2+ on all external connections?
- [ ] Encryption at rest for sensitive data, platform-managed keys?
- [ ] Constant-time comparison for secrets, no timing side-channel?
- [ ] No secrets, API keys, tokens, or credentials in code, comments, or config files?
- [ ] No sensitive data in logs, error messages, or stack traces?
- [ ] No PII leaked through API responses beyond what the caller needs?
- [ ] Error messages generic in production, no internal paths or query details?
- [ ] CORS configured correctly? Not using `*` with credentials?

#### Cryptography
- [ ] No custom crypto implementations? Using well-known libraries?
- [ ] No weak algorithms such as MD5, SHA1 for security purposes, or DES?
- [ ] Random values generated with cryptographically secure source?

#### Data privacy
- [ ] Data minimization: only collecting what's needed?
- [ ] Retention policy defined per data type? Automated deletion after retention period?
- [ ] Right to erasure: path to delete all of a user's personal data on request?
- [ ] Audit logging for sensitive actions such as login, password change, role change, record deletion, or PII access?

#### Supply chain
- [ ] Dependencies locked with exact versions? Lockfile committed? Audit in CI?

#### Webhook and external callback handlers
- [ ] Signing secrets validated at application startup with a loud failure, crash or block the route, not silently read at request time. A missing or empty secret that silently rejects all deliveries is a silent outage
- [ ] Timestamp validation rejects future timestamps, not just old ones. `Math.abs(now - timestamp)` allows pre-signed requests with future timestamps. Use directional check: `now - timestamp` must be >= 0 and <= window
- [ ] Signature comparison uses constant-time function, `timingSafeEqual`, `hmac.compare`. Length check before `timingSafeEqual` is acceptable only when the expected length is fixed and publicly known (e.g., HMAC-SHA256 always produces 64 hex chars)
- [ ] Input canonicalization applied before processing. Emails lowercased and trimmed. Promotion codes normalized. Case-sensitive database lookups with non-canonical input produce false negatives
- [ ] Rate limiting on webhook endpoints. An attacker with a compromised signing secret can generate valid requests at high volume. Without rate limiting, they can exhaust Redis memory, long TTL idempotency keys, DB connection pool, or downstream API quotas
- [ ] Webhook path exemptions from auth middleware use exact match or prefix match. Trailing slashes, query strings, and encoded path segments must not bypass the exemption such as fail closed is acceptable, or fail open is not
- [ ] Per-entity mutex for multi-step mutations triggered by external events. When a webhook voids old data and creates new data for the same user, a per-user lock, Redis lock keyed on user ID spanning the entire sequence prevents concurrent deliveries from interleaving
- [ ] Response codes designed for the external system's retry behavior. Return 200 for known non-errors, user not found, already processed to prevent unnecessary retries. Return 5xx only for genuinely transient failures. Document which conditions return which codes

#### Infrastructure security
- [ ] IAM follows least privilege? Service accounts scoped per service, no shared credentials across services.
- [ ] Secrets managed through a vault, HashiCorp Vault, AWS Secrets Manager, GCP Secret Manager? Rotated automatically on schedule.
- [ ] Network segmentation enforced? Services only reachable from expected sources. No flat network where everything can talk to everything.
- [ ] Zero trust applied? No implicit trust based on network location. Every request authenticated and authorized regardless of origin.
- [ ] Certificate management automated? TLS certificates rotated before expiry. No manual cert renewal in production.

**Reference:** [`standards/security.md`](../standards/security.md), [`standards/infrastructure.md`](../standards/infrastructure.md) covering Networking and Service Discovery

### 53. LLM Trust Boundary

**Applies when:** code processes, stores, or acts on LLM-generated output.

- [ ] LLM-generated values validated for format and shape before database write
- [ ] LLM output sanitized before vector database insertion to prevent stored prompt injection
- [ ] LLM-generated URLs validated against allowlist before server-side fetch to prevent SSRF
- [ ] Tool output shape verified against expected schema before acting on results
- [ ] No raw LLM output stored in user-visible fields without sanitization
- [ ] Prompts listing tools match what is actually wired up, no stale references
- [ ] Word or token limits stated in prompts are consistent across all references

**Reference:** [`standards/code-style.md`](../standards/code-style.md) LLM Output Trust Boundary section.

### 56. Supply Chain Security

**Applies when:** adding or updating dependencies.

- [ ] SBOM generated on CI build in SPDX or CycloneDX format
- [ ] Build artifacts signed for provenance verification
- [ ] Lockfile committed with integrity checking enabled
- [ ] `pnpm install --frozen-lockfile` and `uv sync --locked` used in CI, never npm, pip, or an unlocked install
- [ ] Package names double-checked for typosquatting
- [ ] Scoped registries configured for private packages to prevent dependency confusion
- [ ] SLSA compliance level documented for the service

**Reference:** [`standards/security.md`](../standards/security.md) Supply Chain Security section.

### 75. Cybersecurity Baseline

**Applies when:** every frontend change.

The strictest applicable rule wins, and a rule that exists but is not yet mandatory counts as mandatory.

- [ ] TLS 1.3 on new endpoints; HTTPS-only; HSTS preload + 2-year max-age
- [ ] Cookies have HttpOnly + Secure + SameSite; `__Host-` prefix where applicable
- [ ] CSP is nonce-based with strict-dynamic; no unsafe-inline; no unsafe-eval
- [ ] Password: NIST 12-char minimum, no complexity, no rotation, breach-database check
- [ ] MFA mandatory for any account touching personal, payment, health, or admin data
- [ ] Session timeout 15 min sensitive, 60 min non-sensitive, with warning + extension
- [ ] Access tokens never in localStorage; refresh tokens in httpOnly cookies
- [ ] Subresource integrity on every external script
- [ ] Open redirect prevented via allowlist
- [ ] SSRF prevented: private IP ranges and cloud metadata blocked

**Reference:** [`rules/compliance-defaults.md`](https://github.com/AndreHahm/claude-rules/blob/main/rules/compliance-defaults.md)

## Neighbours

| Concern | Owner |
|---------|-------|
| Personal data and privacy law | [`checklist-privacy.md`](https://github.com/AndreHahm/claude-rules/blob/main/checklists/checklist-privacy.md) |
| Infrastructure and container hardening | [`checklist-infrastructure.md`](https://github.com/AndreHahm/claude-rules/blob/main/checklists/checklist-infrastructure.md) |
| Webhook idempotency and replay | [`checklist-messaging.md`](https://github.com/AndreHahm/claude-rules/blob/main/checklists/checklist-messaging.md) |

## Related Standards

- [`standards/security.md`](../standards/security.md): the full security standard
- [`standards/authentication.md`](../standards/authentication.md): authentication and session rules
- [`standards/cybersecurity-baseline.md`](https://github.com/AndreHahm/claude-rules/blob/main/standards/cybersecurity-baseline.md): the baseline behind category 75
- [`standards/secrets-management.md`](../standards/secrets-management.md): secret storage and rotation
- [`rules/ai-guardrails.md`](https://github.com/AndreHahm/claude-rules/blob/main/rules/ai-guardrails.md): the LLM trust boundary
