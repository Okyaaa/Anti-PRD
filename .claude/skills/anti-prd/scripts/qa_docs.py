#!/usr/bin/env python3
"""Anti-PRD kit helper: one editable source for test cases.

test-cases.csv is the source of truth. This script:
  build   CSV  -> test-cases.md (readable view) + test-cases.xlsx (Excel with dropdowns)
  import  XLSX -> CSV, after you edited the workbook in Excel / Numbers / Google Sheets
  check   coverage and format checks only (exit code 1 if there are errors)

Usage:
  python3 qa_docs.py build  docs/qa/<feature> [--force]
  python3 qa_docs.py import docs/qa/<feature> [--force]
  python3 qa_docs.py check  docs/qa/<feature>

Standard library only (Python 3.8+). To change dropdown values (for example to add
a "Skipped" status), edit CHOICES below.
"""

import csv
import hashlib
import io
import json
import os
import re
import sys
import zipfile
from collections import OrderedDict
from datetime import date, timedelta
from xml.etree import ElementTree as ET

# ---------------------------------------------------------------- settings ---

COLUMNS = [
    "ID", "Title", "Type", "Area", "Level", "Technique", "Covers", "Requirement",
    "Preconditions", "Test Data", "Steps", "Expected Result", "Priority", "Tags",
    "Status", "Actual Result", "Tester", "Date Tested", "Bug",
]

REQUIRED = ["ID", "Title", "Type", "Covers", "Steps", "Expected Result", "Priority", "Status"]

CHOICES = OrderedDict([
    ("Type", ["Positive", "Negative"]),
    ("Level", ["UI", "API", "Integration", "Data", "Other"]),
    ("Technique", [
        "Happy path", "Equivalence partitioning", "Boundary value", "Decision table",
        "State transition", "Error guessing", "Security", "Accessibility",
        "Performance", "Compatibility", "Exploratory",
    ]),
    ("Priority", ["P1", "P2", "P3"]),
    ("Status", ["Not run", "Pass", "Fail", "Blocked"]),
])

# Columns whose dropdown only warns on other values (you can type your own).
SOFT_CHOICES = {"Level", "Technique"}

WIDTHS = {
    "ID": 9, "Title": 32, "Type": 10, "Area": 16, "Level": 10, "Technique": 20,
    "Covers": 12, "Requirement": 38, "Preconditions": 30, "Test Data": 26,
    "Steps": 50, "Expected Result": 42, "Priority": 9, "Tags": 16, "Status": 11,
    "Actual Result": 32, "Tester": 12, "Date Tested": 12, "Bug": 12,
}

CSV_NAME, MD_NAME, XLSX_NAME, ANTI_NAME = (
    "test-cases.csv", "test-cases.md", "test-cases.xlsx", "anti-prd.md")
SHEET = "Test cases"
MARK_SHEET = "qa_docs"  # hidden sheet: fingerprint of what build last wrote
DROPDOWN_ROWS = 1000

# ------------------------------------------------------------------ CSV I/O ---


def norm(value):
    return (value or "").replace("\r\n", "\n").replace("\r", "\n").strip()


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        rows = list(reader)
    if not rows:
        return list(COLUMNS), []
    header = [h.strip() for h in rows[0]]
    out = []
    for raw in rows[1:]:
        if not any(cell.strip() for cell in raw):
            continue
        out.append({h: norm(raw[i]) if i < len(raw) else "" for i, h in enumerate(header)})
    return header, out


def full_header(header):
    """Known columns first in their standard order, then any columns the user added."""
    return list(COLUMNS) + [h for h in header if h and h not in COLUMNS]


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        for r in rows:
            w.writerow([r.get(h, "") for h in header])


# ----------------------------------------------------------- requirements ---

HP_RE = re.compile(r"^\|\s*(HP-\d+)\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|")
AR_RE = re.compile(r"^\s*[-*]\s*\*\*(AR-\d+)\*\*\s*(.+?)\s*$")
REQ_RE = re.compile(r"\b(?:HP|AR)-\d+\b")


def read_anti_prd(folder):
    """Return (feature title, OrderedDict of requirement id -> text)."""
    path = os.path.join(folder, ANTI_NAME)
    reqs, title = OrderedDict(), os.path.basename(os.path.abspath(folder))
    if not os.path.exists(path):
        return title, reqs
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^#\s+Anti-PRD:\s*(.+)$", line)
            if m:
                title = m.group(1).strip()
            m = HP_RE.match(line)
            if m:
                text = m.group(2)
                if m.group(3):
                    text += " → " + m.group(3)
                reqs[m.group(1)] = text
                continue
            m = AR_RE.match(line)
            if m:
                reqs[m.group(1)] = m.group(2)
    return title, reqs


# ------------------------------------------------------------------- checks ---


def check(folder, rows=None, header=None):
    errors, warnings = [], []
    csv_path = os.path.join(folder, CSV_NAME)
    if rows is None:
        if not os.path.exists(csv_path):
            return ["%s not found" % csv_path], warnings
        header, rows = read_csv(csv_path)
    missing = [c for c in REQUIRED if c not in header]
    if missing:
        errors.append("CSV is missing columns: " + ", ".join(missing))
        return errors, warnings

    _, reqs = read_anti_prd(folder)
    if not reqs:
        warnings.append("No HP-xx or AR-xx found in %s: coverage not checked" % ANTI_NAME)

    seen, covered = set(), set()
    for n, r in enumerate(rows, start=2):
        tid = r.get("ID", "")
        where = "%s (CSV line %d)" % (tid or "row", n)
        if not tid:
            errors.append("%s: ID is empty" % where)
        elif tid in seen:
            errors.append("%s: duplicate ID" % where)
        seen.add(tid)
        if tid and not re.match(r"^TC-[PN]\d+$", tid):
            warnings.append("%s: ID should look like TC-P01 or TC-N01" % where)
        expected_type = {"TC-P": "Positive", "TC-N": "Negative"}.get(tid[:4])
        if expected_type and r.get("Type") and r.get("Type") != expected_type:
            warnings.append("%s: ID prefix says %s but Type is %s" % (where, expected_type, r.get("Type")))
        for col in REQUIRED:
            if not r.get(col):
                errors.append("%s: %s is empty" % (where, col))
        for col, allowed in CHOICES.items():
            v = r.get(col, "")
            if v and v not in allowed:
                msg = "%s: %s '%s' is not one of: %s" % (where, col, v, ", ".join(allowed))
                (warnings if col in SOFT_CHOICES else errors).append(msg)
        ids = REQ_RE.findall(r.get("Covers", ""))
        if r.get("Covers") and not ids:
            errors.append("%s: Covers has no HP-xx or AR-xx id" % where)
        for rid in ids:
            covered.add(rid)
            if reqs and rid not in reqs:
                errors.append("%s: Covers %s, which is not in %s" % (where, rid, ANTI_NAME))
        status = r.get("Status", "")
        if status == "Fail" and not r.get("Bug"):
            warnings.append("%s: Status is Fail but Bug is empty" % where)
        if status in ("Pass", "Fail", "Blocked") and not (r.get("Tester") and r.get("Date Tested")):
            warnings.append("%s: Status is %s but Tester or Date Tested is empty" % (where, status))

    for rid in reqs:
        if rid not in covered:
            errors.append("%s is not covered by any test case" % rid)

    xlsx_path = os.path.join(folder, XLSX_NAME)
    if os.path.exists(xlsx_path):
        try:
            if xlsx_has_own_edits(xlsx_path, header, rows):
                warnings.append("%s has edits that are not in the CSV: run `import`" % XLSX_NAME)
        except Exception as e:  # unreadable workbook should not block the check
            warnings.append("Could not read %s: %s" % (XLSX_NAME, e))
    return errors, warnings


def differs(header, rows, x_header, x_rows):
    cols = [h for h in header if h]
    if [h for h in x_header if h] != cols or len(rows) != len(x_rows):
        return True
    for a, b in zip(rows, x_rows):
        for c in cols:
            if norm(a.get(c)) != norm(b.get(c)):
                return True
    return False


def fingerprint(header, rows):
    cols = [h for h in header if h]
    data = [cols] + [[norm(r.get(c)) for c in cols] for r in rows]
    return hashlib.sha256(json.dumps(data, ensure_ascii=False).encode("utf-8")).hexdigest()


def xlsx_has_own_edits(xlsx_path, header, rows):
    """True when the workbook was changed after `build` wrote it and those changes are not in the CSV.

    `build` stores a fingerprint of what it wrote in a hidden sheet. If the workbook still
    matches it, nobody edited the workbook, so editing the CSV and rebuilding is safe.
    Workbooks without the fingerprint (older ones, or an app that dropped the hidden sheet)
    fall back to comparing the workbook with the CSV.
    """
    x_header, x_rows = read_xlsx(xlsx_path)
    if not differs(header, rows, x_header, x_rows):
        return False
    stored = read_mark(xlsx_path)
    if stored and stored == fingerprint(x_header, x_rows):
        return False
    return True


def both_changed(xlsx_path, header, rows):
    """True when the CSV and the workbook were both edited since the last build."""
    stored = read_mark(xlsx_path)
    if not stored:
        return False
    x_header, x_rows = read_xlsx(xlsx_path)
    return stored != fingerprint(header, rows) and stored != fingerprint(x_header, x_rows)


BOTH_MSG = ("Both %s and %s were edited since the last build.\n"
            "  `import` would overwrite your CSV edits; `build --force` would overwrite your Excel edits.\n"
            "  Copy one side's changes into the other, then run `build --force` (CSV wins) or `import --force` (Excel wins).")


# ----------------------------------------------------------------- Markdown ---


def md_cell(v):
    return norm(v).replace("|", "\\|").replace("\n", "<br>")


def counts(rows, key=None, value=None):
    sel = [r for r in rows if key is None or r.get(key) == value]
    c = OrderedDict([("Total", len(sel))])
    for s in CHOICES["Status"]:
        c[s] = sum(1 for r in sel if r.get("Status") == s)
    return c


def build_md(folder, header, rows):
    title, reqs = read_anti_prd(folder)
    md_path = os.path.join(folder, MD_NAME)
    keep = {"Environment": "<local / staging / production>", "Build or commit": "<sha or version>"}
    if os.path.exists(md_path):
        with open(md_path, encoding="utf-8") as f:
            for line in f:
                m = re.match(r"^\*\*(Environment|Build or commit):\*\*\s*(.*)$", line.strip())
                if m and m.group(2):
                    keep[m.group(1)] = m.group(2)

    pos = sum(1 for r in rows if r.get("Type") == "Positive")
    neg = sum(1 for r in rows if r.get("Type") == "Negative")
    prio = ", ".join("%s: %d" % (p, sum(1 for r in rows if r.get("Priority") == p))
                     for p in CHOICES["Priority"])
    out = [
        "# Test cases: %s" % title,
        "",
        "**Anti-PRD:** `%s`  " % ANTI_NAME,
        "**Edit in:** `%s` or `%s`, then run `qa_docs.py build` (this file is regenerated)  " % (CSV_NAME, XLSX_NAME),
        "**Environment:** %s  " % keep["Environment"],
        "**Build or commit:** %s" % keep["Build or commit"],
        "",
        "%d test cases: %d positive and %d negative (%s). P1 blocks release, P2 must be fixed "
        "before the next release, P3 can wait." % (len(rows), pos, neg, prio),
        "",
        "## Summary",
        "",
        "| Group | " + " | ".join(counts([]).keys()) + " |",
        "| --- " * (len(counts([])) + 1) + "|",
    ]
    groups = [("All", None, None)] + [(p, "Priority", p) for p in CHOICES["Priority"]] + \
             [(t, "Type", t) for t in CHOICES["Type"]]
    for label, key, value in groups:
        out.append("| %s | %s |" % (label, " | ".join(str(v) for v in counts(rows, key, value).values())))

    cols = ["ID", "Title", "Type", "Level", "Covers", "Preconditions", "Test Data", "Steps",
            "Expected Result", "Priority", "Tags", "Status", "Actual Result", "Tester",
            "Date Tested", "Bug"]
    out += ["", "## Test cases", "",
            "| " + " | ".join(cols) + " |",
            "| " + " | ".join("---" for _ in cols) + " |"]
    for r in rows:
        out.append("| " + " | ".join(md_cell(r.get(c)) for c in cols) + " |")

    if reqs:
        by_req = OrderedDict((k, []) for k in reqs)
        for r in rows:
            for rid in REQ_RE.findall(r.get("Covers", "")):
                by_req.setdefault(rid, []).append(r.get("ID", ""))
        out += ["", "## Traceability", "", "| Requirement | Text | Test cases |", "| --- | --- | --- |"]
        for rid, tcs in by_req.items():
            out.append("| %s | %s | %s |" % (rid, md_cell(reqs.get(rid, "(not in anti-prd.md)")),
                                             ", ".join(tcs) if tcs else "**Not covered**"))
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


# --------------------------------------------------------------- XLSX write ---

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
_BAD_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def esc(s):
    s = _BAD_XML.sub("", str(s))
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def col_letter(i):  # 0 -> A
    s = ""
    i += 1
    while i:
        i, rem = divmod(i - 1, 26)
        s = chr(65 + rem) + s
    return s


def col_index(letters):
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n - 1


def text_cell(ref, value, style):
    return ('<c r="%s" t="inlineStr" s="%d"><is><t xml:space="preserve">%s</t></is></c>'
            % (ref, style, esc(value)))


def sheet_cases(header, rows):
    last = col_letter(len(header) - 1)
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
           '<worksheet xmlns="%s" xmlns:r="%s">' % (NS, NS_R),
           '<sheetViews><sheetView workbookViewId="0" zoomScale="110">'
           '<pane xSplit="2" ySplit="1" topLeftCell="C2" activePane="bottomRight" state="frozen"/>'
           '</sheetView></sheetViews>',
           '<sheetFormatPr defaultRowHeight="15"/>', '<cols>']
    for i, h in enumerate(header):
        out.append('<col min="%d" max="%d" width="%d" style="2" customWidth="1"/>'
                   % (i + 1, i + 1, WIDTHS.get(h, 18)))
    out.append('</cols><sheetData>')
    out.append('<row r="1">' + "".join(text_cell("%s1" % col_letter(i), h, 1)
                                       for i, h in enumerate(header)) + '</row>')
    for n, r in enumerate(rows, start=2):
        cells = "".join(text_cell("%s%d" % (col_letter(i), n), r.get(h, ""), 2)
                        for i, h in enumerate(header) if r.get(h, ""))
        out.append('<row r="%d">%s</row>' % (n, cells))
    out.append('</sheetData>')
    out.append('<autoFilter ref="A1:%s%d"/>' % (last, max(len(rows) + 1, 2)))
    if "Status" in header:
        sc = col_letter(header.index("Status"))
        rng = "%s2:%s%d" % (sc, sc, DROPDOWN_ROWS)
        out.append('<conditionalFormatting sqref="%s">' % rng)
        for prio, (value, dxf) in enumerate([("Pass", 0), ("Fail", 1), ("Blocked", 2)], start=1):
            out.append('<cfRule type="cellIs" dxfId="%d" priority="%d" operator="equal">'
                       '<formula>"%s"</formula></cfRule>' % (dxf, prio, value))
        out.append('</conditionalFormatting>')
    dvs = []
    for col, allowed in CHOICES.items():
        if col not in header:
            continue
        c = col_letter(header.index(col))
        style = ' errorStyle="warning"' if col in SOFT_CHOICES else ""
        dvs.append('<dataValidation type="list" allowBlank="1" showErrorMessage="1"%s '
                   'errorTitle="%s" error="Pick a value from the list." sqref="%s2:%s%d">'
                   '<formula1>"%s"</formula1></dataValidation>'
                   % (style, esc(col), c, c, DROPDOWN_ROWS, esc(",".join(allowed))))
    if dvs:
        out.append('<dataValidations count="%d">%s</dataValidations>' % (len(dvs), "".join(dvs)))
    out.append('<pageMargins left="0.5" right="0.5" top="0.75" bottom="0.75" header="0.3" footer="0.3"/>')
    out.append('</worksheet>')
    return "".join(out)


def sheet_summary(header):
    def rng(col):
        c = col_letter(header.index(col))
        return "'%s'!$%s$2:$%s$%d" % (SHEET, c, c, DROPDOWN_ROWS)

    statuses = CHOICES["Status"]
    head = ["Group", "Total"] + statuses
    rows_xml = ['<row r="1">' + "".join(text_cell("%s1" % col_letter(i), h, 1)
                                        for i, h in enumerate(head)) + '</row>']
    groups = [("All", None, None)] + [(p, "Priority", p) for p in CHOICES["Priority"]] + \
             [(t, "Type", t) for t in CHOICES["Type"]]
    for n, (label, key, value) in enumerate(groups, start=2):
        base = '%s,"<>"' % rng("ID")
        if key:
            base += ',%s,"%s"' % (rng(key), value)
        cells = [text_cell("A%d" % n, label, 0),
                 '<c r="B%d"><f>%s</f></c>' % (n, esc("COUNTIFS(%s)" % base))]
        for i, s in enumerate(statuses):
            f = "COUNTIFS(%s,%s,\"%s\")" % (base, rng("Status"), s)
            cells.append('<c r="%s%d"><f>%s</f></c>' % (col_letter(i + 2), n, esc(f)))
        rows_xml.append('<row r="%d">%s</row>' % (n, "".join(cells)))
    note_row = len(groups) + 3
    rows_xml.append('<row r="%d">%s</row>' % (note_row, text_cell(
        "A%d" % note_row, "Counts update as you edit the Test cases sheet. "
        "Run `qa_docs.py import` to copy your edits back into test-cases.csv.", 0)))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="%s" xmlns:r="%s"><cols><col min="1" max="1" width="14" customWidth="1"/>'
            '<col min="2" max="%d" width="11" customWidth="1"/></cols><sheetData>%s</sheetData>'
            '</worksheet>' % (NS, NS_R, len(head), "".join(rows_xml)))


STYLES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<styleSheet xmlns="%s">'
    '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
    '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts>'
    '<fills count="3"><fill><patternFill patternType="none"/></fill>'
    '<fill><patternFill patternType="gray125"/></fill>'
    '<fill><patternFill patternType="solid"><fgColor rgb="FF1F4E79"/><bgColor indexed="64"/></patternFill></fill></fills>'
    '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
    '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
    '<cellXfs count="3">'
    '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
    '<xf numFmtId="49" fontId="1" fillId="2" borderId="0" xfId="0" applyNumberFormat="1" applyFont="1" '
    'applyFill="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>'
    '<xf numFmtId="49" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1" '
    'applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>'
    '</cellXfs>'
    '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
    '<dxfs count="3">'
    '<dxf><font><color rgb="FF006100"/></font><fill><patternFill><bgColor rgb="FFC6EFCE"/></patternFill></fill></dxf>'
    '<dxf><font><color rgb="FF9C0006"/></font><fill><patternFill><bgColor rgb="FFFFC7CE"/></patternFill></fill></dxf>'
    '<dxf><font><color rgb="FF9C5700"/></font><fill><patternFill><bgColor rgb="FFFFEB9C"/></patternFill></fill></dxf>'
    '</dxfs></styleSheet>' % NS)


def write_xlsx(path, header, rows):
    files = OrderedDict()
    files["[Content_Types].xml"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/worksheets/sheet3.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        '</Types>')
    files["_rels/.rels"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="%s"><Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/></Relationships>' % NS_PKG)
    files["xl/workbook.xml"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="%s" xmlns:r="%s"><bookViews><workbookView activeTab="0"/></bookViews><sheets>'
        '<sheet name="%s" sheetId="1" r:id="rId1"/><sheet name="Summary" sheetId="2" r:id="rId2"/>'
        '<sheet name="%s" sheetId="3" state="hidden" r:id="rId4"/></sheets><definedNames><definedName name="_xlnm._FilterDatabase" localSheetId="0" hidden="1">'
        "'%s'!$A$1:$%s$%d</definedName></definedNames>"
        '<calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>'
        % (NS, NS_R, SHEET, MARK_SHEET, SHEET, col_letter(len(header) - 1), max(len(rows) + 1, 2)))
    files["xl/_rels/workbook.xml.rels"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="%s">'
        '<Relationship Id="rId1" Type="%s/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="%s/worksheet" Target="worksheets/sheet2.xml"/>'
        '<Relationship Id="rId3" Type="%s/styles" Target="styles.xml"/>'
        '<Relationship Id="rId4" Type="%s/worksheet" Target="worksheets/sheet3.xml"/>'
        '</Relationships>' % (NS_PKG, NS_R, NS_R, NS_R, NS_R))
    files["xl/styles.xml"] = STYLES
    files["xl/worksheets/sheet1.xml"] = sheet_cases(header, rows)
    files["xl/worksheets/sheet2.xml"] = sheet_summary(header)
    files["xl/worksheets/sheet3.xml"] = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="%s"><sheetData><row r="1">%s</row></sheetData></worksheet>'
        % (NS, text_cell("A1", fingerprint(header, rows), 0)))

    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            info = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))  # stable bytes for git
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data.encode("utf-8"))
    os.replace(tmp, path)


# ---------------------------------------------------------------- XLSX read ---

_X_ESC = re.compile(r"_x([0-9A-Fa-f]{4})_")


def _text(el):
    if el is None:
        return ""
    parts = []
    for child in el:
        tag = child.tag.split("}")[-1]
        if tag == "t":
            parts.append(child.text or "")
        elif tag == "r":
            t = child.find("{%s}t" % NS)
            parts.append(t.text or "" if t is not None else "")
    return _X_ESC.sub(lambda m: chr(int(m.group(1), 16)), "".join(parts))


def read_mark(path):
    try:
        header, _ = read_xlsx(path, MARK_SHEET, fallback_first=False)
    except Exception:
        return ""
    return header[0] if header else ""


def read_xlsx(path, sheet_name=SHEET, fallback_first=True):
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        targets = {r.get("Id"): r.get("Target") for r in rels}
        sheets = wb.find("{%s}sheets" % NS)
        chosen = None
        for s in sheets:
            if s.get("name") == sheet_name:
                chosen = s
        if chosen is None:
            if not fallback_first:
                return [], []
            chosen = sheets[0]
        target = targets[chosen.get("{%s}id" % NS_R)]
        target = target.lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target
        shared = []
        if "xl/sharedStrings.xml" in names:
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")):
                shared.append(_text(si))
        sheet = ET.fromstring(z.read(target))

    grid = []
    for row in sheet.iter("{%s}row" % NS):
        vals, next_col = {}, 0
        for c in row.findall("{%s}c" % NS):
            ref = c.get("r")
            idx = col_index(re.match(r"[A-Z]+", ref).group(0)) if ref else next_col
            next_col = idx + 1
            t = c.get("t")
            v = c.find("{%s}v" % NS)
            v = v.text if v is not None and v.text is not None else ""
            if t == "s":
                val = shared[int(v)] if v else ""
            elif t == "inlineStr":
                val = _text(c.find("{%s}is" % NS))
            elif t == "b":
                val = "TRUE" if v == "1" else "FALSE"
            elif t in ("str", "e"):
                val = v
            else:
                val = ("num", v) if v else ""
            vals[idx] = val
        grid.append(vals)
    if not grid:
        return [], []
    width = max(grid[0].keys()) + 1 if grid[0] else 0
    header = [str(grid[0].get(i, "")).strip() for i in range(width)]
    rows = []
    for vals in grid[1:]:
        r = {}
        for i, h in enumerate(header):
            val = vals.get(i, "")
            if isinstance(val, tuple):
                val = _number(val[1], is_date=(h == "Date Tested"))
            r[h] = norm(val)
        if any(r.values()):
            rows.append(r)
    return header, rows


def _number(raw, is_date):
    try:
        f = float(raw)
    except ValueError:
        return raw
    if is_date and 20000 < f < 80000:  # Excel serial date
        return (date(1899, 12, 30) + timedelta(days=int(f))).isoformat()
    return str(int(f)) if f.is_integer() else raw


# --------------------------------------------------------------------- main ---


def report(errors, warnings):
    for w in warnings:
        print("  warning: " + w)
    for e in errors:
        print("  ERROR:   " + e)
    print("  %d error(s), %d warning(s)" % (len(errors), len(warnings)))
    return 1 if errors else 0


def cmd_build(folder, force=False):
    csv_path, xlsx_path = os.path.join(folder, CSV_NAME), os.path.join(folder, XLSX_NAME)
    if not os.path.exists(csv_path):
        print("%s not found" % csv_path)
        return 1
    header, rows = read_csv(csv_path)
    if os.path.exists(xlsx_path) and not force:
        try:
            changed = xlsx_has_own_edits(xlsx_path, header, rows)
        except Exception:
            changed = False
        if changed and both_changed(xlsx_path, header, rows):
            print(BOTH_MSG % (CSV_NAME, XLSX_NAME))
            return 2
        if changed:
            print("%s has edits that are not in %s.\n"
                  "  Run `import` to keep the Excel edits, or `build --force` to overwrite them."
                  % (xlsx_path, CSV_NAME))
            return 2
    header = full_header(header)
    write_csv(csv_path, header, rows)  # adds any missing standard columns
    build_md(folder, header, rows)
    write_xlsx(xlsx_path, header, rows)
    print("Built %s and %s from %s (%d test cases)" % (MD_NAME, XLSX_NAME, CSV_NAME, len(rows)))
    return report(*check(folder))


def cmd_import(folder, force=False):
    xlsx_path = os.path.join(folder, XLSX_NAME)
    csv_path = os.path.join(folder, CSV_NAME)
    if not os.path.exists(xlsx_path):
        print("%s not found" % xlsx_path)
        return 1
    if os.path.exists(csv_path) and not force and both_changed(xlsx_path, *read_csv(csv_path)):
        print(BOTH_MSG % (CSV_NAME, XLSX_NAME))
        return 2
    header, rows = read_xlsx(xlsx_path)
    if "ID" not in header:
        print("First row of the '%s' sheet must be the column headers (ID, Title, ...)" % SHEET)
        return 1
    header = full_header(header)
    write_csv(os.path.join(folder, CSV_NAME), header, rows)
    print("Imported %d test cases from %s into %s" % (len(rows), XLSX_NAME, CSV_NAME))
    return cmd_build(folder, force=True)


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 2 or args[0] not in ("build", "import", "check"):
        print(__doc__)
        return 1
    cmd, folder = args
    if cmd == "build":
        return cmd_build(folder, force="--force" in argv)
    if cmd == "import":
        return cmd_import(folder, force="--force" in argv)
    return report(*check(folder))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
