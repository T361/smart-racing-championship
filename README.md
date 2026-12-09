# 24I-3106_24I-3166_24I-3015_B - Smart Racing Championship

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

Windows `.exe`: built automatically by GitHub Actions (`.github/workflows/build.yml`, windows-latest) - download `SmartRacing-windows.zip` from the Releases page. Rubric audit: `RUBRIC_AUDIT.md`. One-line run: `bash run.sh` (see `how to run.txt`).
