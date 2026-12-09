# Anti-PRD: PRD → Anti-PRD → Test Cases

A small, repeatable way to turn any PRD into senior-level QA documentation that lives next to the code, with test cases your team can edit in Excel, Numbers or Google Sheets.

| Step | Output | Question it answers |
| --- | --- | --- |
| 1. PRD | `prd.md` | What should we build? |
| 2. Anti-PRD | `anti-prd.md` | What can go wrong, and what must it **never** do? |
| 3. Test cases | `test-cases.csv` → `.xlsx` + `.md` | How do we prove both? |

A PRD describes the happy path. An Anti-PRD turns every requirement, limit and assumption into a "must never" rule, ranked by risk, so negative and edge-case tests come from a checklist instead of from memory.

See [`examples/email-otp-login/`](examples/email-otp-login/) for a complete worked example: 5 happy paths, 15 anti-requirements, 28 test cases.

## Folder layout in a project

```
docs/qa/
  <feature-slug>/
    prd.md              # the source PRD, converted to Markdown
    anti-prd.md         # scope, risks, happy paths, anti-requirements, test data, open questions
    test-cases.csv      # SOURCE OF TRUTH for test cases (Linear / TestRail / Sheets import)
    test-cases.xlsx     # generated: dropdowns, filters, colour-coded status, live Summary sheet
    test-cases.md       # generated: readable table, summary and traceability matrix
```

One folder per feature. Docs change in the same pull request as the code they describe.

## How to use it

### With Claude Code (recommended)

1. Copy `.claude/skills/anti-prd/` (including `scripts/`) into your project's `.claude/skills/` folder, or into `~/.claude/skills/` to use it in every project.
2. Put the PRD in the repo, or have it ready to paste.
3. Ask Claude Code: `Create the Anti-PRD and test cases for docs/qa/<feature>/prd.md`.

Claude Code then works like a senior QA engineer:

1. **Reads the PRD and the code**, so many open questions are answered from the code (with file and line).
2. **Analyses risk** and picks test design techniques per rule: equivalence partitioning, boundary values, decision tables, state transitions, error guessing, security, accessibility.
3. **Asks you** about rules it can't settle that would change an expected result or a P1 priority (limits, roles, error messages). Everything else becomes an open question with a safe assumption written down.
4. **Shows you a draft** of the happy paths, anti-requirements and test cases, and changes it until you approve.
5. **Writes the files** and runs the checks.

To change cases later, edit the workbook or ask Claude Code: `Add a test for X to docs/qa/<feature>` or `Import my Excel edits for docs/qa/<feature>`.

### By hand

1. Copy `templates/` into `docs/qa/<feature>/`.
2. Fill in `anti-prd.md`: scope → risks → happy paths → anti-requirements → test data → open questions.
3. Write test cases in `test-cases.csv` (or in `test-cases.xlsx`, then run `import`).
4. Run `build` to regenerate the `.md` and `.xlsx` and check coverage.

## Editing test cases

`test-cases.csv` is the single source of truth. Edit it whichever way suits you:

| You edit | Then run |
| --- | --- |
| `test-cases.xlsx` in Excel / Numbers | `python3 .claude/skills/anti-prd/scripts/qa_docs.py import docs/qa/<feature>` |
| `test-cases.csv` in an editor or Google Sheets (download as CSV) | `python3 .claude/skills/anti-prd/scripts/qa_docs.py build docs/qa/<feature>` |
| Nothing, just checking coverage | `python3 .claude/skills/anti-prd/scripts/qa_docs.py check docs/qa/<feature>` |

- The workbook has dropdowns for Type, Level, Technique, Priority and Status, frozen headers, filters, colour-coded status, and a **Summary** sheet that updates as you edit.
- You can add your own columns (for example `Sprint` or `Device`). They are kept on import and build.
- `build` remembers what it last wrote (in a hidden `qa_docs` sheet), so it can tell which side you edited:
  - Only the CSV changed: `build` just runs.
  - Only the workbook changed: `build` stops and asks you to `import` first, so you never lose test results.
  - Both changed: `build` and `import` both stop, because either one would overwrite the other side's edits. Copy the changes across, then run `build --force` (CSV wins) or `import --force` (workbook wins).
- To change dropdown values (for example add a `Skipped` status), edit `CHOICES` at the top of `qa_docs.py`.
- `test-cases.md` is regenerated on every build: don't edit it by hand. Its **Environment** and **Build or commit** lines are kept.

The script needs only Python 3.8+ (preinstalled on macOS), no packages.

## Writing rules

- **Risks:** one row per thing that can go wrong, with likelihood and impact. High impact = security, privacy, money or data loss. Every high risk gets a P1 case.
- **Happy paths (HP-xx):** one row per user-visible behaviour that must always work. Each gets at least one positive test.
- **Anti-requirements (AR-xx):** one sentence each, starting with "Never", written as `- **AR-01** Never …`. Grouped into four categories:
  1. Invalid input and validation
  2. Abuse, security and permissions
  3. Edge cases and limits
  4. Failures and recovery
- **Test cases (TC-Pxx / TC-Nxx):** P for positive, N for negative. Every HP and every AR is covered at least once. Each case has preconditions, concrete test data, numbered steps and one observable expected result. IDs are never renumbered.
- **Priority:** P1 blocks release (security, privacy, data loss, money, broken core flow). P2 must be fixed before the next release (wrong behaviour with a workaround). P3 can wait (cosmetic or rare).
- **Tags:** `smoke` (run on every build), `regression`, `automate`, `manual`.
- **Status:** Not run, Pass, Fail, Blocked. A Fail needs a Bug link.
- **Gaps:** if the PRD doesn't state a rule, write the anti-requirement for the safer behaviour and list it under *Open questions* with the assumption. Never guess silently.

## Test case columns

| Column | What goes in it |
| --- | --- |
| ID | `TC-P01` (positive) or `TC-N01` (negative) |
| Title | Short and specific: "Rejects code after 5 wrong attempts" |
| Type | Positive / Negative |
| Area | Screen, endpoint or component: `Log in page`, `POST /auth/otp/verify` |
| Level | UI / API / Integration / Data / Other |
| Technique | Happy path, Equivalence partitioning, Boundary value, Decision table, State transition, Error guessing, Security, Accessibility, Performance, Compatibility, Exploratory |
| Covers | HP and AR IDs, space separated |
| Requirement | The HP or AR text, so the row stands alone in a test tool |
| Preconditions | State before the test |
| Test Data | Exact values |
| Steps | Numbered, one action per line |
| Expected Result | What the tester sees or checks: UI text, HTTP status, DB row, log line |
| Priority | P1 / P2 / P3 |
| Tags | smoke, regression, automate, manual |
| Status, Actual Result, Tester, Date Tested, Bug | Filled in while testing |

## Definition of done for a feature's QA docs

- [ ] Every PRD requirement maps to at least one HP or AR
- [ ] Every high risk has at least one P1 test case
- [ ] `qa_docs.py check` reports 0 errors (every HP and AR covered, valid values, no duplicate IDs)
- [ ] Every P1 case has concrete steps and an observable expected result
- [ ] Open questions are answered or have an owner
