---
type: process
title: Authenticate requests and resolve secrets
description: Request auth (bearer PAT or signed cookie), browser CSRF/throttle middleware, and late Fernet secret resolution
universe: live
status: verified
consumes: [../objects/platform/user.md, ../objects/platform/secret.md]
produces: [../objects/platform/user.md, ../objects/platform/secret.md]
verified_at: 2026-12-12
verified_ref: 6041a53
---

# Authenticate requests and resolve secrets

Verifies every `/api/*` caller ([User](../objects/platform/user.md) via bearer PAT or signed cookie), enforces browser security middleware, and decrypts [Secret](../objects/platform/secret.md) values only at the moment of outbound use.

## Input -> Movement -> Output

Input is an HTTP request (carrying either `Authorization: Bearer mars_pat_...` or the `mars_session` cookie) or a SQL/provider config referencing a secret name. Middleware enforces `X-MARS-Request: 1` on cookie-backed or auth-action unsafe requests and attaches `Cache-Control: no-store` plus hardening headers; `current_principal` resolves a `Principal` with role checks (`require_writer`, `require_admin`); `SecretStore.resolve` / `reveal` decrypts Fernet ciphertext using `<MARS_DATA_DIR>/secret.key` strictly in memory for the single call. Output is an authorized `Principal` or an in-memory credential that is never persisted back to DB or returned by any route.

## Why this shape

An invalid `Authorization: Bearer` header explicitly fails with `401` rather than falling back to the session cookie (`deps.py:74-81`, `security.py:55-60`), preventing CSRF middleware bypass. Deriving the cookie HMAC key from `secret.key` with a domain prefix (`mars-session-v1`) separates cookie signatures from secret ciphertext while keeping backup/recovery to one key file (`auth.py:90-93`).

## Steps

1. `install_browser_security` middleware blocks unsafe `/api/*` requests authenticated by cookie (or targeting `/api/auth/{login,logout}`) unless `X-MARS-Request: 1` is present, and adds `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin` (`backend/app/security.py:48-71`).
2. `POST /api/auth/login` checks per-process `login_limiter.retry_after()` before verifying Argon2id password hashes (`backend/app/routes/auth.py:28-74`, `backend/app/security.py:13-45`).
3. `current_principal` authenticates bearer tokens first (`verify_api_token`, updating `last_used_at`), or falls back to `verify_session_token` only when no `Authorization` header is present (`backend/app/deps.py:68-93`, `backend/app/auth.py:109-185`).
4. Role dependencies (`require_writer`, `require_admin`) gate mutating and admin routes (`backend/app/deps.py:96-111`).
5. `SecretStore.resolve()` / `reveal()` decrypts Fernet values at submission time (`submitter.py:127,229`) or provider call time (`routes/ai.py:29`, `routes/schemaregistry.py:33`, `updates.py`), and `SecretStore.redact()` scrubs known values from error summaries (`backend/app/secrets.py:127-194`).

## If you change this

- **Hits:**
  - `backend/app/security.py`, `backend/app/auth.py`, `backend/app/deps.py`, `backend/app/secrets.py`
  - `backend/app/routes/auth.py`, `routes/users.py`, `routes/secrets.py`
  - `frontend/src/lib/api.js` (must keep sending `X-MARS-Request: 1` on mutating calls)
  - `backend/tests/test_auth.py`, `test_auth_http.py`, `test_security_http.py`, `test_secrets.py`, `test_ai_settings_security.py`
- **Does not hit:**
  - `/healthz`, `/readyz`, `/metrics` (intentionally unauthenticated; mounted directly on `app` in `backend/app/main.py:145-163`)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/security.py` | Browser CSRF header check, security headers, login throttle |
| `backend/app/auth.py`, `deps.py` | Password/PAT hashing, stateless session cookies, RBAC dependencies |
| `backend/app/secrets.py` | Key lifecycle, Fernet encryption, `${secret:name}` resolution and redaction |

## See

- Objects: [User](../objects/platform/user.md), [Secret](../objects/platform/secret.md)
- Source: [auth.py](../../backend/app/auth.py), [security.py](../../backend/app/security.py), [secrets.py](../../backend/app/secrets.py)
- Policy: [SECURITY.md](../../SECURITY.md)
