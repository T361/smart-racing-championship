"""Tiny report DSL: every call adds to a reportlab story AND to a Markdown copy."""
import os
import re
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, PageBreak, PageTemplate, Paragraph,
                                Preformatted, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["BodyText"], fontName="Helvetica", fontSize=9.6, leading=13.2, alignment=TA_JUSTIFY, spaceAfter=5)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=17, leading=21, spaceBefore=4, spaceAfter=9, textColor=colors.HexColor("#14325c"))
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, leading=16, spaceBefore=9, spaceAfter=5, textColor=colors.HexColor("#1d4d8f"))
H3 = ParagraphStyle("h3", parent=ss["Heading3"], fontName="Helvetica-Bold", fontSize=10.5, leading=13, spaceBefore=6, spaceAfter=3, textColor=colors.HexColor("#333333"))
CAP = ParagraphStyle("cap", parent=BODY, fontName="Helvetica-Oblique", fontSize=8.6, leading=11, alignment=TA_CENTER, textColor=colors.HexColor("#333333"), spaceAfter=8)
CODE = ParagraphStyle("code", parent=ss["Code"], fontName="Courier", fontSize=7.9, leading=9.7, backColor=colors.HexColor("#f3f5f8"), borderPadding=4, spaceAfter=7)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=7.8, leading=9.6, alignment=0, spaceAfter=0)
CELLB = ParagraphStyle("cellb", parent=CELL, fontName="Helvetica-Bold")


def _wrap_code(t, width=98):
    """Hard-wraps pseudocode lines that would run past the right margin (Courier 7.9 pt on A4 fits ~100 chars)."""
    import textwrap
    out = []
    for ln in t.split("\n"):
        if len(ln) <= width:
            out.append(ln); continue
        ind = len(ln) - len(ln.lstrip())
        out.extend(textwrap.wrap(ln, width, subsequent_indent=" " * (ind + 6), break_long_words=False, break_on_hyphens=False, drop_whitespace=True) or [ln])
    return "\n".join(out)


class Doc(BaseDocTemplate):
    def __init__(self, path, title):
        super().__init__(path, pagesize=A4, leftMargin=2.0 * cm, rightMargin=2.0 * cm, topMargin=2.0 * cm, bottomMargin=2.0 * cm,
                         title=title, author="24I-3106 Salman Asad, 24I-3166 Bilal Tahir, 24I-3015 Taimoor Shaukat")
        fr = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate(id="p", frames=[fr], onPage=self._footer)])

    def _footer(self, canv, doc):
        canv.saveState()
        canv.setFont("Helvetica", 8)
        canv.setFillColor(colors.grey)
        canv.drawString(2.0 * cm, 1.1 * cm, "Smart Racing Championship - Design and Analysis of Algorithms - Section B")
        canv.drawRightString(A4[0] - 2.0 * cm, 1.1 * cm, f"Page {doc.page}")
        canv.restoreState()

    def afterFlowable(self, fl):
        if isinstance(fl, Paragraph) and fl.style.name in ("h1", "h2"):
            lvl = 0 if fl.style.name == "h1" else 1
            txt = re.sub(r"<[^>]+>", "", fl.getPlainText())
            self.notify("TOCEntry", (lvl, txt, self.page))


class Report:
    def __init__(self, path, title):
        self.path, self.title = path, title
        self.story, self.md = [], []
        self.fig_n = self.tab_n = 0
        self.stats = {"figures": 0, "tables": 0}

    # ---- text
    def h1(self, t, newpage=True):
        if newpage and self.story:
            self.story.append(PageBreak())
        self.story.append(Paragraph(t, H1)); self.md.append(f"\n# {re.sub('<[^>]+>', '', t)}\n")

    def h2(self, t):
        self.story.append(Paragraph(t, H2)); self.md.append(f"\n## {re.sub('<[^>]+>', '', t)}\n")

    def h3(self, t):
        self.story.append(Paragraph(t, H3)); self.md.append(f"\n### {re.sub('<[^>]+>', '', t)}\n")

    def p(self, t):
        self.story.append(Paragraph(t, BODY)); self.md.append(re.sub("<br/>", "\n", re.sub(r"<b>(.*?)</b>", r"**\1**", re.sub(r"<i>(.*?)</i>", r"*\1*", t))) + "\n")

    def bullets(self, items):
        for it in items:
            self.story.append(Paragraph("&bull; " + it, ParagraphStyle("b", parent=BODY, leftIndent=12, firstLineIndent=-8, spaceAfter=2)))
            self.md.append("- " + re.sub(r"<[^>]+>", "", it))
        self.story.append(Spacer(1, 4)); self.md.append("")

    def code(self, t):
        self.story.append(Preformatted(_wrap_code(t.strip("\n")), CODE)); self.md.append("```\n" + t.strip("\n") + "\n```\n")

    def space(self, h=6):
        self.story.append(Spacer(1, h))

    def pagebreak(self):
        self.story.append(PageBreak())

    # ---- tables / figures
    def table(self, rows, caption, colw=None, header=True, font=7.8):
        self.tab_n += 1; self.stats["tables"] += 1
        cs = ParagraphStyle("c", parent=CELL, fontSize=font, leading=font + 1.9)
        csb = ParagraphStyle("cb", parent=cs, fontName="Helvetica-Bold")
        data = [[Paragraph(str(c), csb if (header and i == 0) else cs) for c in r] for i, r in enumerate(rows)]
        n = len(rows[0])
        w = colw or [self.width_avail() / n] * n
        t = Table(data, colWidths=w, repeatRows=1 if header else 0)
        st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b8c0cc")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
        if header:
            st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe7f3")))
        for i in range(1, len(rows)):
            if i % 2 == 0:
                st.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f6f8fb")))
        t.setStyle(TableStyle(st))
        cap = Paragraph(f"Table {self.tab_n}: {caption}", CAP)
        self.story.append(KeepTogether([t, cap]) if len(rows) < 25 else t)
        if len(rows) >= 25:
            self.story.append(cap)
        self.md.append(f"**Table {self.tab_n}: {re.sub('<[^>]+>', '', caption)}**\n")
        self.md.append("| " + " | ".join(re.sub("<[^>]+>", "", str(c)) for c in rows[0]) + " |")
        self.md.append("|" + "|".join("---" for _ in rows[0]) + "|")
        for r in rows[1:]:
            self.md.append("| " + " | ".join(re.sub("<[^>]+>", "", str(c)) for c in r) + " |")
        self.md.append("")

    def width_avail(self):
        return A4[0] - 4.0 * cm

    def fig(self, path, caption, width=None):
        from reportlab.lib.utils import ImageReader
        self.fig_n += 1; self.stats["figures"] += 1
        iw, ih = ImageReader(path).getSize()
        w = min(width or self.width_avail(), self.width_avail())
        h = w * ih / iw
        maxh = 17.5 * cm
        if h > maxh:
            w, h = w * maxh / h, maxh
        img = Image(path, width=w, height=h)
        self.story.append(KeepTogether([img, Paragraph(f"Figure {self.fig_n}: {caption}", CAP)]))
        rel = os.path.relpath(path, os.path.dirname(self.path))
        self.md.append(f"![Figure {self.fig_n}: {re.sub('<[^>]+>', '', caption)}]({rel})\n\n*Figure {self.fig_n}: {re.sub('<[^>]+>', '', caption)}*\n")

    def build(self, title_flowables):
        toc = TableOfContents()
        toc.levelStyles = [ParagraphStyle("t1", fontName="Helvetica-Bold", fontSize=10.5, leading=15, leftIndent=0),
                           ParagraphStyle("t2", fontName="Helvetica", fontSize=9, leading=12.5, leftIndent=16)]
        doc = Doc(self.path, self.title)
        story = list(title_flowables) + [PageBreak(), Paragraph("Table of Contents", ParagraphStyle("toch", parent=H1)), toc, PageBreak()] + self.story
        doc.multiBuild(story)
        with open(os.path.splitext(self.path)[0] + ".md", "w") as f:
            f.write("\n".join(self.md))
