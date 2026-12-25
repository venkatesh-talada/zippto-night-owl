"""Check the v1.1 PDF, one-page memo, answer table and SQL without network access."""

import re
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPORT = Path("output/pdf/Zippto-Night-Owl-report.pdf")
MEMO = Path("output/pdf/CFO-memo.pdf")
QUESTIONS = list(range(1, 13))


def check_equal(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label} mismatch: expected {expected!r}, got {actual!r}")


def compact(text):
    return " ".join(text.split())


def table_rows(markdown):
    """Read only the question table, not the economic and experiment tables."""
    rows = re.findall(r"(?m)^\| (\d+)\. [^|]+\| ([^|]+) \| `([^`]+)` \|$", markdown)
    check_equal([int(q) for q, _, _ in rows], QUESTIONS, "Tables.md question numbers")
    for q, result, query in rows:
        values = [dict(part.split("=", 1) for part in row.split(", "))
                  for row in result.split("<br>")]
        yield int(q), values, compact(query)


def pdf_answers(text):
    # Each question number is on its own line, then a one-line label and the result.
    body = text.split("\nGMV measures", 1)[0]
    parts = re.split(r"(?m)^Q(\d+)\s*\n[^\n]+\n", body)
    check_equal(list(map(int, parts[1::2])), QUESTIONS, "PDF answer numbers")
    return [compact(part).replace("−", "-") for part in parts[2::2]]


def compare_answer(q, rows, answer):
    """Compare full result cells, including rank, city, sign and group labels."""
    label = f"Q{q} answer"

    def match(pattern):
        found = re.fullmatch(pattern, answer)
        if not found:
            raise ValueError(f"{label} has unexpected format: {answer!r}")
        return found.groups()

    def number(value):
        return Decimal(value.replace(",", "").replace("₹", "").replace("%", ""))

    if q == 2:
        check_equal(len(rows), 4, label)
        fields = match(" ".join([r"(\d+)\. (\S+) ₹([\d,]+\.\d{2})"] * 4))
        actual = [(rank, city, number(amount)) for rank, city, amount in
                  zip(fields[::3], fields[1::3], fields[2::3], strict=True)]
        expected = [(r["position"], r["city"], Decimal(r["net_gmv"])) for r in rows]
        check_equal(actual, expected, label)
        return

    if q in (4, 5, 6, 9):
        field = {4: "aov", 5: "on_time_pct", 6: "cm_per_order", 9: "refund_pct"}[q]
        check_equal(sorted(r["band"] for r in rows), ["Day", "Night"], label)
        value = r"([+-]?₹\d+\.\d+)" if q in (4, 6) else r"(\d+\.\d+%)"
        night, day = match(rf"Night {value} / Day {value}")
        check_equal({"Night": number(night), "Day": number(day)},
                    {r["band"]: Decimal(r[field]) for r in rows}, label)
        return

    check_equal(len(rows), 1, label)
    row = rows[0]
    if q in (1, 10, 11):
        field = {1: "delivered", 10: "duplicates", 11: "utc_rows"}[q]
        check_equal(answer, f"{int(row[field]):,}", label)
    elif q in (3, 8):
        pct, top, bottom = match(r"(\d+\.\d+)% \(([\d,]+) of ([\d,]+)\)")
        field = "night_pct" if q == 3 else "repeat_pct"
        check_equal(number(pct), Decimal(row[field]), label)
        check_equal(round(100 * number(top) / number(bottom), 4), number(pct),
                    f"Q{q} printed numerator and denominator")
    elif q == 7:
        city, amount = match(r"(\S+) ([+-]?₹\d+\.\d+)")
        check_equal((city, number(amount)), (row["city"], Decimal(row["cm_per_order"])), label)
    elif q == 12:
        values = match(r"Free (\d+\.\d+) / Control (\d+\.\d+) Relative lift ([+-]?\d+\.\d+)%")
        keys = ("free_delivery", "control", "lift_pct")
        check_equal(list(map(number, values)), [Decimal(row[k]) for k in keys], label)
    else:
        raise ValueError(f"Unhandled question Q{q}")


def verify(root=ROOT):
    from pypdf import PdfReader

    report = PdfReader(root / REPORT)
    memo = PdfReader(root / MEMO)
    check_equal(len(report.pages), 8, "Report page count")
    check_equal(len(memo.pages), 1, "Memo page count")
    first = compact(report.pages[0].extract_text())
    if not first:
        raise ValueError("Missing CFO memo text")
    if first != compact(memo.pages[0].extract_text()):
        raise ValueError("CFO memo text differs from report page 1")

    page = report.pages[1]
    answers = pdf_answers(page.extract_text())
    links = [entry.get_object()["/Dest"][0].idnum for entry in page["/Annots"]
             if "/Dest" in entry.get_object()]
    check_equal(links, [report.pages[6].indirect_reference.idnum] * 7
                + [report.pages[7].indirect_reference.idnum] * 5, "PDF SQL link destinations")

    appendix = "\n".join(report.pages[i].extract_text() for i in (6, 7))
    blocks = re.findall(r"(?m)^Q(\d+)[ \t]+[^\n]+\n\s*((?:SELECT|WITH)\b[^;]+;)", appendix)
    check_equal([int(q) for q, _ in blocks], QUESTIONS, "PDF SQL question numbers")
    statements = (root / "answers.sql").read_text(encoding="utf-8").strip().split(";")
    check_equal(statements.pop(), "", "SQL terminator")
    check_equal(len(statements), 12, "SQL query count")

    markdown = (root / "Tables.md").read_text(encoding="utf-8")
    for q, rows, table_sql in table_rows(markdown):
        source = compact(statements[q - 1] + ";")
        check_equal(table_sql, source, f"Q{q} Tables.md SQL")
        check_equal(compact(blocks[q - 1][1]), source, f"Q{q} PDF SQL")
        compare_answer(q, rows, answers[q - 1])


if __name__ == "__main__":
    try:
        verify()
    except ModuleNotFoundError as exc:
        sys.exit(f"{exc}. Install the PDF reader with python -m pip install pypdf")
    except (ValueError, KeyError, ArithmeticError, OSError) as exc:
        sys.exit(f"FAIL: {exc}")
    print("PASS: CFO memo matches report page 1. All 12 answers, SQL queries and links agree.")
