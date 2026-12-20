# Security notes

Implemented (and covered by tests where noted):
- **Per-user isolation**: every DB query is scoped by `user_id`; every vector query carries a mandatory `user_id` filter and results are re-checked client-side (tested locally and with mocks); object keys are `users/<id>/…`.
- **Auth**: Cognito JWT verification (signature via JWKS, issuer, expiry, token_use, client id) — tested with locally generated RSA keys. `RIP_AUTH_MODE=local` trusts an `X-User-Id` header and is **for development only**; never expose it publicly.
- **Upload validation**: extension, content-type, `%PDF-` magic bytes, bounded read, size cap, page cap, filename sanitising, path-traversal guard in local storage (tested).
- **Prompt injection**: retrieved text is stripped of instruction-like phrases and delimiter tags, wrapped in `<document>` tags, and the system prompt declares it untrusted data; answers must cite sources or are refused. This **reduces** risk; it does not eliminate it. The regex can also remove legitimate text that discusses prompts.
- **Hallucination guard**: score-threshold refusal, `NOT_SUPPORTED` sentinel, citation requirement. The threshold is uncalibrated for Bedrock embeddings until you run `eval --mode aws`.
- **Secrets**: none in code; AWS credentials come from the default chain / IAM role; the frontend holds only the public Cognito client id.
- **Infra**: private encrypted buckets with TLS-only policy, least-privilege instance role (scoped to the bucket prefix, one vector index, named models), admin-only Cognito signup, CloudWatch log group, budget alerts.
- **HTTP**: security headers, narrow CORS, `Cache-Control: no-store`.

Not done: WAF, rate limiting, malware scanning of uploads, KMS CMKs, audit logging, MFA enforcement, refresh-token rotation, penetration test. Access tokens are kept in `sessionStorage`, which is exposed to XSS.
