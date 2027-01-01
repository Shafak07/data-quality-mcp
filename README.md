# Data Quality MCP

[![Tests](https://github.com/Shafak07/data-quality-mcp/actions/workflows/tests.yml/badge.svg)](https://github.com/Shafak07/data-quality-mcp/actions/workflows/tests.yml)

An MCP server, written in Python, that lets an AI app check CSV files for data problems. Its tools only read files.

## Tools

- [x] `profile_csv`: row count, column names and types
- [x] `find_missing`: empty values in each column
- [x] `find_duplicates`: repeated rows
- [x] `check_rules`: simple rules, such as age must be 0-120

## Set up (Windows, Python 3.11 or newer)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Run the tests

```powershell
.venv\Scripts\python -m pytest
```

## Try it in MCP Inspector (needs Node.js)

```powershell
npx @modelcontextprotocol/inspector .venv\Scripts\python.exe server.py
```

## Test log

| Case | Expected | What happened | Fix |
|---|---|---|---|
| Normal file (`samples/people.csv`) | 5 rows, 3 columns | 5 rows, 3 columns | None needed |
| File doesn't exist | Clear "File not found" error | "File not found" error with the path | None needed |
| Empty file | Clear error, no crash | Pandas raised `EmptyDataError`; the AI only saw "Error executing tool profile_csv", with no reason | Caught it in `load_csv` and raised a `ToolError` saying "File is empty" |
| Wrong column name | Clear error | "Column not found: agee" error that lists the real columns | None needed |
| Large file | Finishes in a reasonable time | | |
| AI picks the right tool | `profile_csv` for "what's in this file?" | | |
| AI's answer matches the file | Same numbers as the tool | | |
