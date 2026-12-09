# PRD: Email OTP login

> Example PRD for the Anti-PRD kit. The product and its rules are made up.

## Problem

Users forget passwords and abandon login. We want a password-free login with a one-time code sent by email.

## Goals

- Users can log in with only their email address and a 6-digit code.
- Login takes under 60 seconds for most users.

## Non-goals

- SMS or authenticator-app codes.
- Account creation (sign-up stays as it is).
- Admin login.

## User flow

1. On the **Log in** page the user enters their email and taps **Send code**.
2. We email a 6-digit numeric code. The page shows **Enter the code we sent to <email>**.
3. The user enters the code and taps **Verify**.
4. On success the user lands on their **Dashboard**, logged in.

## Requirements

- R1. The code is 6 digits and valid for 10 minutes.
- R2. A code can be used once.
- R3. After 5 wrong codes the code is invalidated and the user must request a new one.
- R4. **Resend code** is available after 30 seconds. Requesting a new code invalidates the old one.
- R5. The session lasts 30 days on the device.
- R6. Email addresses are not case-sensitive.
