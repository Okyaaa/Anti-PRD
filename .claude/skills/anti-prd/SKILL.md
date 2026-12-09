---
name: anti-prd
description: Turn a PRD into senior-QA documentation — an Anti-PRD (risks, happy paths, "must never" anti-requirements, open questions) plus positive and negative test cases the user can edit in CSV or Excel, under docs/qa/<feature>/. Use when asked for an Anti-PRD, test cases, negative test cases, edge cases or QA docs from a PRD or spec, or to change existing test cases.
---

# Anti-PRD → test cases

Work as a senior QA engineer: think in risks, use test design techniques on purpose, ask about rules you can't settle, and let the user review the cases before they are written. Output goes in `docs/qa/<feature-slug>/`:

| File | Contents | Who edits it |
| --- | --- | --- |
| `prd.md` | The source PRD as Markdown (convert PDF/Docx if needed; keep wording unchanged) | Product |
| `anti-prd.md` | Scope, risks, happy paths, anti-requirements, test data, open questions | QA |
| `test-cases.csv` | **Source of truth** for test cases | QA, by hand or via Excel |
| `test-cases.xlsx` | Generated workbook with dropdowns, filters and a live Summary sheet | QA and testers |
| `test-cases.md` | Generated readable view with summary and traceability | Nobody: regenerated |

If `templates/` from the Anti-PRD kit exists in the repo, follow its layout exactly.

The helper script is `scripts/qa_docs.py` next to this file (standard library only). Below, `QA` means `python3 <this skill's folder>/scripts/qa_docs.py`.

- `QA build <folder>`: CSV → `.md` + `.xlsx`, then runs the checks. Refuses if the `.xlsx` has edits that are not in the CSV.
- `QA import <folder>`: `.xlsx` → CSV, then build. Use after the user edited the workbook.
- `QA check <folder>`: coverage and format checks only.

## Steps

### 1. Gather context

1. **Find the PRD.** Use the path or paste the user gave. If none, look in `docs/`, `docs/qa/` and the repo root. If several match, ask which one.
2. **Pick the slug.** Kebab-case from the feature name, e.g. `email-otp-verification`. If the folder already exists, go to *Changing existing test cases* instead of overwriting.
3. **Read the code that implements the feature** (routes, handlers, validators, components, config, feature flags, existing tests). Use it to answer questions the PRD leaves open (note file and line), and to find behaviour the code has but the PRD doesn't mention. Never change application code as part of this skill.

### 2. Analyse like a senior QA

Before writing any case, work out:

- **Risks.** For each area (screen, endpoint, integration, job), what can go wrong, how likely it is and how bad it would be. Impact counts double for security, money, data loss and privacy. High risks get more cases and P1.
- **Techniques.** Pick per rule, not by habit:
  - *Equivalence partitioning* for each input: one valid class, each distinct invalid class.
  - *Boundary value* for every limit: exact limit, limit − 1, limit + 1 (length, count, time, amount).
  - *Decision table* when two or more conditions combine (role × state × flag).
  - *State transition* for anything with a lifecycle (pending → verified → expired); test invalid transitions too.
  - *Error guessing* from experience: double submit, back button, refresh, two tabs, slow network, copy-paste with spaces, non-Latin text, apostrophes, emoji, time zones, DST.
  - *Security* for every input and every resource ID: bypass the UI and call the API directly, another user's ID, missing or expired auth, replay, enumeration, secrets in logs or URLs.
  - *Accessibility* for new UI: keyboard only, focus order, screen-reader labels, error messages announced, contrast.
  - *Performance* and *Compatibility* only when the PRD states a target or the risk is real.
- **Levels.** UI for what the user sees, API for rules the server must enforce, Integration for external services. Server rules need an API case even when the UI blocks the input.
- **Test data and preconditions** each case needs, so any tester can run it without asking.

### 3. Ask the user when unsure

Collect every rule the PRD and the code don't settle. Then:

- **Ask now** (with the AskUserQuestion tool if available, otherwise in chat) about the ones that would change an expected result or a P1 priority: limits, timeouts, roles and permissions, error messages shown to users, what happens to existing data, which platforms are in scope. At most 4 questions in one batch. Each option states a concrete answer; put the safer answer first and mark it "(Recommended)". Mention the AR it affects.
- **Don't ask** about things you can pick a safe default for, or that don't change what a tester checks. Write the AR for the safer behaviour and list it under *Open questions*.
- If the user says "you decide" or doesn't answer, use the safer behaviour and keep the question open with that assumption written down.
- Never present an answer you guessed as a PRD fact.

### 4. Draft and review with the user

Show a draft in chat **before writing any file**:

1. The happy paths and anti-requirements (ID and one line each).
2. The test cases as a compact table: `ID | Title | Covers | Technique | Priority`.
3. Counts (positive, negative, P1) and the top risks it covers.

Then ask: *"Write these files, or what should I change?"* Apply changes the user asks for (add, remove, merge, reprioritise, reword) and show the changed rows only. Repeat until they approve. If the user said up front to skip review, skip this step and say so in the report.

### 5. Write the files

**`anti-prd.md`** (from `templates/anti-prd.md`):

- **Purpose and scope:** what is covered (screens, endpoints, integrations) and what is out of scope, copied from the PRD's non-goals.
- **Risk assessment:** table `Area | Risk | Likelihood | Impact | Priority | Covered by`.
- **Expected behaviour baseline:** table `ID | Happy path | Must result in`, IDs `HP-01`…, one per user-visible behaviour in the PRD's flow and requirements.
- **Anti-requirements:** one sentence each, starting with "Never", IDs `AR-01`… numbered across all groups, written as `- **AR-01** Never …` (the script parses this format), in four groups:
  1. Invalid input and validation: formats, required fields, lengths, types, client-side checks bypassed via the API
  2. Abuse, security and permissions: rate limits, brute force, replay, IDOR / acting on another user's data, data exposure, secrets in logs/URLs/storage, user enumeration
  3. Edge cases and limits: boundaries (exact limit, limit ± 1), concurrency and double submits, duplicates, timing, unusual data (long text, non-Latin, apostrophes)
  4. Failures and recovery: each external dependency down or slow, restarts, partial failures, network loss, user going back or refreshing
- **Test data:** accounts, roles, fixtures and tools the cases need.
- **Open questions:** checklist `- [ ] (AR-xx) question — assumed: <safer answer> — owner: <name>`. Questions the user answered in step 3 become `- [x] (AR-xx) question — answer: … (user, <date>)`. Questions the code answered: `- [x] … — answer: … (path/file.ts:42)`.

**`test-cases.csv`** with exactly these columns, in this order:

`ID,Title,Type,Area,Level,Technique,Covers,Requirement,Preconditions,Test Data,Steps,Expected Result,Priority,Tags,Status,Actual Result,Tester,Date Tested,Bug`

- `ID`: `TC-P01`… for positive, `TC-N01`… for negative. Never renumber existing IDs; new cases take the next free number.
- `Title`: short, specific: "Rejects code after 3 failed attempts", not "Test OTP".
- `Type`: `Positive` or `Negative`.
- `Area`: the screen, endpoint or component, e.g. `Login form`, `POST /otp/verify`.
- `Level`: `UI`, `API`, `Integration`, `Data` or `Other`.
- `Technique`: one of the techniques in step 2 (`Happy path` for plain positive cases).
- `Covers`: one or more `HP-xx` / `AR-xx`, separated by spaces.
- `Requirement`: the HP or AR text, repeated, so the row stands alone in a test tool.
- `Preconditions` and `Test Data`: the state and the exact values needed.
- `Steps`: numbered, one action per line (`1. …` newline `2. …`), concrete values (real-looking emails, exact numbers, exact timings).
- `Expected Result`: observable: UI text or state, HTTP status and body, DB row, log line, email received. One expected outcome per case; split cases that check unrelated things.
- `Priority`: P1 = security, privacy, data loss, money, or a broken core happy path (blocks release). P2 = wrong behaviour with a workaround (fix before next release). P3 = cosmetic or rare (can wait).
- `Tags`: any of `smoke` (the few P1 cases to run on every build), `regression`, `automate` (stable, repeatable, worth automating), `manual` (needs a human: visual, email on a real device, exploratory).
- `Status`: `Not run`. Leave `Actual Result`, `Tester`, `Date Tested`, `Bug` empty.
- Coverage: every HP and AR at least once; security ARs usually need one UI and one API case.

Then run `QA build docs/qa/<feature-slug>`. It writes `test-cases.md` and `test-cases.xlsx`. Never write those two by hand.

### 6. Check before finishing

`QA build` runs the checks. Fix every ERROR and re-run. Then check yourself:

- every HIGH risk in the risk table has at least one P1 case
- every limit has exact, −1 and +1 cases
- no two cases test the same thing with the same data
- no `|` in `anti-prd.md` tables unless escaped as `\|`

### 7. Report back

In a few lines: the folder, counts of HP, AR and test cases (positive, negative, P1, smoke), what the user decided in steps 3 and 4, the open questions that matter most (highest risk first), and how to edit: *open `test-cases.xlsx`, edit, save, then ask me to import it, or run `QA import`*.

## Changing existing test cases

When the folder already exists, or the user asks to add, change or remove cases:

1. If `test-cases.xlsx` is newer than or differs from the CSV (`QA check` warns about it), run `QA import` first so the user's Excel edits are not lost.
2. Edit `test-cases.csv` only. Keep existing IDs and every value the user entered in `Status`, `Actual Result`, `Tester`, `Date Tested`, `Bug` and any extra columns they added.
3. When the PRD changed: add HP/AR for new rules, and mark removed rules instead of deleting them (`~~AR-07~~ Removed in PRD v2`), then delete or retarget the cases that covered them, after showing the user which ones.
4. Run `QA build` and report what changed (added, edited, removed IDs).

## Style

- Plain, short sentences; one rule per line.
- No invented requirements presented as PRD facts: anything not in the PRD or code is an assumption listed under Open questions.
- Keep the user's product terms and UI labels exactly as written in the PRD.
