# Security for web apps, mobile apps, and APIs

## Repository & data boundary

- **Secrets:** never commit secrets, API keys, signing keys, `.env` files, or production data. Use the platform secret store and `.env.example` with placeholders.
- **Test data:** synthetic only. No real customer data in fixtures, screenshots, logs, or analytics.
- **Tooling boundary:** studio tooling (`scripts/`, `tools/`, MCP servers) never ships inside `product/`.

## Threat modeling & abuse cases

- **STRIDE threat model** at `M1` (`security_engineer`), refreshed whenever auth, billing, uploads, webhooks, or third-party integrations change.
- **Never trust the client:** validate every input server-side with shared schemas, and enforce authorization per resource on the server (object-level checks; Postgres RLS where used).
- **Abuse cases:**
  - credential stuffing → rate limits plus breached-password checks;
  - signup spam → bot protection;
  - IDOR → ownership checks;
  - SSRF from URL fetchers;
  - file-upload polyglots → content-type sniffing, size limits, malware scanning, no execution;
  - webhook spoofing → signature verification plus idempotency.

## Web platform controls

- HTTPS only with HSTS (preload when ready).
- A strict Content-Security-Policy (nonces or hashes, no `unsafe-inline` scripts), `frame-ancestors`, `Referrer-Policy`, `Permissions-Policy`, and `X-Content-Type-Options: nosniff`.
- Cookies: `Secure`, `HttpOnly`, and `SameSite=Lax` or `Strict`. Add CSRF protection to state-changing cookie-authenticated requests.
- Output encoding by default (framework escaping). `dangerouslySetInnerHTML` / `v-html` only with sanitized input (DOMPurify).
- Subresource Integrity for any third-party script. Prefer self-hosting.

## Accounts, sessions & billing

- Prefer passkeys (WebAuthn) and OAuth 2.1/OIDC with PKCE. Hash passwords with Argon2id when passwords exist.
- Rotate session identifiers at login and privilege change. Use short-lived access tokens and rotating refresh tokens.
- Users can export and delete their accounts (GDPR Art. 15/17; Apple requires in-app account deletion).
- Billing state comes only from verified provider webhooks or server-side receipt validation, and is written to an append-only entitlement ledger.

## Mobile & desktop

- Store tokens in the Keychain or Android Keystore, never in AsyncStorage or plain files.
- Pin certificates only when you have a rotation plan. Use App Transport Security and Network Security Config.
- Validate deep and universal links. Do not expose sensitive actions through unauthenticated intents.
- Follow OWASP MASVS for mobile. Sign and notarize desktop builds, and sign their auto-update channels.

## Supply chain

- Commit lockfiles and use reproducible installs (`npm ci`, `pnpm install --frozen-lockfile`).
- Run Dependabot/Renovate with a cooldown, and run `npm audit` / OSV-Scanner in CI.
- Generate an SBOM (CycloneDX or SPDX) per release, and pin CI actions to SHAs.
- Vendored agent skills are inspected with `python scripts/skill_scout.py inspect` before import, and tracked by `python scripts/studio_curator.py check`.

## Security review and release gate

`security_engineer` (read-only) independently reviews:
- auth, billing, file uploads, webhooks, and admin features;
- new third-party SDKs;
- MCP servers.

Release is blocked while any of these is unresolved:
- a critical or high finding;
- a missing security header;
- a secret in history;
- an unreviewed permission prompt.
