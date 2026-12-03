"""Adds (or replaces) one day's DSR in a single running Word document.

Usage:
    python update_dsr_doc.py --date 2026-10-05 --bullets-file bullets.txt
    python update_dsr_doc.py --date 2026-10-05 --bullet "Did X." --bullet "Did Y."
    (optional) --doc "C:\\path\\to\\Daily_Status_Report.docx"

Each date gets a bold heading "DSR – 05 Oct 2026" followed by one "• sentence" paragraph per
bullet. A line starting with "### " inside a project block is a bold question line (used for Stessa's
three-question format). A line that starts with "## " in the bullets file (or a --bullet that does) starts a new
project block, e.g. "## Stessa": that project gets its OWN block, i.e. the date heading is
repeated, then the project name in bold, then its bullets ("DSR – 21 Oct 2026 / Stessa / • ...",
then "DSR – 21 Oct 2026 / OneView / • ..."). Lines without any "## " give one plain block, exactly
as before. Re-running a date replaces all of that date's blocks. Entries are kept in date order (oldest first). Re-running a date replaces that date's
entry instead of adding a duplicate. Everything else in the document is left untouched, so
manual edits elsewhere survive. Standard library only — no python-docx needed.
"""
import argparse
import datetime as dt
import os
import re
import sys
import tempfile
import zipfile
from xml.sax.saxutils import escape

DEFAULT_DOC = os.path.join(os.path.expanduser("~"), "Desktop", "DSR", "Daily_Status_Report.docx")
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
HEADING_RE = re.compile(r"DSR – (\d{2} [A-Z][a-z]{2} \d{4})")
FONT = '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/>'


def heading_xml(label):
    return ('<w:p><w:pPr><w:spacing w:before="280" w:after="100"/></w:pPr>'
            f'<w:r><w:rPr>{FONT}<w:b/><w:sz w:val="24"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(label)}</w:t></w:r></w:p>')


def bullet_xml(text):
    return ('<w:p><w:pPr><w:spacing w:after="60"/><w:ind w:left="284" w:hanging="284"/></w:pPr>'
            f'<w:r><w:rPr>{FONT}<w:sz w:val="22"/></w:rPr>'
            f'<w:t xml:space="preserve">• {escape(text)}</w:t></w:r></w:p>')


def project_xml(name):
    return ('<w:p><w:pPr><w:keepNext/><w:spacing w:before="160" w:after="60"/></w:pPr>'
            f'<w:r><w:rPr>{FONT}<w:b/><w:sz w:val="22"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(name)}</w:t></w:r></w:p>')


def question_xml(text):
    return ('<w:p><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="40"/></w:pPr>'
            f'<w:r><w:rPr>{FONT}<w:b/><w:sz w:val="22"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>')


def item_xml(item):
    kind, text = item
    return project_xml(text) if kind == "project" else bullet_xml(text)


def new_document():
    title = ('<w:p><w:pPr><w:spacing w:after="200"/></w:pPr>'
             f'<w:r><w:rPr>{FONT}<w:b/><w:sz w:val="32"/></w:rPr>'
             '<w:t>Daily Status Reports</w:t></w:r></w:p>')
    document = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                f'<w:document xmlns:w="{W_NS}"><w:body>{title}'
                '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
                '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/>'
                '</w:sectPr></w:body></w:document>')
    return {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '</Types>'),
        "_rels/.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="word/document.xml"/></Relationships>'),
        "word/document.xml": document,
    }


def paragraph_spans(xml):
    """(start, end, plain text) for every top-level <w:p> in the body."""
    spans = []
    for m in re.finditer(r"<w:p[ >].*?</w:p>|<w:p/>", xml, re.S):
        text = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", m.group(0)))
        spans.append((m.start(), m.end(), text))
    return spans


def build_entry(day, items):
    """One full block (date heading, optional project line, bullets) per project."""
    label = "DSR – " + day.strftime("%d %b %Y")
    blocks, current = [], None
    for kind, text in items:
        if kind == "project":
            current = heading_xml(label) + project_xml(text)
            blocks.append(current)
        else:
            if current is None:
                current = heading_xml(label)
                blocks.append(current)
            blocks[-1] += question_xml(text) if kind == "question" else bullet_xml(text)
    return "".join(blocks)


def upsert(xml, day, items):
    entry = build_entry(day, items)
    body_end = xml.rindex("<w:sectPr") if "<w:sectPr" in xml else xml.rindex("</w:body>")
    headings = []
    for start, _end, text in paragraph_spans(xml):
        m = HEADING_RE.fullmatch(text.strip())
        if m and start < body_end:
            headings.append((start, dt.datetime.strptime(m.group(1), "%d %b %Y").date()))
    # Remove this date's existing entry (heading up to the next heading, or the end of the body).
    for i, (start, d) in enumerate(headings):
        if d == day:
            end = headings[i + 1][0] if i + 1 < len(headings) else body_end
            xml = xml[:start] + xml[end:]
            return upsert(xml, day, items)
    # Insert before the first later date, else at the end of the body.
    insert_at = next((start for start, d in headings if d > day), body_end)
    return xml[:insert_at] + entry + xml[insert_at:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True, help="YYYY-MM-DD")
    ap.add_argument("--bullets-file", help="UTF-8 text file, one bullet per line")
    ap.add_argument("--bullet", action="append", default=[], help="a bullet (repeatable)")
    ap.add_argument("--doc", default=DEFAULT_DOC)
    args = ap.parse_args()

    day = dt.date.fromisoformat(args.date)
    bullets = list(args.bullet)
    if args.bullets_file:
        with open(args.bullets_file, encoding="utf-8") as fh:
            bullets += [line for line in fh.read().splitlines()]
    items = []
    for b in bullets:
        b = b.strip()
        if b.startswith("###"):
            q = b.lstrip("#").strip()
            if q:
                items.append(("question", q))
            continue
        if b.startswith("##"):
            name = b.lstrip("#").strip()
            if name:
                items.append(("project", name))
            continue
        b = re.sub(r"^\s*[•\-\*]\s*", "", b).strip()
        if b:
            items.append(("bullet", b))
    n_bullets = sum(1 for k, _ in items if k == "bullet")
    if not n_bullets:
        print("No bullets given — nothing written.")
        return 1

    parts = {}
    if os.path.exists(args.doc):
        with zipfile.ZipFile(args.doc) as z:
            parts = {n: z.read(n) for n in z.namelist()}
        xml = parts["word/document.xml"].decode("utf-8")
    else:
        os.makedirs(os.path.dirname(args.doc), exist_ok=True)
        parts = {k: v.encode("utf-8") for k, v in new_document().items()}
        xml = parts["word/document.xml"].decode("utf-8")

    parts["word/document.xml"] = upsert(xml, day, items).encode("utf-8")

    fd, tmp = tempfile.mkstemp(suffix=".docx", dir=os.path.dirname(args.doc))
    os.close(fd)
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for name in (["[Content_Types].xml"] + [n for n in parts if n != "[Content_Types].xml"]):
            z.writestr(name, parts[name])
    try:
        os.replace(tmp, args.doc)
    except PermissionError:
        os.remove(tmp)
        print(f"Couldn't save — close {args.doc} in Word and run again.")
        return 2
    n_projects = sum(1 for k, _ in items if k == "project")
    print(f"Saved {n_bullets} bullet(s)" + (f" in {n_projects} project section(s)" if n_projects else "") + f" for {day.strftime('%d %b %Y')} → {args.doc}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
