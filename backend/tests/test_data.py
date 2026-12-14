import datetime as dt
from types import SimpleNamespace

import polars as pl
import pytest

from dashboard import assistant
from dashboard.data import DataSet


@pytest.fixture
def ds():
    return DataSet(
        pl.DataFrame(
            {
                "city": ["A", "A", "B", "C", "B", "A"],
                "amount": [10.0, 20.0, 5.0, 7.0, 1.0, 3.0],
                "date": [dt.date(2024, m, 1) for m in (1, 1, 2, 2, 3, 3)],
            }
        )
    )


def test_aggregate(ds):
    assert ds.aggregate("city")[0] == {"city": "A", "value": 3}
    total = {r["city"]: r["value"] for r in ds.aggregate("city", "amount", "sum")}
    assert total == {"A": 33.0, "B": 6.0, "C": 7.0}
    assert ds.aggregate("city", filters={"city": "B"}) == [{"city": "B", "value": 2}]


def test_unknown_column_is_rejected(ds):
    with pytest.raises(ValueError, match="unknown column"):
        ds.aggregate("country")


def test_timeseries(ds):
    rows = ds.timeseries("date", "amount", "sum", "1mo")
    assert [r["value"] for r in rows] == [30.0, 12.0, 4.0]


def test_assistant_tool_loop(ds):
    """Fake OpenAI client: first asks for a tool, then answers with its result."""
    call = SimpleNamespace(
        id="c1",
        function=SimpleNamespace(
            name="aggregate", arguments='{"group_by": "city", "metric": "amount", "agg": "sum"}'
        ),
    )
    first = SimpleNamespace(
        tool_calls=[call],
        content=None,
        model_dump=lambda **_: {"role": "assistant", "tool_calls": []},
    )
    second = SimpleNamespace(tool_calls=None, content="A has the largest total (33).")
    seen = []

    def create(**kw):
        seen.append(kw["messages"])
        msg = first if len(seen) == 1 else second
        return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    out = assistant.ask(ds, "Which city sells most?", client=client)
    assert out["answer"].startswith("A has")
    assert out["tool_calls"] == [
        {"tool": "aggregate", "args": {"group_by": "city", "metric": "amount", "agg": "sum"}}
    ]
    assert '"value": 33.0' in seen[1][-1]["content"]


def test_tool_errors_are_returned_to_the_model(ds):
    assert "error" in assistant.run_tool(ds, "aggregate", {"group_by": "nope"})
