from pathlib import Path

import pytest
from mcp import Client

from server import mcp

SAMPLE = str(Path(__file__).parent / "samples" / "people.csv")
EMPTY = str(Path(__file__).parent / "samples" / "empty.csv")


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    async with Client(mcp, raise_exceptions=True) as c:
        yield c


@pytest.mark.anyio
async def test_profile_csv_counts_rows_and_columns(client):
    result = await client.call_tool("profile_csv", {"path": SAMPLE})

    assert not result.is_error
    assert result.structured_content["rows"] == 5
    assert list(result.structured_content["columns"]) == ["name", "age", "city"]


@pytest.mark.anyio
async def test_missing_file_gives_clear_error(client):
    result = await client.call_tool("profile_csv", {"path": "no_such_file.csv"})

    assert result.is_error
    assert "File not found" in result.content[0].text


@pytest.mark.anyio
async def test_empty_file_gives_clear_error(client):
    result = await client.call_tool("profile_csv", {"path": EMPTY})

    assert result.is_error
    assert "File is empty" in result.content[0].text


@pytest.mark.anyio
async def test_find_missing_counts_empty_values(client, tmp_path):
    file = tmp_path / "gaps.csv"
    file.write_text("name,age,city\nAsha,30,Delhi\nRavi,,\n,25,\n")

    result = await client.call_tool("find_missing", {"path": str(file)})

    assert not result.is_error
    assert result.structured_content == {
        "rows": 3,
        "missing": {"name": 1, "age": 1, "city": 2},
    }


@pytest.mark.anyio
async def test_find_duplicates_finds_repeated_rows(client):
    result = await client.call_tool("find_duplicates", {"path": SAMPLE})

    assert not result.is_error
    assert result.structured_content == {
        "rows": 5,
        "duplicate_rows": 1,
        "first_row_numbers": [4],
    }


@pytest.mark.anyio
async def test_find_duplicates_lists_at_most_20_rows(client, tmp_path):
    file = tmp_path / "repeats.csv"
    file.write_text("name\n" + "Asha\n" * 31)

    result = await client.call_tool("find_duplicates", {"path": str(file)})

    assert result.structured_content["duplicate_rows"] == 30
    assert result.structured_content["first_row_numbers"] == list(range(2, 22))
