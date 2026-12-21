"""Render the one-page CFO brief from the pilot aggregates with ReportLab."""

from pathlib import Path
import pandas as pd
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from explore import select

FONTS = Path("C:/Windows/Fonts")
for face, windows, linux in [("Regular", "segoeui", "DejaVuSans"),
                             ("Bold", "segoeuib", "DejaVuSans-Bold")]:
    path = FONTS / (windows + ".ttf")
    if not path.exists():
        path = Path("/usr/share/fonts/truetype/dejavu") / (linux + ".ttf")
    pdfmetrics.registerFont(TTFont(face, str(path)))

data = pd.read_csv("summary.csv", dtype={"hour": str, "week": str})
night = select(data, {"band": "Night"}).iloc[0]
cities = select(data, {"band": "Night"}, "city").sort_values("CM", ascending=False)
effects = pd.read_csv("experiment.csv").set_index("Measure")
out = Path("output/pdf/CFO-memo.pdf")
out.parent.mkdir(exist_ok=True, parents=True)
width, height = A4
c = Canvas(str(out), pagesize=A4, invariant=True)
c.setTitle("Zippto Night Owl | CFO decision memo")
c.setAuthor("venkatesh-talada")
ink, teal, red, muted = "#112D40", "#007369", "#B83C2B", "#476273"
white = "#FFFFFF"


def rect(x, y, w, h, color):
    c.setFillColor(HexColor(color))
    c.rect(x, height-y-h, w, h, stroke=0, fill=1)


def text(x, y, msg, size=10, face="Regular", color=ink, right=False):
    c.setFont(face, size)
    c.setFillColor(HexColor(color))
    draw = c.drawRightString if right else c.drawString
    draw(x, height-y, msg)


def paragraph(x, y, msg, w=510, size=11, limit=3, color=ink):
    lines = simpleSplit(msg, "Regular", size, w)
    assert len(lines) <= limit, msg
    for line in lines:
        text(x, y, line, size, color=color)
        y += size * 1.40


rect(0, 0, width, 177, ink)
text(40, 35, "ZIPPTO    /    NIGHT OWL      +      CFO MEMO", 9, "Bold", "#86DBCC")
text(555, 35, "28 SEP - 22 NOV 2026     /     IST", 9, "Bold", white, True)
text(40, 82, "End the blanket fee waiver", 30, "Bold", white)
paragraph(41, 114, "Pause expansion. Test paid nights in Bengaluru and Mumbai for four weeks. "
          "Consolidate coverage in Hyderabad and Gurugram only where doing so saves cash.",
          size=12.2, color=white)
items = [("NIGHT DELIVERIES", f"{int(night.Orders):,}"),
         ("CM PER ORDER", f"-₹{abs(night.CM):.2f}"),
         ("NIGHT CONTRIBUTION", f"-₹{abs(night.Contribution):,.0f}")]
for x, (title, number) in zip([40, 207, 369], items):
    text(x, 210, title, 9, "Bold", muted)
    text(x, 240, number, 23, "Bold", ink if x == 40 else red)
rect(40, 259, 514, 1, "#DBE5E7")
text(40, 289, "01    Overnight coverage consumed the margin", 14, "Bold", teal)
paragraph(40, 311, f"Each night order earned ₹{night.CM + night.Store:.2f} after rider and packaging "
          f"costs. The store charge was ₹{night.Store:.2f}. To cover ₹2,300 per store-night at this "
          "mix, volume must rise from 32.7 to 47.2 orders on average. Day orders earned ₹97.17 each.")
text(40, 385, "02    Two cities accounted for 84% of the loss", 14, "Bold", teal)
text(40, 406, "Night contribution per order, ₹", 10, color=muted)
text(550, 406, "Orders", 10, color=muted, right=True)
for idx, (city, row) in enumerate(cities.iterrows()):
    y = 431 + 22 * idx
    text(40, y, city, 10.5, "Bold")
    length = -row.CM * 4.25
    rect(413-length, y-9, length, 9, "#D2644D")
    text(405-length, y, f"{row.CM:.2f}", 10, "Bold", red, True)
    text(550, y, f"{int(row.Orders):,}", 10.5, right=True)
rect(413, 416, 1, 86, "#A8BCC6")
text(40, 539, "03    The extra orders faded by week eight", 14, "Bold", teal)
paragraph(40, 562, "Free delivery lifted orders per assigned user by 14.855% over eight weeks "
          "(95% CI 10.09% to 19.83%). The weekly gap fell from 2.90 orders per 100 users to "
          "roughly zero. Forgoing fees reduced night contribution before store costs by "
          f"₹{abs(effects.loc['Night variable CM', 'Difference']):.2f} per assigned user "
          "(95% CI ₹10.80 to ₹14.16).", limit=5)
rect(40, 648, 514, 102, "#EAF4F1")
text(55, 670, "DECISION RULE FOR THE NEXT FOUR WEEKS", 9.5, "Bold", teal)
paragraph(55, 692, "Require positive contribution after store costs. Randomize coverage by area "
          "and monitor all-day contribution, refunds and on-time delivery. A smaller network "
          "could lengthen routes. The fee trial cannot identify the effect of closing stores.",
          w=478, size=10.6, limit=4)
text(40, 780, "Zippto v1.1   /   42,000 assigned users   /   896 store-nights   /   Cost sheet definition of revenue", 9, color=muted)
text(40, 808, "Explore dashboard", 10, "Bold", teal)
text(164, 808, "View SQL and evidence", 10, "Bold", teal)
text(555, 808, "FINANCE    /    01", 9, "Bold", muted, True)
c.linkURL("https://venkatesh-talada.github.io/zippto-night-owl/", (40, 28, 148, 49))
c.linkURL("https://github.com/venkatesh-talada/zippto-night-owl/blob/main/Tables.md", (164, 28, 302, 49))
c.save()
