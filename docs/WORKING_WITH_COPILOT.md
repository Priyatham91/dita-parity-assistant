# Development handoff

This note is for anyone continuing work on the DITA Parity Assistant. It is
optional and is not needed to run the tool.

## Start the assistant

From the repository root, create a Python environment, install the listed
dependencies, and start the launcher:

```bash
python3 -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python launcher.py
```

The launcher starts the local web server and opens `http://localhost:8000/`.
Keep its terminal open while using the assistant; Ctrl+C stops it. The upload
page links to the writer instructions at `/guide`.

## Check changes

Run the regression suite and the standalone checks from the repository root:

```bash
python -m unittest discover -s tests -p "test_regression_fixes.py" -v
python tests/test_normalize_typography.py
python tests/test_note_prefix.py
```

GitHub Actions also runs Ruff and these checks. The HTML parser smoke script is
manual because it needs a separately saved article page.

## Project map

- `app/` — article parsing, alignment, patching, validation, and reports
- `tests/` — regression and focused checks
- `schematron/` — example validation rules
- `WRITER_GUIDE.md` — instructions for writers, also served at `/guide`
- `ARCHITECTURE.md` — pipeline and safety-rule reference

The regression suite defines expected behavior. When changing a pipeline rule,
update or add a focused regression case and run the checks above.
