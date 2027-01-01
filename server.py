"""Data quality checker: an MCP server with read-only tools for CSV files."""

from pathlib import Path
from typing import Any

import pandas as pd
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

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
    """Count the empty values in each column of a CSV file."""
    df = load_csv(path)
    return {
        "rows": len(df),
        "missing": {name: int(count) for name, count in df.isna().sum().items()},
    }


@mcp.tool()
def find_duplicates(path: str) -> dict[str, Any]:
    """Find rows in a CSV file that exactly repeat an earlier row.

    Row 1 is the first row after the header. At most 20 row numbers are listed.
    """
    df = load_csv(path)
    repeated = df.duplicated()
    row_numbers = [i + 1 for i, is_repeat in enumerate(repeated) if is_repeat]
    return {
        "rows": len(df),
        "duplicate_rows": len(row_numbers),
        "first_row_numbers": row_numbers[:20],
    }


# Next: check_rules(...)


if __name__ == "__main__":
    mcp.run()
