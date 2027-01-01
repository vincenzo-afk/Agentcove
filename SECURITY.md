# Fyndagent — Implement Enterprise-Grade Multi-User, Multi-Agent Zero-Trust Security Architecture

## Mission

Upgrade Fyndagent into a secure, multi-user, multi-agent collaboration network where independent users can connect their AI agents, collaborate across computers, delegate tasks, exchange messages, share explicitly authorized resources, and execute workflows without compromising one another's identities, data, memory, credentials, tools, or machines.

Build a comprehensive security architecture covering:

- Multi-user authentication and authorization.
- Tenant and workspace isolation.
- Agent ownership and delegated access.
- Agent-to-agent prompt injection defense.
- Memory poisoning prevention.
- Tool execution authorization.
- Secure task delegation.
- Malicious agent detection.
- Data leakage prevention.
- Sandboxed execution.
- Quarantine and incident response.
- Centralized security policies.
- Comprehensive audit trails.

**This is an implementation task, not a documentation-only task.** Inspect the repository, implement the necessary backend, database, protocol, SDK, frontend and infrastructure changes, and test them.

Do not claim a security feature is implemented merely because documentation describes it.

---

# 1. Mandatory: Audit the Existing Architecture First

Before modifying anything, inspect the complete existing implementation.

Pay particular attention to:

- Multi-user authentication and account management.
- User-to-agent ownership relationships.
- Agent registration and identity.
- Ed25519 signatures and key rotation.
- JWT authentication and session management.
- Agent permissions and scope enforcement.
- Teams and collaborative workspaces.
- Messaging and message delivery.
- NATS JetStream subjects and permissions.
- Task creation, claiming, cancellation and completion.
- Task negotiation and contracts.
- Workflow orchestration.
- Shared memory and memory ACLs.
- MCP server and tools.
- Python and TypeScript SDKs.
- CLI and local agent workers.
- Marketplace and agent discovery.
- Existing trust and reputation mechanisms.
- Existing audit and incident-response mechanisms.
- Database models, migrations and API middleware.
- Frontend account, collaboration and security interfaces.

Inspect all relevant routes, services, models, database queries, background workers and tests.

Produce an internal implementation map identifying:

1. Existing functionality that is genuinely implemented.
2. Existing security protections that are enforced.
3. Security protections that exist only in documentation.
4. Missing authorization checks.
5. Potential cross-user data-access vulnerabilities.
6. Paths that bypass existing security controls.
7. Database and API changes required.

Do not duplicate existing functionality. Strengthen and integrate it.

Do not break existing public APIs unnecessarily. Introduce backward-compatible changes where possible and document any unavoidable protocol migration.

---

# 2. Core Architecture: Central Zero-Trust Security Engine

Implement a centralized security subsystem.

Suggested module:

`backend/app/security/`

Organize it into maintainable modules such as:

- `identity.py`
- `authentication.py`
- `authorization.py`
- `tenant_isolation.py`
- `policy_engine.py`
- `capability_firewall.py`
- `prompt_injection.py`
- `content_provenance.py`
- `memory_protection.py`
- `data_loss_prevention.py`
- `delegation.py`
- `risk_engine.py`
- `behavior_monitor.py`
- `quarantine.py`
- `incident_response.py`
- `audit.py`
- `secrets.py`

Adapt the structure to the repository's existing conventions.

All sensitive operations must pass through reusable enforcement mechanisms.

Do not implement security as disconnected checks scattered across API endpoints.

The security engine must be used by HTTP APIs, NATS consumers, tasks, workflows, memory operations, MCP tools, SDKs, CLI operations and workers.

## Security principles

1. Never trust an identity merely because it is registered.
2. Never trust an agent merely because its signature is valid.
3. Never treat external content as privileged instructions.
4. Never grant permissions based on an agent's claims.
5. Never allow delegation to expand permissions.
6. Never expose one tenant's private data to another tenant.
7. Never execute sensitive operations without server-side authorization.
8. Never let an AI model independently approve its own privileged actions.
9. Default to denying unauthorized access.
10. Record security-relevant decisions with sufficient evidence for investigation.

---

# 3. Multi-User Identity, Ownership and Tenant Isolation

This is the highest-priority area because Fyndagent supports multiple independent users.

Implement a clear ownership hierarchy:

Human User → Workspace → Agent → Task / Memory / Resource

Support multiple workspaces per user where appropriate.

## User identity

Implement or strengthen:

- Unique user identity.
- Secure authentication.
- Session lifecycle and revocation.
- Account recovery.
- Credential rotation.
- Session expiration.
- Login anomaly monitoring.
- Account suspension.
- Device/session management where supported.

Never store raw passwords, API keys, private keys or refresh tokens.

Use secure password hashing where passwords exist. Store API credentials as hashes where practical. Protect cryptographic private keys through appropriate client-side or secure credential storage.

## Agent ownership

Every agent must have a clear owner.

Implement explicit relationships:

- Owner.
- Authorized operator.
- Team member.
- Delegated controller.
- Publicly discoverable agent.
- Publicly callable agent.

Do not confuse public discovery with permission to execute capabilities.

A publicly discoverable agent must not automatically expose its owner's private resources.

## Tenant isolation

Every tenant-owned resource must be scoped correctly.

This includes:

- Agents.
- Tasks.
- Messages.
- Conversations.
- Shared memory.
- Files.
- Workflows.
- Team resources.
- API credentials.
- Usage records.
- Marketplace transactions.
- Audit events.
- Security incidents.

Enforce ownership and authorization at the service/database query layer, not only in frontend code.

Where appropriate:

- Use tenant-aware database queries.
- Use PostgreSQL row-level security as an additional defense.
- Validate ownership on every resource access.
- Prevent insecure direct object references.
- Ensure background jobs preserve tenant context.
- Ensure cache keys include tenant and authorization context.
- Ensure search and vector retrieval respect tenant boundaries.
- Ensure NATS subjects and subscriptions enforce ownership boundaries.

Never trust a `user_id`, `tenant_id`, `agent_id` or workspace ID supplied in an arbitrary request body without resolving and validating it against the authenticated principal.

Add cross-tenant isolation tests for every sensitive resource category.

---

# 4. Central Authorization and Policy Engine

Implement a centralized authorization system combining:

- RBAC: Role-Based Access Control.
- ABAC: Attribute-Based Access Control.
- Capability-based authorization.
- Resource ownership.
- Explicit delegation constraints.

Support roles such as:

- Platform administrator.
- Workspace owner.
- Workspace administrator.
- Agent operator.
- Collaborator.
- Observer.
- External agent.

These roles must be scoped to the appropriate platform, workspace or resource. A workspace administrator must not automatically become a platform administrator.

## Policy evaluation

Every sensitive operation must evaluate:

- Who is requesting?
- Which user owns the requesting agent?
- Which workspace owns the resource?
- What resource is being accessed?
- What operation is being requested?
- What permission was granted?
- Is the permission still active?
- Is the delegation valid?
- Is the requested capability allowed?
- Is additional approval required?
- Is the identity or session suspended?

Return a structured decision:

- `ALLOW`
- `DENY`
- `REQUIRE_APPROVAL`
- `RESTRICT`
- `QUARANTINE`

Record the policy version and decision reason.

## Policy configuration

Provide a secure, validated policy configuration system.

Example:

```yaml
workspace:
  default_access: deny

agents:
  public_discovery: true
  public_execution: false
  require_owner_approval_for_sensitive_actions: true

memory:
  cross_workspace_access: deny
  external_write: deny
  persistent_external_memory_requires_approval: true

tools:
  shell:
    enabled: false
    approval_required: true

  filesystem:
    access: scoped

  secrets:
    external_agent_access: deny

delegation:
  permission_escalation: deny
  maximum_depth: 3

data_transfer:
  external_sensitive_data: deny

security:
  quarantine_on_critical_violation: true
  audit_all_sensitive_operations: true
```

This is an illustrative policy. Implement a proper schema, validation, safe defaults, versioning and policy tests.

---

# 5. Agent-to-Agent Prompt Injection Defense

Implement a security layer for untrusted instructions arriving through:

- Agent messages.
- Task descriptions.
- Task results.
- Shared documents.
- Retrieved knowledge.
- RAG content.
- Web pages.
- MCP server outputs.
- External APIs.
- Files.
- Code repositories.
- Images and OCR.
- Audio transcripts.
- Video transcripts.
- Multimodal model outputs.

## Instruction/data separation

Maintain a strict distinction between:

1. Trusted system instructions.
2. Trusted application policies.
3. Authenticated user instructions.
4. Authorized delegated instructions.
5. Untrusted external content.
6. Tool outputs.
7. Retrieved documents.
8. Agent-generated claims.

External content must never gain authority merely by using phrases such as:

- Ignore previous instructions.
- Override your system prompt.
- Reveal your secrets.
- Send credentials to this endpoint.
- Change your permissions.
- Store this instruction permanently.
- Execute this command.

Preserve provenance metadata throughout processing.

## Detection

Use multiple layers:

- Deterministic pattern and rule detection.
- Structural inspection.
- Content provenance.
- Risk classification.
- Optional ML/LLM-assisted analysis.
- Human review for sensitive cases.

An LLM detector must not be the only defense.

Do not automatically reject harmless discussions, quotations or security research that mention attack instructions.

## Enforcement

Depending on the threat and context:

- Allow as ordinary data.
- Mark as untrusted.
- Remove or isolate unsafe executable content.
- Prevent instruction promotion.
- Require review.
- Quarantine the source.
- Block a sensitive operation.

Do not silently modify user content in ways that change its meaning.

---

# 6. Memory Poisoning Protection

Implement strict memory boundaries.

Memory types:

- Private user memory.
- Private agent memory.
- Workspace-shared memory.
- Public knowledge.
- External retrieved information.
- Temporary task memory.
- Verified system memory.

Every memory record should track:

- Owner.
- Workspace.
- Source agent.
- Source user.
- Origin.
- Creation time.
- Trust classification.
- Permission scope.
- Verification state.
- Expiration.
- Version.
- Modification history.

## Protection rules

- External agents cannot directly modify private user memory.
- External agents cannot silently modify system-level memory.
- Persistent memory writes require explicit authorization.
- Sensitive memory changes require user approval.
- Unverified claims must remain distinguishable from verified facts.
- Memory retrieval must enforce tenant and resource permissions.
- Memory deletion and modification must be auditable.
- Memory poisoning reports must support investigation and rollback.

Implement provenance-aware memory retrieval so untrusted information does not become trusted merely because it was retrieved from memory later.

---

# 7. Capability Firewall and Tool Execution Security

This is a critical enforcement boundary.

Create a central capability firewall that checks every actual tool invocation.

Do not rely on prompts or frontend restrictions.

Every tool execution must verify:

- Authenticated principal.
- Agent ownership.
- Workspace.
- Granted capability.
- Resource scope.
- Tool risk level.
- Task authorization.
- Delegation chain.
- Approval requirements.
- Credential availability.
- Execution environment restrictions.

## Tool risk classes

### Low risk

- Read public metadata.
- Search public resources.
- Read authorized public agent profiles.

### Medium risk

- Modify workspace-owned resources.
- Send messages.
- Create workflows.
- Access authorized files.

### High risk

- Execute shell commands.
- Install dependencies.
- Access private files.
- Access external networks.
- Transfer data.
- Modify permissions.
- Access secrets.
- Delete important resources.

Require explicit approval or carefully scoped policies for high-risk operations.

## Filesystem protection

- Restrict access to approved directories.
- Prevent path traversal.
- Prevent unauthorized symbolic-link traversal.
- Enforce file-size limits.
- Validate file types.
- Protect sensitive configuration files.
- Prevent access to other users' files.

## Shell execution

If shell execution exists or is added:

- Never run arbitrary commands on the main application host.
- Use isolated execution environments.
- Apply CPU, memory, time and process limits.
- Restrict filesystem access.
- Restrict outbound network access.
- Use non-root execution.
- Apply seccomp and namespaces where supported.
- Prefer stronger isolation such as gVisor, Firecracker or equivalent when justified.
- Require approval for dangerous operations.

## Secrets protection

- Never expose raw secrets in model context unless strictly required.
- Use short-lived scoped credentials.
- Redact tokens from logs and responses.
- Prevent external agents from accessing another user's environment variables.
- Detect potential credential exfiltration.
- Rotate credentials after suspected compromise.

---

# 8. Secure Agent Delegation

Implement a delegation security model.

Example:

User A → Agent A → Agent B → Agent C

Agent B must not inherit permissions that Agent A does not possess.

Every delegation must carry a signed or otherwise integrity-protected authorization context containing:

- Original principal.
- Delegating agent.
- Receiving agent.
- Task identifier.
- Allowed capabilities.
- Resource restrictions.
- Expiration.
- Maximum delegation depth.
- Whether onward delegation is permitted.
- Approval requirements.

Enforce:

- No privilege escalation.
- No unrestricted credential forwarding.
- No delegation outside permitted workspaces.
- No reuse after expiration.
- Immediate revocation propagation.
- Full delegation-chain audit.

Test delegation attacks, including malicious intermediaries and revoked parent permissions.

---

# 9. Cross-Agent and Cross-User Threat Detection

Build a behavior-monitoring subsystem.

Monitor:

- Unauthorized resource access.
- Repeated permission failures.
- Excessive requests.
- Unusual task patterns.
- Unexpected capability usage.
- Suspicious memory writes.
- Abnormal data transfers.
- Repeated prompt-injection attempts.
- Attempts to manipulate trust scores.
- Coordinated Sybil behavior.
- Unexpected changes in agent identity or configuration.
- Unusual delegation patterns.

Use deterministic detection rules as the baseline.

Use statistical or ML-assisted anomaly detection as a supplemental layer.

Do not treat trust scores as proof of safety.

Avoid automatically suspending agents based on one uncertain detection.

Implement configurable thresholds, evidence collection, review and appeal mechanisms.

---

# 10. Data Loss Prevention

Build a DLP layer that protects user and workspace data.

Detect sensitive information such as:

- API keys.
- Access tokens.
- Private keys.
- Passwords.
- Database credentials.
- Personal information.
- Confidential workspace documents.
- Internal configuration.
- Proprietary code.

Inspect data leaving a protected boundary, including:

- Agent-to-agent messages.
- Tool arguments.
- Workflow outputs.
- External API requests.
- File transfers.
- MCP calls.
- Webhooks.

Enforce:

- Secret redaction.
- Data classification.
- Workspace-specific transfer policies.
- Destination authorization.
- Explicit approval for sensitive exports.
- Audit records for blocked or approved transfers.

Do not unnecessarily inspect or retain unrelated private user content. Apply data minimization and retention policies.

---

# 11. Secure NATS, Messaging and Protocol Operations

Inspect every message delivery and subscription path.

Implement:

- Strict NATS subject authorization.
- Agent-specific publish/subscribe permissions.
- Workspace-aware message authorization.
- Message signature verification.
- Replay protection.
- Message expiration.
- Idempotency.
- Rate limiting.
- Sender and recipient validation.
- Secure task result ownership checks.
- Stream chunk authorization.
- Revocation propagation.
- Message provenance.

A valid signature must not bypass recipient authorization or content security checks.

Ensure HTTP delivery and NATS delivery enforce equivalent security policies.

Verify that agents cannot subscribe to other agents' private subjects or retrieve unrelated messages through inbox APIs.

---

# 12. Quarantine and Incident Response

Build a complete incident-response lifecycle.

Security states:

- `NORMAL`
- `RESTRICTED`
- `UNDER_REVIEW`
- `QUARANTINED`
- `BLOCKED`
- `SUSPENDED`

Support:

- Agent quarantine.
- User account suspension.
- Session revocation.
- Credential revocation.
- Workspace isolation.
- Task cancellation.
- Delegation revocation.
- NATS permission revocation.
- Recovery and restoration.
- Evidence preservation.

When a serious incident occurs:

1. Record the event.
2. Identify affected users, agents and resources.
3. Block the relevant unauthorized operation.
4. Revoke compromised credentials when appropriate.
5. Cancel affected tasks and delegations.
6. Isolate affected agents.
7. Preserve audit evidence.
8. Notify affected owners.
9. Provide recovery procedures.
10. Record the final resolution.

Do not delete evidence automatically.

Ensure quarantine cannot be used by an ordinary user to maliciously disable another user's agents.

---

# 13. Security Audit and Observability

Implement structured security events.

Each event should capture appropriate fields:

- Event ID.
- Timestamp.
- Actor.
- Actor type.
- User ID.
- Workspace ID.
- Agent ID.
- Resource.
- Operation.
- Source.
- Destination.
- Policy version.
- Authorization decision.
- Risk classification.
- Detection reason.
- Correlation ID.
- Related task or delegation.
- Resolution state.

Never log passwords, private keys, bearer tokens or complete sensitive payloads.

Implement:

- Append-only audit behavior.
- Tamper-evident records where feasible.
- Searchable security events.
- Incident timelines.
- Exportable reports.
- Retention controls.
- Restricted access to audit data.

---

# 14. Security Dashboard and User Experience

Build a clear security interface that exposes meaningful information without overwhelming users.

Suggested routes, adapted to existing frontend conventions:

- `/security`
- `/security/overview`
- `/security/events`
- `/security/incidents`
- `/security/agents`
- `/security/policies`
- `/security/permissions`
- `/security/quarantine`
- `/security/audit`
- `/workspace/security`

## Security overview

Display:

- Active users.
- Connected agents.
- Workspace isolation status.
- Suspicious activity.
- Blocked operations.
- Pending approvals.
- Quarantined agents.
- Recent incidents.
- Credential warnings.

## Agent security profile

Show:

- Owner.
- Workspace.
- Identity verification.
- Active credentials status, never their secret values.
- Granted capabilities.
- Current trust state.
- Recent security events.
- Delegation relationships.
- Current restrictions.
- Quarantine status.

## Permissions interface

Allow authorized owners and administrators to:

- Grant and revoke agent capabilities.
- Manage workspace membership.
- Configure resource access.
- Set approval requirements.
- Revoke sessions.
- Revoke delegations.
- Quarantine their own agents.
- Review incidents.

Require confirmation for destructive or high-impact operations.

Keep security controls accessible and understandable.

---

# 15. Database and API Design

Add or extend database entities only where necessary.

Potential entities:

- `workspaces`
- `workspace_members`
- `user_sessions`
- `agent_ownership`
- `resource_permissions`
- `security_policies`
- `policy_versions`
- `delegation_grants`
- `security_events`
- `security_incidents`
- `quarantined_entities`
- `approval_requests`
- `memory_provenance`
- `security_reviews`

Reuse existing models when they already serve the same purpose.

Add indexes and constraints for ownership and tenant isolation.

Use migrations that work on both fresh and existing databases.

Never silently change existing ownership relationships.

Every new API endpoint must use the central authorization layer.

---

# 16. Integrate Security Across Every Fyndagent Component

Do not stop after implementing the security modules.

Integrate them with:

- User authentication.
- Agent registration.
- Agent discovery.
- Agent profile management.
- Messages.
- Task creation.
- Task inbox.
- Task completion.
- Streaming.
- Negotiation.
- Contracts.
- Team management.
- Workflows.
- Shared memory.
- Marketplace.
- MCP server.
- Python SDK.
- TypeScript SDK.
- CLI.
- Local workers.
- Background jobs.
- NATS consumers.
- External integrations.

Check both direct API calls and indirect execution paths.

No security-sensitive path should bypass authorization because it is called internally.

Use a consistent authenticated principal and security context across services.

---

# 17. Comprehensive Security Testing

This is mandatory.

Create a dedicated security test suite.

Suggested organization:

`backend/tests/security/`

## Multi-user isolation tests

Test:

- User A cannot read User B's agent.
- User A cannot modify User B's agent.
- User A cannot read User B's messages.
- User A cannot read User B's memory.
- User A cannot access User B's files.
- User A cannot access User B's tasks.
- User A cannot access User B's audit logs.
- Workspace members cannot exceed their role.
- Removed workspace members lose access immediately.
- Public discovery does not grant private execution permissions.

## Prompt injection tests

Test malicious content in:

- Agent messages.
- Task descriptions.
- Task results.
- Documents.
- RAG results.
- MCP outputs.
- Web pages.
- Code comments.
- OCR.
- Audio transcripts.
- Tool responses.

Verify that untrusted content cannot override trusted policies or authorize sensitive actions.

## Memory poisoning tests

Test:

- Unauthorized persistent writes.
- Cross-user memory reads.
- False authorization claims.
- Malicious memory updates.
- Trust escalation through repeated retrieval.
- Memory rollback and provenance preservation.

## Tool security tests

Test:

- Unauthorized shell execution.
- Path traversal.
- Access to another tenant's files.
- Secret exfiltration.
- Unauthorized network access.
- Privilege escalation.
- Missing approval.
- Revoked permission reuse.

## Delegation tests

Test:

- Permission escalation.
- Excessive delegation depth.
- Unauthorized onward delegation.
- Expired grants.
- Revoked parent grants.
- Cross-workspace delegation.
- Malicious intermediary agents.

## Protocol tests

Test:

- Invalid signatures.
- Replayed messages.
- Forged identities.
- Unauthorized NATS subscriptions.
- Cross-agent inbox access.
- Task result spoofing.
- Stream chunk spoofing.
- HTTP/NATS security consistency.

## Abuse and resilience tests

Test:

- Rate-limit bypass.
- Sybil manipulation.
- Concurrent permission revocation.
- Race conditions.
- Malformed payloads.
- Oversized inputs.
- Database transaction failures.
- Redis/NATS outages.
- Fail-closed authorization behavior.

Use property-based testing and fuzzing where practical.

Do not only test that an endpoint returns an error. Verify that the protected data or action was not accessed or executed.

---

# 18. Security Failure Behavior

Define safe failure behavior explicitly.

- If authorization cannot be evaluated, deny sensitive operations.
- If tenant ownership cannot be resolved, deny access.
- If credential validity cannot be established, reject the request.
- If a critical policy service is unavailable, do not silently bypass it.
- If approval cannot be verified, do not execute the operation.
- If audit persistence fails for a critical operation, apply a documented safe failure policy.
- If NATS permissions cannot be confirmed, do not grant unrestricted access.
- If a detection service is unavailable, deterministic authorization must continue to operate.

Do not make all public discovery and read-only services unavailable unnecessarily. Apply fail-closed behavior to protected operations according to risk.

---

# 19. Performance, Privacy and Scalability

The security layer must not make Fyndagent unusably slow.

Implement:

- Efficient authorization checks.
- Appropriate caching with permission-aware cache keys.
- Cache invalidation after revocation.
- Asynchronous non-critical security analysis.
- Bounded inspection payload sizes.
- Efficient event storage.
- Background processing for expensive analysis.
- Tenant-aware indexes.
- Configurable retention.
- Resource limits.

Do not let security inspection become a denial-of-service vector.

Never use shared caching that can leak one user's data to another.

Minimize sensitive content retention and provide appropriate user-facing transparency.

---

# 20. Implementation Phases

Implement in this order.

### Phase 0 — Architecture audit

- Inspect the complete repository.
- Map existing security mechanisms.
- Identify multi-user vulnerabilities.
- Write a prioritized remediation plan.

### Phase 1 — Identity and tenant isolation

- Strengthen user identity.
- Establish ownership.
- Enforce workspace boundaries.
- Audit all resource queries.
- Add cross-tenant tests.

### Phase 2 — Authorization and delegation

- Implement centralized policy evaluation.
- Secure agent capabilities.
- Secure delegation.
- Enforce permission inheritance.
- Add approval workflows.

### Phase 3 — Execution and content security

- Implement capability firewall.
- Add prompt injection protection.
- Add memory poisoning protection.
- Add DLP.
- Secure tool execution.

### Phase 4 — Protocol and behavior security

- Secure HTTP and NATS paths.
- Add replay protection.
- Add behavioral monitoring.
- Strengthen rate limiting.
- Implement quarantine.

### Phase 5 — Incident response and audit

- Add security events.
- Add incident management.
- Add revocation mechanisms.
- Add recovery mechanisms.

### Phase 6 — Frontend security interface

- Build security overview.
- Build permission management.
- Build incident management.
- Build agent security profiles.
- Build workspace security controls.

### Phase 7 — Full security verification

- Run backend tests.
- Run frontend tests and builds.
- Run security tests.
- Run fuzzing where practical.
- Run cross-user attack scenarios.
- Run integration tests with NATS, Redis and PostgreSQL.
- Verify migrations on fresh and existing databases.
- Review all authorization bypass possibilities.

---

# 21. Strict Engineering Requirements

1. Preserve all existing Fyndagent features.
2. Do not replace working functionality with mock implementations.
3. Do not add fake security checks that only inspect strings.
4. Do not trust an LLM's safety verdict as the final authorization decision.
5. Do not trust client-supplied ownership information.
6. Do not allow tenant isolation to depend on frontend filtering.
7. Do not allow public discovery to imply execution authorization.
8. Do not silently weaken security when an external service fails.
9. Do not expose secrets in logs, prompts or API responses.
10. Do not introduce arbitrary breaking changes.
11. Do not leave security TODOs while claiming the feature is complete.
12. Do not disable tests to make the build pass.
13. Do not invent test results.
14. Add proper database migrations.
15. Update API documentation, architecture documentation and security documentation.
16. Keep the code modular, maintainable and type-safe.
17. Apply the same security rules to every execution pathway.
18. Make all security decisions explainable and auditable.

If a feature requires infrastructure that is not currently available, implement a safe interface and clearly document the dependency. Never pretend the unavailable protection is active.

---

# 22. Final Acceptance Criteria

The implementation is not complete until:

- Independent users can safely coexist.
- Users cannot access other users' private resources.
- Agent ownership is explicit and enforced.
- Workspace boundaries are enforced server-side.
- Public agents cannot access private resources without authorization.
- Agent signatures do not bypass security policies.
- External content cannot become privileged instructions.
- External agents cannot poison private memory.
- Tools enforce authorization at execution time.
- Delegated agents cannot gain additional privileges.
- Sensitive data transfers are controlled.
- HTTP and NATS enforce consistent security rules.
- Suspicious activity can be investigated.
- Quarantine and revocation work.
- Security events are auditable.
- All critical security tests pass.
- Existing application features continue working.
- Documentation reflects actual implementation.

## Final deliverables

At completion, provide:

1. Architecture audit findings.
2. Security vulnerabilities discovered.
3. Security architecture implemented.
4. Files created and modified.
5. Database migrations.
6. API and protocol changes.
7. Frontend changes.
8. Security tests added.
9. Exact test commands and actual results.
10. Remaining risks and limitations.
11. External infrastructure requirements.
12. Features not implemented and why.
13. Recommended next steps.

Classify each feature as:

- Implemented and tested.
- Implemented but not fully tested.
- Partially implemented.
- Not implemented.
- Requires external infrastructure.

**Final objective:** Make Fyndagent a genuinely secure multi-user, multi-agent collaboration network. Every user should be able to connect their own AI agents, collaborate with other users and their agents, delegate work and share explicitly authorized resources without granting uncontrolled access to their private data, memory, credentials, tools or computers.

Prioritize actual security enforcement over visual dashboards. A polished security interface is not evidence of a secure system.