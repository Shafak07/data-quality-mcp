# Data Quality MCP

[![Tests](https://github.com/Shafak07/data-quality-mcp/actions/workflows/tests.yml/badge.svg)](https://github.com/Shafak07/data-quality-mcp/actions/workflows/tests.yml)

An MCP server, written in Python, that lets an AI app check CSV files for data problems. Its tools only read files.

## Tools

- [x] `profile_csv`: row count, column names and types
- [x] `find_missing`: empty values in each column, with row numbers
- [x] `find_duplicates`: repeated rows
- [x] `check_rules`: simple rules, such as age must be 0-120, with the values that break them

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

## Connect it to Claude Code

Run this in the project folder:

```powershell
claude mcp add data-quality -- "$PWD\.venv\Scripts\python.exe" "$PWD\server.py"
```

Then ask something like "Are there any gaps in samples/people.csv?"

## Test log

| Case | Expected | What happened | Fix |
|---|---|---|---|
| Normal file (`samples/people.csv`) | 5 rows, 3 columns | 5 rows, 3 columns | None needed |
| File doesn't exist | Clear "File not found" error | "File not found" error with the path | None needed |
| Empty file | Clear error, no crash | Pandas raised `EmptyDataError`; the AI only saw "Error executing tool profile_csv", with no reason | Caught it in `load_csv` and raised a `ToolError` saying "File is empty" |
| Wrong column name | Clear error | "Column not found: agee" error that lists the real columns | None needed |
| Large file (1,000,000 rows, 17 MB) | Finishes in a reasonable time | Each tool took under 1 second on my PC, with the right results | None needed |
| AI picks the right tool | `profile_csv` for "what's in this file?" | Asked Claude 4 questions without naming a tool. It used the right tool first each time, and often ran extra ones. For "what's in this file?" it ran all four | None needed |
| AI's answer matches the file | Same numbers as the tool | All counts matched. But Claude couldn't say what the bad age was, or which rows had empty cells, because the tools didn't return that | `check_rules` now returns the bad values and `find_missing` returns row numbers. Asked again: Claude said row 5 is 250 and row 2 has no age |
