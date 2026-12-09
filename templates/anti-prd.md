# Anti-PRD: <Feature name>

**Source PRD:** `docs/qa/<feature-slug>/prd.md`
**Owner:** <name>
**Last updated:** <YYYY-MM-DD>

## Purpose and scope

<One or two sentences: what this Anti-PRD covers and how it maps to tests.>

**Covered:** <screens, endpoints, integrations, background jobs>

**Not covered (out of scope in the PRD):** <copy the PRD's non-goals>

## Risk assessment

High impact means security, privacy, money or data loss. High risks need at least one P1 test case.

| Area | Risk | Likelihood | Impact | Priority | Covered by |
| --- | --- | --- | --- | --- | --- |
| <screen / endpoint> | <what can go wrong> | High / Med / Low | High / Med / Low | P1 | AR-01 |

## Expected behaviour baseline

These paths must always work. Each maps to at least one positive test case.

| ID | Happy path | Must result in |
| --- | --- | --- |
| HP-01 | <user action> | <observable result> |

## Anti-requirements

Each line is a "must never" rule. Breaking one is a defect. Rules that cover a gap in the PRD are listed again under *Open questions*. Keep the `- **AR-01** Never …` format: `qa_docs.py` reads it.

### Invalid input and validation

- **AR-01** Never <accept / enable / store> <bad input> ...

### Abuse, security and permissions

<!-- - **AR-02** Never <expose / allow / trust> ... -->

### Edge cases and limits

<!-- - **AR-03** Never <break / duplicate / lose> when <boundary, concurrency, unusual data> ... -->

### Failures and recovery

<!-- - **AR-04** Never <show / block / leave stuck> when <dependency fails> ... -->

## Test data

| Name | Value or how to get it | Used by |
| --- | --- | --- |
| <account / fixture / tool> | <value> | TC-P01 |

## Open questions

The PRD does not state these rules. The linked anti-requirements assume the safer answer.

- [ ] (AR-xx) <question> — assumed: <safer answer> — owner: <name>
- [x] (AR-xx) <question> — answer: <answer> (<user, date> or <path/file.ts:42>)
