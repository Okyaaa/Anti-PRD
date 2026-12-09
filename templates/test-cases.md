# Test cases: <Feature name>

**Anti-PRD:** `anti-prd.md`  
**Edit in:** `test-cases.csv` or `test-cases.xlsx`, then run `qa_docs.py build` (this file is regenerated)  
**Environment:** <local / staging / production>  
**Build or commit:** <sha>

2 test cases: 1 positive and 1 negative (P1: 1, P2: 1, P3: 0). P1 blocks release, P2 must be fixed before the next release, P3 can wait.

## Summary

| Group | Total | Not run | Pass | Fail | Blocked |
| --- | --- | --- | --- | --- | --- |
| All | 2 | 2 | 0 | 0 | 0 |
| P1 | 1 | 1 | 0 | 0 | 0 |
| P2 | 1 | 1 | 0 | 0 | 0 |
| P3 | 0 | 0 | 0 | 0 | 0 |
| Positive | 1 | 1 | 0 | 0 | 0 |
| Negative | 1 | 1 | 0 | 0 | 0 |

## Test cases

| ID | Title | Type | Level | Covers | Preconditions | Test Data | Steps | Expected Result | Priority | Tags | Status | Actual Result | Tester | Date Tested | Bug |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TC-P01 | <short specific title> | Positive | UI | HP-01 | <state before the test> | <exact values> | 1. <first action><br>2. <second action> | <what the tester sees or checks> | P1 | smoke | Not run |  |  |  |  |
| TC-N01 | <short specific title> | Negative | API | AR-01 | <state before the test> | <exact values> | 1. <first action><br>2. <second action> | <observable result: UI text / HTTP status / DB / log> | P2 | regression | Not run |  |  |  |  |

## Traceability

| Requirement | Text | Test cases |
| --- | --- | --- |
| HP-01 | <user action> → <observable result> | TC-P01 |
| AR-01 | Never <accept / enable / store> <bad input> ... | TC-N01 |
