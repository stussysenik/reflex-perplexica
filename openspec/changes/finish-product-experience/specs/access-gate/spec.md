# access-gate Delta

## ADDED Requirements

### Requirement: Shared-password route protection
Every application route (including `/s/{slug}` share pages and `/showcase`) SHALL require a valid gate session and SHALL redirect unauthenticated visitors to `/login`, preserving the originally requested path; when no gate password is configured via `FYOA_GATE_PASSWORD`, the gate SHALL be disabled so development and tests run unauthenticated.

#### Scenario: Unauthenticated visitor is redirected

- **WHEN** a visitor without a valid gate session requests `/c/some-chat`
- **THEN** they are redirected to `/login` and, after successful login, land on `/c/some-chat`

#### Scenario: Gate disabled in development

- **WHEN** `FYOA_GATE_PASSWORD` is unset and any route is requested
- **THEN** the page loads without redirect and no login is required

#### Scenario: Password comparison is constant-time

- **WHEN** a submitted password is checked against the configured secret
- **THEN** the comparison uses a constant-time digest comparison and the secret is never sent to or rendered on the client

### Requirement: Designed login page
The `/login` page SHALL be a full-viewport, on-brand entrance — FYOA wordmark, a single password field, and a submit control — that on failure plays a brief shake animation and announces an error via a polite live region while keeping focus in the field, and on success plays a short exit transition before redirecting.

#### Scenario: Wrong password feedback

- **WHEN** a visitor submits an incorrect password
- **THEN** the login card shakes (~300 ms), an error message appears in a `aria-live="polite"` region, and focus remains in the password field

#### Scenario: Successful entry

- **WHEN** a visitor submits the correct password
- **THEN** a session is established, the login view exits with a brief fade/blur (~180 ms), and the visitor is redirected to their original destination (default `/`)

#### Scenario: Already authenticated visitor

- **WHEN** a visitor with a valid session opens `/login`
- **THEN** they are redirected to `/` without seeing the form

### Requirement: Derived-token session persistence
Gate sessions SHALL persist as a cookie holding a token deterministically derived from the configured password (HMAC-SHA256 over a fixed context string) with an expiry of 30 days, verified server-side by recomputation, so that rotating the password immediately invalidates all existing sessions without any server-side session storage.

#### Scenario: Session survives revisit

- **WHEN** a visitor who logged in yesterday returns to the app
- **THEN** their cookie verifies and no login is required

#### Scenario: Password rotation fails closed

- **WHEN** `FYOA_GATE_PASSWORD` is changed and a visitor returns with a cookie derived from the old password
- **THEN** verification fails and the visitor is redirected to `/login`
