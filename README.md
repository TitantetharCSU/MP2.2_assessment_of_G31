# G31 SecureTask assessment

December 11, 2026 · MP2.1 · Local evaluation of the supplied snapshot

Five requirements passed the checks performed. REQ-2 partially passed because the administrator page includes session IDs outside cookies. No unauthorized access was demonstrated. The supplied tests passed but omit expiration and do not inspect administrator HTML for token handling.

## d. Requirements compliance matrix

|Requirement|Method|Verdict|Evidence|
|-|-|-|-|
|REQ-1 · 256 bits of randomness|Inspect generator and check issued length|Pass|session\_manager.py lines 11–14 call secrets.token\_urlsafe(32). The cookie had at least 43 characters. The generator establishes the random input size, which length alone cannot prove.|
|REQ-2 · SQLite state and cookie-only ID|Inspect schema, cookie flags and admin rendering|Partial|db.py stores identity, role, theme and timestamps. HttpOnly and SameSite=Lax passed. app.py lines 222–233 embed full IDs in revocation form URLs despite truncating the visible label.|
|REQ-3 · Login rotation|Compare IDs, check former session and inspect database|Pass|Login returned 302 and changed the ID. The old ID received 302. No anonymous row remained. app.py lines 106–113 delete before issuing.|
|REQ-4 · Logout invalidation|Check protected request after logout, database and cookie clearing code|Pass|Former session received 302. Only the admin row remained after the suite. app.py lines 129–136 delete the record and call delete\_cookie at path /. Cookie expiration was reviewed in code.|
|REQ-5 · 30-minute idle and four-hour absolute limits|Set clock and activity independently in fresh fixtures|Pass|At 1,799 and 14,399 seconds the respective controls returned 200. At 1,801 and 14,401 seconds both redirected to /login and removed the row.|
|REQ-6 · Ownership and admin roles|Compare task rows before and after supplied tests and check both roles|Pass|Foreign read and delete each returned 403. Task rows were identical. Admin panel returned 403 for standard user and 200 for admin. No update route exists. Admin revocation was reviewed in code only.|

Pass applies to the sampled behavior. QAS 1's 100 ms deadline and 100% reliability were not measured. QAS 2's concurrent behavior and complete response-body confidentiality were not verified. The expiration comparisons use strict greater-than, so exact equality is accepted. Agree on inclusive deadlines and use >= if rejection must begin at the exact cutoff.

## e. Defense verification and reproduction

Use the supplied G31 snapshot with app.py, db.py, session\_manager.py, test\_security.py and requirements.txt. Copy verify.py beside those files. In a fresh Python 3.12 virtual environment run the following commands.

```sh
python -m pip install -r requirements.txt requests==2.34.2
python verify.py
```

The runner uses a temporary SQLite database and loopback port. It calls the team's existing test\_all function and adds database assertions and clock checks. No separate server is needed. Compare output with results.txt. The port and timestamps may vary. The team's requirements file omits requests.

### Case 1 · Login rotation and logout

1. Run the suite and compare the anonymous and authenticated identifiers using the REQ-3 assertion.
2. Check the protected-route result for the former anonymous session and then for the logged-out session. Both returned 302 with redirects disabled.
3. Check the final session inventory. Only the administrator remained. A redirect alone would not establish deletion because anonymous sessions also redirect.

The login and logout handlers commit deletion through delete\_session. The request loader resolves the cookie against SQLite before require\_auth permits access. The missing rows and denied requests jointly support invalidation.

### Case 2 · Task ownership

1. Start with the seeded task table. Task 3 belongs to user 2. Save every task column before running the supplied user 1 tests.
2. Check the log entries for task detail and deletion. Both returned 403.
3. Compare the ordered rows after the suite. Every value matched the original snapshot.

In app.py lines 182–212 both handlers check the owner against the server-side user ID. For a standard non-owner, abort(403) occurs before rendering task details or executing deletion.

### Case 3 · Administrator access

1. Check the standard account's admin panel result in the supplied suite.
2. Compare it with the separate administrator session on the same endpoint.
3. Confirm 403 for the standard account and 200 with the Admin Panel heading for the administrator.

The positive control shows that the route was available. The require\_admin decorator checks the loaded role before the handler reads the task and session lists. This test covers panel access only.

### Case 4 · Independent expiration limits

1. Create a fresh session at a fixed clock time for each sample.
2. Leave activity at creation for the 1,799 and 1,801 second samples. For ages 14,399 and 14,401 seconds set activity to one second before the request.
3. Request the task list and count matching session rows. Each younger control returned 200 with one row. Each older sample returned 302 to /login with zero rows.

Recent activity isolates the absolute deadline. The lookup deletes expired records before returning an identity. This demonstrates rejection on access, without establishing periodic cleanup.

## f. Omission and design gap analysis

1. **Administrative handling of session secrets.** REQ-2 limits ID transport but omits a safe revocation design. The admin form places bearer IDs in HTML and URL paths, which may enter request logs. Add an independent unique revocation reference in db.py. In app.py render and resolve only that reference under require\_admin. Verify that rendered markup and logs contain no session cookie values. This is a code-review finding. No log disclosure was demonstrated.
2. **Transport protection.** QAS 1 allows HTTP and HTTPS without a production transport rule. In session\_manager.py set secure=True for production cookies, enforce HTTPS at the proxy and enable HSTS after validating HTTPS. Keep plain HTTP confined to local development. Assert the Secure flag under production configuration.
3. **Cross-site request protection.** The specification lacks an explicit request authenticity requirement for state changes. Store a random synchronizer token per session in SQLite, include it in every POST form and validate it in app.py before processing changes. Ensure the login form has an anonymous session. Verify missing or invalid tokens leave records unchanged. This is a hardening recommendation, not a demonstrated cross-site attack.

## 

