# STRIDE Threat Model: `shopping-assistant` Agent

This threat model performs a systematic security evaluation of the `shopping-assistant` agent codebase, configuration, and architectural boundaries.

---

## 1. System Boundaries & Data Flow Map

The system boundary consists of three main zones:
1. **Client Interface / Gateway**: The FastAPI server (`fast_api_app.py`) exposing endpoint boundaries.
2. **Execution Context**: The ADK Runner orchestrating the `shopping_assistant` Agent, the `CustomGemini` model client, and tool execution.
3. **Data Store**: The ephemeral, in-memory collections (`REGISTERED_USERS`, `VALID_CODES`, `REDEEMED_CODES`) defined in `app/agent.py`.

```
[User / External Client]
          │ (HTTP Request / FastAPI Endpoint)
          ▼
    ┌───────────┐
    │  FastAPI  │
    └─────┬─────┘
          │ (ADK Session / Event Stream)
          ▼
   ┌─────────────┐
   │ root_agent  ├───────────► [CustomGemini Model Client]
   └─────┬───────┘                    (using Mock API Key)
         │
         ▼ (Function Call Execution)
 ┌───────────────┐
 │ Custom Tools  ├───────────► [In-Memory Sets]
 └───────────────┘             (REGISTERED_USERS, VALID_CODES, REDEEMED_CODES)
```

---

## 2. STRIDE Assessment

### 🕵️ 1. Spoofing (Identity Theft)
* **Threat**: A client could query the agent and redeem a single-use discount code on behalf of a different user.
* **Analysis**: The `redeem_discount_code` tool accepts a `user_id` parameter directly from the agent's LLM function call arguments. While it validates that the `user_id` belongs to the list of `REGISTERED_USERS`, it has no authentication validation (e.g. session token verification, password verification, or cryptographic signatures) to prove that the current session caller is authorized to act on behalf of that `user_id`.
* **Mitigation Recommendation**: Implement an authentication validation gate where the tool extracts and validates the caller's identity from secure session tokens (such as a JWT) provided in the request headers, rather than relying on a self-reported `user_id` argument.

### 💾 2. Tampering (Data Manipulation)
* **Threat**: The discount code state (`REDEEMED_CODES`) can be tampered with or bypassed through server restarts or race conditions.
* **Analysis**:
  - Because `REDEEMED_CODES` is stored in an ephemeral, in-memory Python `set`, any application restart, crash, or deployment recycling clears all record of redemptions, allowing codes to be redeemed again.
  - In a production environment with multiple server instances or process workers (e.g. Uvicorn/Gunicorn workers), the in-memory sets are not shared or synchronized, allowing a code to be successfully redeemed multiple times across different workers.
  - There are no database-level transaction isolation levels or locking mechanisms to prevent race conditions (double spending) during concurrent redemption requests.
* **Mitigation Recommendation**: Persist redemption state in a secure database (e.g., Cloud SQL or Spanner) using transaction block isolation levels (`SERIALIZABLE`) to prevent race conditions and ensure durability of the single-use guarantee.

### 📝 3. Repudiation (Denying Actions)
* **Threat**: A user could claim they did not redeem a discount code, or a developer could modify the logs to mask malicious activity.
* **Analysis**: Tool executions are logged to stdout and standard application traces, but there is no tamper-proof, append-only transaction ledger or cryptographically signed audit trail.
* **Mitigation Recommendation**: Log critical business transactions (like code redemptions) to an immutable, append-only logging system (e.g., Google Cloud Logging configured with bucket locks, or a secure transaction ledger).

### 🔓 4. Information Disclosure (Data Leak)
* **Threat**: Hardcoded secrets or sensitive developer parameters are exposed via git commits or raw stack traces.
* **Analysis**:
  - The model configuration previously used a hardcoded simulated API key. This has been removed and replaced with environment variable lookups (`GEMINI_API_KEY` or `GOOGLE_API_KEY`) to prevent accidental leakage of real credentials. Pre-commit checks and our custom Semgrep rule are in place to block any accidental hardcoded additions.
  - Python exception handling in tools could return raw system exceptions or stack traces to the agent, which might then repeat them to the user.
* **Mitigation Recommendation**: Ensure all tools wrap internal execution logic in try-except blocks and return generic, sanitized error messages rather than raw stack traces. Keep pre-commit hooks and Semgrep scans active to prevent credential leakage.

### 🛑 5. Denial of Service (System Exhaustion)
* **Threat**: An attacker could flood the endpoint with requests, exhausting the model call quota or memory.
* **Analysis**:
  - The FastAPI backend lacks rate-limiting middleware, exposing the Gemini API to quota exhaustion and excessive usage billing.
  - The in-memory `REDEEMED_CODES` set grows unboundedly. While small now, in a production setup, storing large numbers of strings in memory without limits could lead to memory exhaustion.
* **Mitigation Recommendation**:
  - Add rate-limiting middleware (such as `slowapi` or API Gateway limits) to the endpoints.
  - Enforce token and response limits on the Gemini client config.

### 👑 6. Elevation of Privilege (Access Bypass)
* **Threat**: An unauthenticated or low-privilege user accesses admin-only tools or actions.
* **Analysis**: There is no role-based access control (RBAC) enforced on the tools registered in the agent. Any caller who is allowed to query the root agent can trigger any registered tool by convincing the LLM to call it.
* **Mitigation Recommendation**: Implement role/permission checking inside the tool logic or at the agent level (e.g., passing user scopes via `ToolContext` state and validating them before execution).
