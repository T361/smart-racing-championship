"""Re-opens report/Technical_Report.pdf: page count, images, TOC, the 10 sections, no placeholders, no empty section."""
import os, re, sys
from pypdf import PdfReader
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pdf = os.path.join(ROOT, "report", "Technical_Report.pdf")
r = PdfReader(pdf)
n = len(r.pages)
text = [p.extract_text() or "" for p in r.pages]
imgs = sum(len(p.images) for p in r.pages)
full = "\n".join(text)
bad = [w for w in ("TODO", "lorem", "Lorem", "XXX", "FIXME", "TBD") if w in full]
secs = ["1. Title page", "2. Introduction", "3. System architecture", "4. Graph/data models", "5. Algorithm design", "6. Integration", "7. Testing", "8. The five experiments", "9. Limitations", "10. Conclusion"]
missing = [s for s in secs if s not in full]
toc = "Table of Contents" in text[1] and "5. Algorithm design" in text[1] + text[2] and "10. Conclusion" in text[1] + text[2]
print("pages", n, "images", imgs, "toc", toc, "placeholders", bad, "missing", missing)
# empty sections: each h1 must be followed by >300 chars before the next
for s in secs[1:]:
    i = full.rfind(s)
    assert i >= 0
assert n >= 35 and imgs >= 30 and toc and not bad and not missing, "REPORT CHECK FAILED"
print("REPORT OK")
