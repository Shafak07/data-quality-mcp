import time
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
        "first_row_numbers": {"name": [3], "age": [2], "city": [2, 3]},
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


@pytest.mark.anyio
async def test_check_rules_finds_age_out_of_range(client):
    rules = [{"column": "age", "min": 0, "max": 120}]

    result = await client.call_tool("check_rules", {"path": SAMPLE, "rules": rules})

    assert not result.is_error
    assert result.structured_content == {
        "rows": 5,
        "results": [
            {
                "column": "age",
                "min": 0,
                "max": 120,
                "broken_rows": 1,
                "first_broken": [{"row": 5, "value": 250}],
            }
        ],
    }


@pytest.mark.anyio
async def test_check_rules_limits_text_and_empty_cells(client, tmp_path):
    file = tmp_path / "ages.csv"
    file.write_text("name,age\nA,0\nB,120\nC,-1\nD,121\nE,abc\nF,\n")
    rules = [{"column": "age", "min": 0, "max": 120}]

    result = await client.call_tool("check_rules", {"path": str(file), "rules": rules})

    # 0 and 120 are allowed, text breaks the rule, and an empty cell is skipped.
    assert result.structured_content["results"][0]["first_broken"] == [
        {"row": 3, "value": "-1"},
        {"row": 4, "value": "121"},
        {"row": 5, "value": "abc"},
    ]


@pytest.mark.anyio
async def test_check_rules_wrong_column_gives_clear_error(client):
    rules = [{"column": "agee", "min": 0}]

    result = await client.call_tool("check_rules", {"path": SAMPLE, "rules": rules})

    assert result.is_error
    assert "Column not found: agee" in result.content[0].text
    assert "name, age, city" in result.content[0].text


@pytest.mark.anyio
async def test_check_rules_needs_a_min_or_max(client):
    rules = [{"column": "age"}]

    result = await client.call_tool("check_rules", {"path": SAMPLE, "rules": rules})

    assert result.is_error
    assert "needs a min or a max" in result.content[0].text


@pytest.mark.anyio
async def test_large_file_is_correct_and_quick(client, tmp_path):
    # 1,000,000 rows. Only the last three have problems.
    file = tmp_path / "large.csv"
    with file.open("w") as f:
        f.write("id,age,city\n")
        f.writelines(f"{i},{i % 100},Delhi\n" for i in range(1, 999_998))
        f.write("999998,,Delhi\n")
        f.write("999999,250,Delhi\n")
        f.write("999999,250,Delhi\n")
    path = {"path": str(file)}
    rules = [{"column": "age", "min": 0, "max": 120}]

    start = time.perf_counter()
    profile = await client.call_tool("profile_csv", path)
    missing = await client.call_tool("find_missing", path)
    duplicates = await client.call_tool("find_duplicates", path)
    checked = await client.call_tool("check_rules", {**path, "rules": rules})
    seconds = time.perf_counter() - start

    assert profile.structured_content["rows"] == 1_000_000
    assert missing.structured_content["first_row_numbers"]["age"] == [999_998]
    assert duplicates.structured_content["first_row_numbers"] == [1_000_000]
    assert checked.structured_content["results"][0]["broken_rows"] == 2
    # Normally about 2 seconds. The limit is loose so a slow machine doesn't fail it.
    assert seconds < 30
