# Security Policy

## Supported Versions

Security fixes apply to the active `main` and `staging` branches of this repository.

## Reporting a Vulnerability

Please report security issues privately through GitHub Security Advisories rather than opening a public issue:

- <https://github.com/Nick-Robi/web-and-app-designer/security/advisories/new>

Include reproduction steps, affected files or scripts, and any proof-of-concept command or payload.

## Repository Security Boundaries

- **Secrets & credentials**: Never commit API keys, signing keys, webhook secrets, or wiki push tokens (`WIKI_PUSH_TOKEN` belongs only in CI secrets).
- **Authoring vs. shipping boundary**: `tools/web-ecosystem/` submodules and `tools/rehab/` remain strictly outside `product/` shipping artifacts.
- **Product threat modeling**: See [studio/SECURITY.md](studio/SECURITY.md) for CSP/cookies/CSRF controls, auth & billing isolation, mobile secure storage, and release gates.
