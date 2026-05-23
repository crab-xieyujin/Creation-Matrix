# Encoding Policy

This repo uses a single encoding policy to avoid mojibake on Windows:

- All source files and docs are saved as `UTF-8`.
- Most text files use LF line endings.
- Windows shell scripts use CRLF line endings.
- Python text I/O must always pass `encoding="utf-8"`.
- Windows runtime sets `PYTHONUTF8=1` and `PYTHONIOENCODING=utf-8`.

## Daily Use

- Start the project with `start_toutiao.bat` on Windows.
- In VS Code, keep the workspace recommendation from `.vscode/settings.json`.
- Run `npm run check:encoding` before committing if you touched Chinese content or generated files.

## Copy To New Projects

When you start a new project, copy these files first:

- `.editorconfig`
- `.gitattributes`
- `.vscode/settings.json`
- `scripts/check_encoding.py`

If the project has Python on Windows, also copy the runtime bootstrap pattern from:

- `backend/src/toutiao_pipeline/runtime_utf8.py`

## Troubleshooting

- If a file looks wrong only in the terminal, it is usually a display issue.
- If the file also looks wrong in VS Code after reopening as UTF-8, the file content was likely saved incorrectly and needs repair from history or a recovery script.
