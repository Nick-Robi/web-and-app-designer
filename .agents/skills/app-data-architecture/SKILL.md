---
name: app-data-architecture
description: Shared data architecture workflow for web and mobile apps covering schema contracts, Postgres modeling and migrations, API data shapes, client caching and offline sync, local persistence, entitlement ledgers, analytics event schemas, and privacy-by-design retention.
---

# App Data Architecture

## Scope
- Shared studio workflow used by `frontend_engineer`, `backend_engineer`, `native_app_engineer`, `account_engineer`, `product_analyst`, and `security_engineer`.
- Covers the full data lifecycle: relational schemas and migrations, API request/response contracts, client-side caching, offline storage and sync, file and media storage, entitlement and billing records, analytics event schemas, and deletion/export.
- Deliver JSON Schemas, Zod/TypeScript/Swift/Kotlin types, SQL migrations, and migration tests; no prose documents.

## Raw Starting Material
- Domain invariants from `PRODUCTION.md` and the heads (entities, ownership, tenancy, offline needs, retention rules), the data each screen needs, and real production query plans (`EXPLAIN (ANALYZE, BUFFERS)`) when tuning.
- Refuse to ship tables, API payloads, or local stores without explicit types, stable IDs (UUIDv7 or similar, never array positions), and migration tests.

## Core Frameworks & Mental Models
- **Single source of truth per fact**: the database owns durable state; caches and client stores are derived and can be rebuilt.
- **Schema contracts end to end**: one schema (SQL plus generated types, or Zod/JSON Schema) validates at the API boundary and generates client types for web and native apps.
- **Expand and contract migrations**: add new columns/tables, dual-write, backfill, switch reads, then remove old fields, so deploys and rollbacks never break running clients (mobile apps stay on old versions for months).
- **Multi-tenancy and authorization in the data layer**: tenant or owner IDs on every row, Postgres Row Level Security or equivalent, and tests proving cross-tenant reads fail.
- **Offline-first sync**: local database (SQLite, IndexedDB, Core Data, Room) as the UI's source, an outbox of pending mutations with idempotency keys, and explicit conflict rules (last-writer-wins only where acceptable; otherwise field-level merge or user choice).
- **Server-authoritative money and entitlements**: append-only ledgers or provider-verified events; never trust client-reported purchases or balances.
- **Privacy by design**: separate PII from behavioral data, minimize collection, set retention periods, and support export and deletion that also cleans backups and analytics.

## Unprompted Expert Practices
- Keep fixtures for every shipped API version and local-store schema so CI proves old clients and old local data still work.
- Validate and cap untrusted input (size, depth, collection length, enum ranges) before it reaches business logic.
- Index foreign keys and every column used in RLS predicates and hot filters; review query plans for sequential scans.
- Paginate with cursors, not offsets, for large or changing lists.

## Workflow & Processes
1. **Model**: define entities, relationships, ownership, and invariants; choose IDs and tenancy strategy.
2. **Contract**: write migrations and API schemas; generate client types; review with `security_engineer`.
3. **Persist and sync**: implement server repositories, client caches (TanStack Query/SWR), and offline stores with outbox sync where required.
4. **Prove**: migration tests from an empty database and from the previous release, RLS tests, sync conflict tests, and deletion/export tests.

## Industry Tools & Standards
- Postgres, Supabase, Neon, PlanetScale, SQLite/Turso, Redis, Prisma, Drizzle, Kysely, Zod, JSON Schema 2020-12, OpenAPI 3.1, TanStack Query, SWR, WatermelonDB, PowerSync, ElectricSQL, Replicache, Core Data/SwiftData, Room, IndexedDB/OPFS.
- RFC 9562 (UUIDv7), GDPR data-subject rights, OWASP ASVS V5 (validation) and V8 (data protection).
- `.agents/skills/supabase-postgres-best-practices/SKILL.md` for Postgres and RLS specifics.

## Verify
- **External Ground-Truth Oracles**: migrations applying cleanly in CI from an empty database and from the previous release snapshot, schema validation tests for every API version fixture, RLS/authorization tests proving cross-tenant reads fail, offline sync tests covering conflicts and replays, and deletion/export tests confirming no residual personal data.
- `security_engineer` reviews authorization and input limits; `qa_lead` replays migration and rollback drills.
