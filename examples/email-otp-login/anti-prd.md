# Anti-PRD: Email OTP login

**Source PRD:** `examples/email-otp-login/prd.md`
**Owner:** QA
**Last updated:** 2026-12-09

## Purpose and scope

Lists what Email OTP login must always do and must never do, so every rule maps to a positive or negative test case.

**Covered:** **Log in** page, code entry page, `POST /auth/otp/send`, `POST /auth/otp/verify`, the login email, the 30-day session.

**Not covered (out of scope in the PRD):** SMS or authenticator-app codes, account creation, admin login.

## Risk assessment

High impact means security, privacy, money or data loss. High risks need at least one P1 test case.

| Area | Risk | Likelihood | Impact | Priority | Covered by |
| --- | --- | --- | --- | --- | --- |
| `POST /auth/otp/verify` | Code guessed by brute force | Med | High | P1 | AR-05, AR-06 |
| `POST /auth/otp/send` | Response reveals which emails have accounts | High | High | P1 | AR-07 |
| `POST /auth/otp/send` | Email bombing a victim's inbox | Med | Med | P1 | AR-08 |
| Code lifecycle | Old, used or expired code still works | Med | High | P1 | AR-10, AR-11, AR-12 |
| Logs and URLs | Code leaks into logs or URLs | Low | High | P1 | AR-09 |
| Email provider | Provider down leaves user stuck with no message | Med | Med | P2 | AR-14 |

## Expected behaviour baseline

These paths must always work. Each maps to at least one positive test case.

| ID | Happy path | Must result in |
| --- | --- | --- |
| HP-01 | User enters a registered email and taps **Send code** | One email with a 6-digit code arrives; page shows **Enter the code we sent to <email>** |
| HP-02 | User enters the correct code within 10 minutes and taps **Verify** | User lands on **Dashboard**, logged in |
| HP-03 | User taps **Resend code** after 30 seconds | New code arrives; only the new code works |
| HP-04 | User returns within 30 days on the same device | User is still logged in |
| HP-05 | User enters their email in different letter case | Same account receives the code |

## Anti-requirements

Each line is a "must never" rule. Breaking one is a defect. Rules that cover a gap in the PRD are listed again under *Open questions*.

### Invalid input and validation

- **AR-01** Never send a code to an invalid email format (missing @, spaces, no domain).
- **AR-02** Never accept a code that is not exactly 6 digits, in the UI or the API.
- **AR-03** Never accept leading or trailing spaces in the email as a different address.

### Abuse, security and permissions

- **AR-04** Never log in a user with a code issued for a different email.
- **AR-05** Never accept more than 5 wrong codes for one issued code.
- **AR-06** Never let rate limits be bypassed by calling the API directly.
- **AR-07** Never reveal whether an email has an account (same message, status and timing).
- **AR-08** Never send more than 5 codes to one email in 1 hour.
- **AR-09** Never write the code into logs, URLs or analytics events.

### Edge cases and limits

- **AR-10** Never accept a code after 10 minutes (boundary: 9:59 works, 10:01 fails).
- **AR-11** Never accept a code twice.
- **AR-12** Never accept an old code after a new one was requested.
- **AR-13** Never log the user in twice or create two sessions on a double tap of **Verify**.

### Failures and recovery

- **AR-14** Never show **Enter the code we sent** when the email provider failed to accept the message.
- **AR-15** Never lose the entered email when the user refreshes the code entry page.

## Test data

| Name | Value or how to get it | Used by |
| --- | --- | --- |
| Registered user | `qa.otp+1@example.com` | Most cases |
| Second registered user | `qa.otp+2@example.com` | TC-N06 |
| Unregistered email | `nobody.otp@example.com` | TC-N09, TC-N10 |
| Mail inbox | Test mail catcher (e.g. Mailpit) on staging | All cases that read the email |
| Clock control | Staging time-travel header or DB update of `otp.expires_at` | TC-P04, TC-P06, TC-N13 |

## Open questions

The PRD does not state these rules. The linked anti-requirements assume the safer answer.

- [ ] (AR-07) What does the page say for an unregistered email? — assumed: same message as a registered one, and no email sent — owner: Product
- [ ] (AR-08) What is the send limit per email? — assumed: 5 per hour — owner: Product
- [ ] (AR-08) Is there also a limit per IP address? — assumed: yes, 20 per hour — owner: Security
- [ ] (AR-14) What does the user see when email sending fails? — assumed: **We couldn't send the code. Try again.** — owner: Product
- [ ] (HP-04) Does logging out on one device end sessions on others? — assumed: no — owner: Product
