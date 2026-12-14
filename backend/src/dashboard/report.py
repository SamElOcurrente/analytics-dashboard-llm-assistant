from __future__ import annotations

import base64
import datetime as dt
import io
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from jinja2 import Environment, FileSystemLoader, select_autoescape  # noqa: E402

from .data import DataSet  # noqa: E402

env = Environment(
    loader=FileSystemLoader(Path(__file__).parent / "templates"), autoescape=select_autoescape()
)


def bar_chart(rows: list[dict], key: str, title: str) -> str:
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.barh([str(r[key]) for r in rows][::-1], [r["value"] for r in rows][::-1], color="#3b6ea5")
    ax.set_title(title, fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def render_html(ds: DataSet, group_by: str, metric: str | None, agg: str, title: str) -> str:
    rows = ds.aggregate(group_by, metric, agg, limit=15)
    return env.get_template("report.html").render(
        title=title,
        generated=dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        summary=ds.summary(),
        columns=ds.describe_columns(),
        rows=rows,
        group_by=group_by,
        metric=metric or "rows",
        agg=agg,
        chart=bar_chart(rows, group_by, f"{agg} of {metric or 'rows'} by {group_by}"),
    )


def render_pdf(html: str) -> bytes:
    from weasyprint import HTML

    return HTML(string=html).write_pdf()
