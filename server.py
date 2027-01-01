"""Data quality checker: an MCP server with read-only tools for CSV files."""

from pathlib import Path
from typing import Any

import pandas as pd
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, ConfigDict

mcp = MCPServer("Data Quality Checker")


def load_csv(path: str) -> pd.DataFrame:
    """Read a CSV file. A ToolError message is shown to the AI, so keep it clear."""
    file = Path(path)
    if not file.is_file():
        raise ToolError(f"File not found: {path}")
    try:
        return pd.read_csv(file)
    except pd.errors.EmptyDataError:
        raise ToolError(f"File is empty: {path}")


def true_row_numbers(marks: pd.Series) -> list[int]:
    """Turn a True/False column into row numbers. Row 1 is the first row after the header."""
    return [i + 1 for i, is_true in enumerate(marks) if is_true]


@mcp.tool()
def profile_csv(path: str) -> dict[str, Any]:
    """Get the row count, column names and column types of a CSV file."""
    df = load_csv(path)
    return {
        "rows": len(df),
        "columns": {name: str(dtype) for name, dtype in df.dtypes.items()},
    }


@mcp.tool()
def find_missing(path: str) -> dict[str, Any]:
    """Count the empty values in each column of a CSV file and say which rows they are in.

    Row 1 is the first row after the header. At most 20 row numbers are listed per column.
    """
    df = load_csv(path)
    empty = df.isna()
    return {
        "rows": len(df),
        "missing": {name: int(count) for name, count in empty.sum().items()},
        "first_row_numbers": {name: true_row_numbers(empty[name])[:20] for name in df.columns},
    }


@mcp.tool()
def find_duplicates(path: str) -> dict[str, Any]:
    """Find rows in a CSV file that exactly repeat an earlier row.

    Row 1 is the first row after the header. At most 20 row numbers are listed.
    """
    df = load_csv(path)
    row_numbers = true_row_numbers(df.duplicated())
    return {
        "rows": len(df),
        "duplicate_rows": len(row_numbers),
        "first_row_numbers": row_numbers[:20],
    }


class Rule(BaseModel):
    """Numbers in a column must be from min to max. Leave one out for no limit on that side."""

    model_config = ConfigDict(extra="forbid")

    column: str
    min: float | None = None
    max: float | None = None


@mcp.tool()
def check_rules(path: str, rules: list[Rule]) -> dict[str, Any]:
    """Check number rules on a CSV file, such as age must be 0-120.

    Text in a number column breaks the rule. Empty cells are skipped; use find_missing for those.
    Row 1 is the first row after the header. At most 20 broken rows are listed per rule.
    """
    df = load_csv(path)
    results = []
    for rule in rules:
        if rule.column not in df.columns:
            raise ToolError(f"Column not found: {rule.column}. Columns are: {', '.join(df.columns)}")
        if rule.min is None and rule.max is None:
            raise ToolError(f"The rule for {rule.column} needs a min or a max")

        values = df[rule.column].dropna()
        numbers = pd.to_numeric(values, errors="coerce")
        broken = numbers.isna()
        if rule.min is not None:
            broken = broken | (numbers < rule.min)
        if rule.max is not None:
            broken = broken | (numbers > rule.max)

        # Put the skipped empty cells back as False so row numbers match the file.
        row_numbers = true_row_numbers(broken.reindex(df.index, fill_value=False))
        cells = df[rule.column].tolist()
        results.append(
            {
                "column": rule.column,
                "min": rule.min,
                "max": rule.max,
                "broken_rows": len(row_numbers),
                "first_broken": [{"row": n, "value": cells[n - 1]} for n in row_numbers[:20]],
            }
        )
    return {"rows": len(df), "results": results}


if __name__ == "__main__":
    mcp.run()
