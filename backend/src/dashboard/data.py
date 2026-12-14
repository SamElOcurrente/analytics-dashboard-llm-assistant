"""Analytics over one table with Polars. Every public method validates its column arguments."""

from __future__ import annotations

from typing import Literal

import polars as pl

Agg = Literal["count", "sum", "mean", "median", "min", "max", "n_unique"]
Freq = Literal["1d", "1w", "1mo", "1q", "1y"]


def load_frame(source: str) -> pl.DataFrame:
    if source.startswith(("postgresql://", "postgres://", "mysql://", "sqlite://")):
        uri, _, query = source.partition("::")
        return pl.read_database_uri(query or "SELECT 1", uri)
    if source.endswith(".parquet"):
        return pl.read_parquet(source)
    return pl.read_csv(source, try_parse_dates=True, infer_schema_length=10_000)


class DataSet:
    def __init__(self, df: pl.DataFrame):
        self.df = df

    # ---- helpers
    def _check(self, *cols: str | None) -> None:
        unknown = [c for c in cols if c is not None and c not in self.df.columns]
        if unknown:
            raise ValueError(f"unknown column(s) {unknown}; available: {self.df.columns}")

    def _numeric(self) -> list[str]:
        return [c for c, t in self.df.schema.items() if t.is_numeric()]

    def _apply_filters(self, lf: pl.LazyFrame, filters: dict[str, str | int | float] | None):
        for col, value in (filters or {}).items():
            self._check(col)
            lf = lf.filter(pl.col(col).cast(pl.Utf8) == str(value))
        return lf

    # ---- public API (used by the REST endpoints and by the LLM tools)
    def describe_columns(self) -> list[dict]:
        out = []
        for name, dtype in self.df.schema.items():
            s = self.df[name]
            out.append(
                {
                    "name": name,
                    "dtype": str(dtype),
                    "nulls": s.null_count(),
                    "n_unique": s.n_unique(),
                    "example": None if s.is_null().all() else str(s.drop_nulls()[0]),
                }
            )
        return out

    def summary(self) -> dict:
        num = self._numeric()
        stats = self.df.select(num).describe().to_dicts() if num else []
        return {"rows": self.df.height, "columns": self.df.width, "numeric_stats": stats}

    def aggregate(
        self,
        group_by: str,
        metric: str | None = None,
        agg: Agg = "count",
        filters: dict | None = None,
        limit: int = 50,
        descending: bool = True,
    ) -> list[dict]:
        self._check(group_by, metric)
        if agg != "count" and metric is None:
            raise ValueError(f"aggregation '{agg}' needs a metric column")
        expr = pl.len() if agg == "count" else getattr(pl.col(metric), agg)()
        lf = self._apply_filters(self.df.lazy(), filters)
        return (
            lf.group_by(group_by)
            .agg(expr.alias("value"))
            .sort("value", descending=descending, nulls_last=True)
            .limit(limit)
            .collect()
            .to_dicts()
        )

    def timeseries(
        self,
        date_column: str,
        metric: str | None = None,
        agg: Agg = "count",
        freq: Freq = "1mo",
        filters: dict | None = None,
    ) -> list[dict]:
        self._check(date_column, metric)
        expr = pl.len() if agg == "count" else getattr(pl.col(metric), agg)()
        lf = self._apply_filters(self.df.lazy(), filters)
        dtype = self.df.schema[date_column]
        if not dtype.is_temporal():
            lf = lf.with_columns(pl.col(date_column).str.to_datetime(strict=False))
        return (
            lf.drop_nulls(date_column)
            .sort(date_column)
            .group_by_dynamic(date_column, every=freq)
            .agg(expr.alias("value"))
            .with_columns(pl.col(date_column).cast(pl.Utf8).alias("period"))
            .select("period", "value")
            .collect()
            .to_dicts()
        )

    def top_values(self, column: str, n: int = 10) -> list[dict]:
        self._check(column)
        return self.df[column].value_counts(sort=True).head(n).rename({column: "value"}).to_dicts()
