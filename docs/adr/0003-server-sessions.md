# ADR-03. Server sessions for sign-in

Status: accepted for the MVP. Date: December 2026.

**Issue.** The browser needs a way to stay signed in without exposing the account. Linked requirements: FR-01, NFR-02, NFR-05, S3.

**Criteria.** Sign-out works at once; page scripts cannot read the secret; few parts to build and test.

| Option | Sign-out | Secret in the browser | Extra work |
|---|---|---|---|
| Django session cookie | Immediate, the server deletes the session | HttpOnly cookie, scripts cannot read it | CSRF token on every change |
| JWT in localStorage | The token works until it expires | Any script on the page can read it | Token refresh, a blocklist for sign-out |
| JWT in an HttpOnly cookie | The token works until it expires | Scripts cannot read it | CSRF token and token refresh |

**Decision.** Django sessions with the cookie flags HttpOnly, Secure and SameSite=Lax.

**Trade-offs and consequences.** The site and the API have to share one address, and each request reads the session from the database. A native mobile app would need another method, but native apps are outside the scope. DRF does not check CSRF for anonymous visitors, so registration and sign-in need their own check. T-03 covers it.
