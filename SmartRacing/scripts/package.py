"""Builds ~/Desktop/24I-3106_24I-3166_24I-3015_B.zip, then verifies it (testzip, manifest, extract + smoke + PDF + pytest)."""
import hashlib, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
NAME = "24I-3106_24I-3166_24I-3015_B"
desk = Path.home() / "Desktop"
if (Path.home() / "OneDrive" / "Desktop").exists():
    desk = Path.home() / "OneDrive" / "Desktop"
desk.mkdir(exist_ok=True)
EXCL = {".git", "__pycache__", ".pytest_cache", ".venv", "build", "dist", ".coverage", "node_modules"}
stage = Path(tempfile.mkdtemp(prefix="sr_stage_")) / NAME
(stage / "SmartRacing").mkdir(parents=True)


def copy_tree(src, dst):
    for p in src.rglob("*"):
        rel = p.relative_to(src)
        if any(part in EXCL for part in rel.parts) or p.suffix == ".pyc":
            continue
        if p.is_dir():
            (dst / rel).mkdir(parents=True, exist_ok=True)
        else:
            (dst / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst / rel)


for item in ROOT.iterdir():
    if item.name in EXCL or item.name == "Executable":
        continue
    if item.is_dir():
        copy_tree(item, stage / "SmartRacing" / item.name)
    else:
        shutil.copy2(item, stage / "SmartRacing" / item.name)
if (ROOT / "Executable").exists():
    shutil.copytree(ROOT / "Executable", stage / "Executable", symlinks=True)
    shutil.copy2(ROOT / "run.sh", stage / "Executable" / "run.sh")
    shutil.copy2(ROOT / "run.bat", stage / "Executable" / "run.bat")
shutil.copy2(ROOT / "report" / "Technical_Report.pdf", stage / "Technical_Report.pdf")
shutil.copytree(ROOT / "results", stage / "results", ignore=shutil.ignore_patterns("__pycache__"))
shutil.copy2(ROOT / "ASSETS_AND_ACKNOWLEDGEMENTS.md", stage / "ASSETS_AND_ACKNOWLEDGEMENTS.md")
(stage / "README.md").write_text(f"""# {NAME} - Smart Racing Championship

Group: 24I-3106 Salman Asad, 24I-3166 Bilal Tahir, 24I-3015 Taimoor Shaukat (Section B). Course: Design and Analysis of Algorithms.

| Path | Content |
|---|---|
| `Technical_Report.pdf` | the technical report (42+ pages, 10-part structure) |
| `SmartRacing/` | source (`core/`, `ui/`), data, tests, experiments, docs, scripts, `README.md` (install / run / controls) |
| `Executable/` | PyInstaller one-dir Linux build (`Executable/SmartRacing/SmartRacing`), plus `run.sh`/`run.bat` |
| `results/` | raw CSVs, charts, summary.md, environment.json, test_report.txt, coverage.txt |
| `ASSETS_AND_ACKNOWLEDGEMENTS.md` | libraries and licenses (no external assets) |

Quick start: `cd SmartRacing && ./run.sh` (Linux/macOS) or `run.bat` (Windows). Headless self-test: `python main.py --smoke`.
Tests: `cd SmartRacing && pip install -r requirements.txt && pytest -q`. Experiments: `python experiments/run_all.py` (full) or `--quick`.
A Windows .exe must be built on Windows with `scripts/build_exe.sh` equivalent (`pyinstaller --onedir --windowed main.py`); the run scripts are the portable path.
""")
zpath = desk / f"{NAME}.zip"
if zpath.exists():
    zpath.unlink()
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for p in sorted(stage.rglob("*")):
        if p.is_dir():
            continue
        zi = zipfile.ZipInfo.from_file(p, str(Path(NAME) / p.relative_to(stage)))   # keeps the unix mode (exec bit)
        zi.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(zi, p.read_bytes())
print("zip:", zpath, round(zpath.stat().st_size / 1e6, 1), "MB")
# ---------------- verification
with zipfile.ZipFile(zpath) as z:
    assert z.testzip() is None
    names = z.namelist()
    for need in ("Technical_Report.pdf", "README.md", "ASSETS_AND_ACKNOWLEDGEMENTS.md", "SmartRacing/main.py", "SmartRacing/docs/CRITIQUES.md", "SmartRacing/docs/VIVA_GUIDE.md",
                 "SmartRacing/docs/RULES_FROZEN.md", "SmartRacing/docs/TRACEABILITY.md", "SmartRacing/data/tracks/circuit_1.json", "results/raw/environment.json", "results/summary.md"):
        assert f"{NAME}/{need}" in names, need
    zero = [i.filename for i in z.infolist() if not i.is_dir() and i.file_size == 0 and not i.filename.endswith(("__init__.py", "REQUESTED")) and "/Executable/" not in i.filename]
    assert not zero, zero
    assert not any(any(b in n.split("/") for b in (".git", "__pycache__", ".venv")) for n in names)
tmp = Path(tempfile.mkdtemp(prefix="sr_extract_"))
with zipfile.ZipFile(zpath) as z:
    for zi in z.infolist():
        z.extract(zi, tmp)
        mode = zi.external_attr >> 16
        if mode:
            os.chmod(tmp / zi.filename, mode)      # unzip tools restore the exec bit; zipfile does not
ex = tmp / NAME
env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
venv = tmp / "venv"
subprocess.run([sys.executable, "-m", "venv", "--system-site-packages", str(venv)], check=True)
py = str(venv / "bin" / "python") if (venv / "bin").exists() else str(venv / "Scripts" / "python.exe")
subprocess.run([py, "-m", "pip", "install", "-q", "-r", str(ex / "SmartRacing" / "requirements.txt")], check=True)
r = subprocess.run([py, "main.py", "--smoke"], cwd=ex / "SmartRacing", env=env, capture_output=True, text=True)
assert "SMOKE OK" in r.stdout, r.stdout + r.stderr
print("extracted smoke test:", r.stdout.strip().splitlines()[-1])
from pypdf import PdfReader
print("extracted PDF pages:", len(PdfReader(str(ex / "Technical_Report.pdf")).pages))
if (ex / "Executable" / "SmartRacing" / "SmartRacing").exists():
    r = subprocess.run([str(ex / "Executable" / "SmartRacing" / "SmartRacing"), "--smoke"], env=env, capture_output=True, text=True, timeout=120)
    print("extracted executable smoke:", r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:])
t = subprocess.run([py, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider"], cwd=ex / "SmartRacing", env=env, capture_output=True, text=True)
tail = t.stdout.strip().splitlines()[-1]
print("extracted pytest:", tail)
assert t.returncode == 0, t.stdout[-1500:]
sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
(desk / f"{NAME}.zip.sha256").write_text(f"{sha}  {NAME}.zip\n")
print("sha256:", sha)
# malware sanity: network / process primitives in SHIPPED game code (core/, ui/, main.py)
import re
hits = []
for f in list((ex / "SmartRacing" / "core").glob("*.py")) + list((ex / "SmartRacing" / "ui").glob("*.py")) + [ex / "SmartRacing" / "main.py"]:
    for m in re.finditer(r"\b(subprocess|requests|urllib|socket|os\.system|eval\(|exec\()", f.read_text()):
        hits.append((f.name, m.group(0)))
print("network/process primitives in core/ui/main.py:", hits or "none")
shutil.rmtree(tmp, ignore_errors=True)
print("PACKAGE OK", zpath)
