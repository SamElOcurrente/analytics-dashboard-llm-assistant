from __future__ import annotations

from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

from . import assistant, report
from .auth import current_user
from .data import Agg, DataSet, Freq, load_frame
from .settings import settings

app = FastAPI(title="Analytics dashboard API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@lru_cache
def dataset() -> DataSet:
    return DataSet(load_frame(settings.data_source))


def bad_request(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


class AskRequest(BaseModel):
    question: str
    history: list[dict] = []


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/columns")
def columns(user=Depends(current_user)):
    return dataset().describe_columns()


@app.get("/api/summary")
def summary(user=Depends(current_user)):
    return dataset().summary()


@app.get("/api/aggregate")
def aggregate(
    group_by: str,
    metric: str | None = None,
    agg: Agg = "count",
    limit: int = 20,
    user=Depends(current_user),
):
    return bad_request(dataset().aggregate, group_by, metric, agg, limit=limit)


@app.get("/api/timeseries")
def timeseries(
    date_column: str,
    metric: str | None = None,
    agg: Agg = "count",
    freq: Freq = "1mo",
    user=Depends(current_user),
):
    return bad_request(dataset().timeseries, date_column, metric, agg, freq)


@app.post("/api/assistant")
def ask(req: AskRequest, user=Depends(current_user)):
    return assistant.ask(dataset(), req.question, req.history[-10:])


@app.get("/api/report.pdf")
def pdf(
    group_by: str,
    metric: str | None = None,
    agg: Agg = "count",
    title: str = "Data report",
    user=Depends(current_user),
):
    html = bad_request(report.render_html, dataset(), group_by, metric, agg, title)
    return Response(
        report.render_pdf(html),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="report.pdf"'},
    )
