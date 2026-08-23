# Design Doc for Story 5 – User Registration

## Problem Statement
We need a robust user registration flow that allows new visitors to create an account, validates their email and password strength, optionally captures a newsletter opt‑in flag, and sends a confirmation email containing an activation link. Upon successful registration, the user should automatically receive the *reader* role.

The key functional requirements are:
1. **Email validation** – ensure syntactically valid and unique emails.
2. **Password strength check** – enforce minimum length and character variety.
3. **Optional newsletter opt‑in** – record the preference without making it mandatory.
4. **Confirmation email** – dispatch an activation link that must be clicked before account becomes active.
5. **Role assignment** – default to the *reader* role for all new accounts.

The flow should be user‑friendly, secure, and scalable across multiple application environments (dev/staging/production).

## Approach
1. **API Endpoint** – Create a `POST /api/v1/auth/register` route that accepts `{email, password, newsletterOptIn?}`. The endpoint will:
   * Validate the email format.
   * Ensure the email is not already registered.
   * Run password strength checks.
   * Persist a new user record with status *pending_activation* and a generated activation token.
   * Store the newsletter preference in the user profile.
2. **Email Service** – Leverage an existing mailer component to send a confirmation email containing the activation link (`/activate?token=...`). The link will point to a separate endpoint `GET /api/v1/auth/activate` that verifies the token, activates the account (sets status *active*), and assigns the default role.
3. **Data Model Changes** – Add fields to the User entity: `status`, `activation_token`, `newsletter_opt_in`. Ensure indexes on `email` for uniqueness.
4. **Business Logic Layer** – Implement service functions (`registerUser`, `activateAccount`) with clear validation and error handling.
5. **Security** – Hash passwords using a strong algorithm (e.g., bcrypt) before persisting. Store tokens securely, set reasonable expiry (24h).
6. **Testing Strategy** – Unit tests for validators, services; integration tests for the API endpoints including email dispatch simulation.

The architecture will use existing layers: controller → service → repository → database. No new external dependencies are introduced beyond current mailer support.

## Alternatives Considered
1. **Self‑contained activation token in URL** – We chose a separate `activate` endpoint rather than embedding the token directly in the registration response to keep flow stateless and avoid exposing sensitive tokens.
2. **Immediate account creation with role assignment** – We rejected creating active accounts immediately; deferred activation reduces spam/bot registrations and aligns with common security practices.
3. **Third‑party authentication provider (OAuth/OpenID)** – Not suitable because the requirement explicitly calls for email/password registration and newsletter opt‑in handling within our domain.

## Test Strategy
- **Unit Tests**
  * Email validator handles valid/invalid cases.
  * Password strength checker enforces policy.
  * `registerUser` returns errors for duplicate emails, weak passwords.
  * Activation service correctly validates tokens and updates status.
- **Integration Tests**
  * End‑to‑end register flow: POST to `/register`, verify pending user in DB, mock email sending.
  * Follow activation link, ensure account becomes active and role is assigned.
  * Attempt reusing the same activation token – should fail.
- **Out of Scope**
  * Email delivery reliability tests against real SMTP server (handled by existing mailer integration tests).

## Rollout / Rollback
The change will be deployed in a single feature branch. On merge, any new users created before the activation link expiry will be automatically cleaned up via a scheduled job to avoid stale pending accounts.
If a regression is discovered post‑deployment, revert the PR – this reverts database migrations and removes all associated routes.

## Open Questions
- **Email uniqueness enforcement**: Should we check case sensitivity? (Current system treats `Foo@bar.com` as distinct from `foo@bar.com`.)
- **Newsletter opt‑in persistence**: Is the field required for analytics, or can it be omitted from the initial user record and set later?
- **Token expiry policy**: 24h is a placeholder; should we expose this via configuration?

---
*This design doc is a draft awaiting human approval before any implementation commences.*