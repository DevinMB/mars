---
type: object
title: User (+ ApiToken)
description: Role-based account (admin, editor, viewer) with Argon2 password hash, stateless HMAC session cookies, and bearer PATs
cluster: platform
universe: live
status: verified
entity: backend/app/models.py
verified_at: 2026-12-12
verified_ref: 6041a53
---

# User (+ ApiToken)

Product UI manages these under **Settings -> Accounts**; code and DB store `User` (`users`) and personal access tokens in `ApiToken` (`api_tokens`).

## Why this shape

MARS ships with no default credentials: on an empty DB, startup generates one `admin` password, logs it once, and sets `must_change_password = True`. Session cookies are stateless HMAC-SHA256 tokens signed with a key derived from `secret.key` (`auth.py:90-107`) and bind a fingerprint of `password_hash`, so changing a password or disabling an account immediately revokes all cookies without a session table.

## Shape

- `User`: unique `username` (64), `password_hash` (Argon2id via `argon2-cffi`), `role` (`admin` | `editor` | `viewer`), `disabled`, `last_login_at`, `must_change_password`.
- `ApiToken`: `user_id` (FK `users.id` cascade), `name`, `prefix` (indexed display prefix; token format starts with `mars_pat_`), `token_hash` (Argon2id; plaintext shown once), `expires_at`, `last_used_at`.
- FastAPI auth dependencies (`deps.py:68-111`): `current_principal` (bearer token OR session cookie, never falling back from an invalid bearer token to cookie), `require_writer` (`admin` | `editor`), `require_admin`.
- Browser CSRF/origin protection (`security.py:48-71`): unsafe `/api/*` requests using cookies or `/api/auth/{login,logout}` require `X-MARS-Request: 1`; login attempts pass through per-process `LoginLimiter`.

Citations: `backend/app/models.py:50-54`, `backend/app/models.py:187-220`, `backend/app/auth.py:36-216`, `backend/app/deps.py:68-111`, `backend/app/security.py:13-71`.

## Connected to

- **owns:** `ApiToken` (`api_tokens`, cascade delete-orphan)
- **owned-by:** none
- **joins:** [Secret](secret.md) via `secret.key` (session signing key is `sha256("mars-session-v1" || secret.key)`)
- **looks-like-but-is-not:** [Secret](secret.md) (encrypted external connection credentials, not MARS user credentials)

## If you change this

- **Hits:**
  - `backend/app/auth.py`, `backend/app/deps.py`, `backend/app/security.py`
  - `backend/app/admin.py` (CLI `create-user`, `reset-password`, `disable-user`, `issue-token`, `revoke-token`)
  - `backend/app/routes/auth.py`, `backend/app/routes/users.py`
  - `frontend/src/lib/auth.jsx`, `frontend/src/lib/api.js` (sends `X-MARS-Request: 1`), `frontend/src/pages/Admin.jsx`, `Login.jsx`, `Account.jsx`
  - `backend/tests/test_auth.py`, `test_auth_http.py`, `test_security_http.py`, `test_users_api.py`, `test_admin_cli.py`
- **Does not hit:**
  - `backend/app/portability.py` (users and tokens are never included in YAML exports)
  - `/healthz`, `/readyz`, `/metrics` (intentionally unauthenticated for local probes/Prometheus)

## Surfaces

| Surface | Role |
|---|---|
| `backend/app/routes/auth.py`, `users.py` | Login, password change, user & PAT administration |
| `backend/app/admin.py` | Local recovery CLI (`python -m app.admin ...`) |
| `backend/app/deps.py`, `security.py` | Per-request authn/authz, CSRF header check, login rate limit |
| `frontend/src/pages/Admin.jsx`, `Login.jsx`, `Account.jsx` | Account & token management UI |

## See

- Source: [models.py](../../../backend/app/models.py)
- Auth: [auth.py](../../../backend/app/auth.py)
- Security: [security.py](../../../backend/app/security.py)
- Security policy: [SECURITY.md](../../../SECURITY.md)
