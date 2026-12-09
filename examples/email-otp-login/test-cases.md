# Test cases: Email OTP login

**Anti-PRD:** `anti-prd.md`  
**Edit in:** `test-cases.csv` or `test-cases.xlsx`, then run `qa_docs.py build` (this file is regenerated)  
**Environment:** <local / staging / production>  
**Build or commit:** <sha or version>

28 test cases: 8 positive and 20 negative (P1: 16, P2: 10, P3: 2). P1 blocks release, P2 must be fixed before the next release, P3 can wait.

## Summary

| Group | Total | Not run | Pass | Fail | Blocked |
| --- | --- | --- | --- | --- | --- |
| All | 28 | 28 | 0 | 0 | 0 |
| P1 | 16 | 16 | 0 | 0 | 0 |
| P2 | 10 | 10 | 0 | 0 | 0 |
| P3 | 2 | 2 | 0 | 0 | 0 |
| Positive | 8 | 8 | 0 | 0 | 0 |
| Negative | 20 | 20 | 0 | 0 | 0 |

## Test cases

| ID | Title | Type | Level | Covers | Preconditions | Test Data | Steps | Expected Result | Priority | Tags | Status | Actual Result | Tester | Date Tested | Bug |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TC-P01 | Sends a 6-digit code to a registered email | Positive | UI | HP-01 | Logged out; inbox empty | qa.otp+1@example.com | 1. Open Log in<br>2. Enter qa.otp+1@example.com<br>3. Tap Send code | Page shows "Enter the code we sent to qa.otp+1@example.com". Exactly one email arrives within 30 s with a 6-digit numeric code. | P1 | smoke, automate | Not run |  |  |  |  |
| TC-P02 | Correct code logs the user in | Positive | UI | HP-02 | TC-P01 done; code in inbox | qa.otp+1@example.com | 1. Enter the code from the email<br>2. Tap Verify | Dashboard opens, user is logged in, session cookie set with 30-day expiry. | P1 | smoke, automate | Not run |  |  |  |  |
| TC-P03 | Resend after 30 seconds sends a new working code | Positive | UI | HP-03 AR-12 | Code A requested at T0 | qa.otp+1@example.com | 1. Wait 30 s after Send code<br>2. Tap Resend code<br>3. Enter the new code B<br>4. Tap Verify | A second email with code B arrives (B differs from A). Code B logs the user in. | P1 | regression, automate | Not run |  |  |  |  |
| TC-P04 | Session survives 29 days on the same device | Positive | Integration | HP-04 | Logged in on Chrome at T0 | qa.otp+1@example.com | 1. Move clock to T0 + 29 days 23 h<br>2. Open the app | Dashboard opens without asking to log in. | P2 | regression | Not run |  |  |  |  |
| TC-P05 | Email letter case doesn't matter | Positive | UI | HP-05 | Account exists as qa.otp+1@example.com | QA.Otp+1@Example.COM | 1. Enter QA.Otp+1@Example.COM<br>2. Tap Send code<br>3. Enter the code and tap Verify | Code arrives in the qa.otp+1@example.com inbox. The existing account's Dashboard opens; no new account is created. | P2 | regression, automate | Not run |  |  |  |  |
| TC-P06 | Code still works at 9 min 59 s | Positive | API | AR-10 HP-02 | Code issued at T0; clock control available | qa.otp+1@example.com | 1. Move clock to T0 + 9:59<br>2. POST /auth/otp/verify with the code | 200 OK and a session is created. | P1 | automate | Not run |  |  |  |  |
| TC-P07 | Correct code still works after 4 wrong attempts | Positive | API | AR-05 | Fresh code issued | qa.otp+1@example.com; wrong code 000000 | 1. POST verify with 000000 four times<br>2. POST verify with the correct code | First four calls return 400 "Wrong code". Fifth call returns 200 and a session. | P1 | automate | Not run |  |  |  |  |
| TC-P08 | Code entry works with keyboard and screen reader | Positive | UI | HP-02 | Code requested; VoiceOver or NVDA on | qa.otp+1@example.com | 1. Tab to the code field<br>2. Type the code<br>3. Press Enter | Field has a spoken label ("6-digit code"), focus lands on it after Send code, Enter submits, and errors are announced. | P2 | manual | Not run |  |  |  |  |
| TC-N01 | Rejects invalid email formats in the form | Negative | UI | AR-01 | Logged out | qa.otpexample.com; qa otp@example.com; qa@; @example.com | 1. Enter each value in turn<br>2. Tap Send code | Inline error "Enter a valid email" for each value. No request to /auth/otp/send, no email sent. | P2 | regression, automate | Not run |  |  |  |  |
| TC-N02 | API rejects invalid email formats | Negative | API | AR-01 | None | {"email": "qa.otpexample.com"} | 1. POST /auth/otp/send with the body | 400 with a validation error. No email sent, no code row in the database. | P2 | automate | Not run |  |  |  |  |
| TC-N03 | Code field accepts only 6 digits | Negative | UI | AR-02 | Code requested | 12345; 1234567; 12a456; " 123456" | 1. Enter each value in turn<br>2. Tap Verify | Verify stays disabled or shows "Enter the 6-digit code". Leading/trailing spaces are trimmed before checking. | P2 | regression | Not run |  |  |  |  |
| TC-N04 | API rejects codes that are not 6 digits | Negative | API | AR-02 | Code requested | codes: 12345, 1234567, abcdef, empty | 1. POST verify with each value | 400 for each. Each call counts as a wrong attempt or is rejected before counting (record which). | P2 | automate | Not run |  |  |  |  |
| TC-N05 | Email with spaces is the same account | Negative | UI | AR-03 | Account exists as qa.otp+1@example.com | "  qa.otp+1@example.com  " | 1. Paste the email with spaces<br>2. Tap Send code | Spaces are trimmed; code goes to qa.otp+1@example.com. No second account is created. | P3 | regression | Not run |  |  |  |  |
| TC-N06 | Code for user 1 can't log in user 2 | Negative | API | AR-04 | Codes requested for both users | qa.otp+1@example.com; qa.otp+2@example.com | 1. POST verify with email qa.otp+2@example.com and user 1's code | 400 "Wrong code". No session for either user. Counts as a wrong attempt for user 2. | P1 | automate | Not run |  |  |  |  |
| TC-N07 | Code is invalidated after 5 wrong attempts | Negative | UI | AR-05 | Fresh code issued | qa.otp+1@example.com; wrong code 000000 | 1. Enter 000000 and tap Verify 5 times<br>2. Enter the correct code<br>3. Tap Verify | After the 5th wrong code: "Too many attempts. Request a new code." The correct code is then rejected. | P1 | smoke, automate | Not run |  |  |  |  |
| TC-N08 | API brute force is blocked | Negative | API | AR-06 AR-05 | Fresh code issued | qa.otp+1@example.com | 1. Send 20 verify requests with random 6-digit codes from one script, no browser | Requests 6+ return 429 or 400 "Request a new code". The correct code no longer works. | P1 | automate | Not run |  |  |  |  |
| TC-N09 | Unregistered email gets the same screen | Negative | UI | AR-07 | None | nobody.otp@example.com | 1. Enter nobody.otp@example.com<br>2. Tap Send code | Same "Enter the code we sent to …" screen as a registered email. No email is sent. | P1 | regression | Not run |  |  |  |  |
| TC-N10 | Send API doesn't reveal registered emails | Negative | API | AR-07 | None | qa.otp+1@example.com; nobody.otp@example.com | 1. POST send 10 times for each email<br>2. Compare status, body and median response time | Same status and body for both. Median times within 50 ms of each other. | P1 | automate | Not run |  |  |  |  |
| TC-N11 | 6th code in an hour is blocked | Negative | API | AR-08 AR-06 | No codes sent in the last hour | qa.otp+1@example.com | 1. POST send 5 times, 31 s apart<br>2. POST send a 6th time | Calls 1–5 send an email. Call 6 returns 429 with retry time and sends no email. | P1 | automate | Not run |  |  |  |  |
| TC-N12 | Code never appears in logs, URLs or analytics | Negative | Data | AR-09 | Log and analytics access on staging | qa.otp+1@example.com | 1. Complete TC-P01 and TC-P02<br>2. Search app logs, proxy logs and analytics events for the code | The code value is not found anywhere. URLs never contain it. | P1 | manual | Not run |  |  |  |  |
| TC-N13 | Code is rejected at 10 min 1 s | Negative | API | AR-10 | Code issued at T0; clock control available | qa.otp+1@example.com | 1. Move clock to T0 + 10:01<br>2. POST verify with the code | 400 "Code expired. Request a new code." No session. | P1 | automate | Not run |  |  |  |  |
| TC-N14 | Used code can't log in again | Negative | API | AR-11 | User logged in with code A | qa.otp+1@example.com | 1. In a private window, verify again with code A | 400 "Wrong code" or "Code already used". No new session. | P1 | automate | Not run |  |  |  |  |
| TC-N15 | Old code stops working after resend | Negative | UI | AR-12 | Code A, then code B requested | qa.otp+1@example.com | 1. Enter code A<br>2. Tap Verify | "Wrong code". Code B still works afterwards. | P1 | regression, automate | Not run |  |  |  |  |
| TC-N16 | Resend is disabled for the first 30 seconds | Negative | UI | HP-03 | Code just requested | qa.otp+1@example.com | 1. Try Resend code at 29 s<br>2. Try again at 30 s | At 29 s the button is disabled with a countdown. At 30 s it works. | P2 | regression | Not run |  |  |  |  |
| TC-N17 | Double tap on Verify creates one session | Negative | UI | AR-13 | Code requested | qa.otp+1@example.com | 1. Enter the code<br>2. Double-click Verify fast | One login, one Dashboard load, one session row in the database. | P2 | manual | Not run |  |  |  |  |
| TC-N18 | Parallel verify requests create one session | Negative | API | AR-13 AR-11 | Code requested | qa.otp+1@example.com | 1. Send 2 verify requests with the same code at the same time | Exactly one returns 200; the other returns 400. One session row. | P1 | automate | Not run |  |  |  |  |
| TC-N19 | Email provider down shows an error | Negative | Integration | AR-14 | Email provider stubbed to return 503 | qa.otp+1@example.com | 1. Enter the email<br>2. Tap Send code | "We couldn't send the code. Try again." The code entry screen is not shown. Error logged without the code. | P2 | regression | Not run |  |  |  |  |
| TC-N20 | Refresh keeps the entered email | Negative | UI | AR-15 | On the code entry page | qa.otp+1@example.com | 1. Refresh the browser<br>2. Check the page | Code entry page still shows qa.otp+1@example.com; no new code is sent on refresh. | P3 | regression | Not run |  |  |  |  |

## Traceability

| Requirement | Text | Test cases |
| --- | --- | --- |
| HP-01 | User enters a registered email and taps **Send code** → One email with a 6-digit code arrives; page shows **Enter the code we sent to <email>** | TC-P01 |
| HP-02 | User enters the correct code within 10 minutes and taps **Verify** → User lands on **Dashboard**, logged in | TC-P02, TC-P06, TC-P08 |
| HP-03 | User taps **Resend code** after 30 seconds → New code arrives; only the new code works | TC-P03, TC-N16 |
| HP-04 | User returns within 30 days on the same device → User is still logged in | TC-P04 |
| HP-05 | User enters their email in different letter case → Same account receives the code | TC-P05 |
| AR-01 | Never send a code to an invalid email format (missing @, spaces, no domain). | TC-N01, TC-N02 |
| AR-02 | Never accept a code that is not exactly 6 digits, in the UI or the API. | TC-N03, TC-N04 |
| AR-03 | Never accept leading or trailing spaces in the email as a different address. | TC-N05 |
| AR-04 | Never log in a user with a code issued for a different email. | TC-N06 |
| AR-05 | Never accept more than 5 wrong codes for one issued code. | TC-P07, TC-N07, TC-N08 |
| AR-06 | Never let rate limits be bypassed by calling the API directly. | TC-N08, TC-N11 |
| AR-07 | Never reveal whether an email has an account (same message, status and timing). | TC-N09, TC-N10 |
| AR-08 | Never send more than 5 codes to one email in 1 hour. | TC-N11 |
| AR-09 | Never write the code into logs, URLs or analytics events. | TC-N12 |
| AR-10 | Never accept a code after 10 minutes (boundary: 9:59 works, 10:01 fails). | TC-P06, TC-N13 |
| AR-11 | Never accept a code twice. | TC-N14, TC-N18 |
| AR-12 | Never accept an old code after a new one was requested. | TC-P03, TC-N15 |
| AR-13 | Never log the user in twice or create two sessions on a double tap of **Verify**. | TC-N17, TC-N18 |
| AR-14 | Never show **Enter the code we sent** when the email provider failed to accept the message. | TC-N19 |
| AR-15 | Never lose the entered email when the user refreshes the code entry page. | TC-N20 |
