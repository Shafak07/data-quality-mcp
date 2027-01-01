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


# Next: find_duplicates(path), then check_rules(...)


if __name__ == "__main__":
    mcp.run()
