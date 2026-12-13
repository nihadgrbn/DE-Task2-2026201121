import time
import numpy as np
import pandas as pd
import polars as pl

SID = 2026201121
ORDERS_FILE = f"orders_{SID}.csv"
CUSTOMERS_FILE = f"customers_{SID}.jsonl"

CITY_MAP = {
    "bakı": "Bakı", "baku": "Bakı", "baki": "Bakı",
    "gəncə": "Gəncə", "gence": "Gəncə", "ganja": "Gəncə",
    "sumqayıt": "Sumqayıt", "sumgait": "Sumqayıt",
    "lənkəran": "Lənkəran", "lankaran": "Lənkəran",
}

def run_pandas():
    customers = pd.read_json(CUSTOMERS_FILE, lines=True).drop_duplicates(subset=["customer_id"], keep="first")
    customers["city"] = customers["city"].str.strip().str.lower().map(CITY_MAP)

    orders = pd.read_csv(ORDERS_FILE).drop_duplicates(keep="first")
    orders["status"] = orders["status"].str.strip().str.lower()
    orders["amount"] = pd.to_numeric(orders["amount"], errors="coerce")
    orders["order_date"] = pd.to_datetime(orders["order_date"], format="%d.%m.%Y", errors="coerce")

    orders = orders[
        orders["amount"].notna()
        & (orders["amount"] > 0)
        & (orders["amount"] <= 1000)
        & (orders["order_date"] <= "2026-12-31")
        & (orders["status"] == "completed")
    ].copy()
    orders["month"] = orders["order_date"].dt.month

    merged = pd.merge(
        orders, customers[["customer_id", "city"]],
        on="customer_id", how="inner", validate="many_to_one"
    )
    return merged.pivot_table(index="city", columns="month", values="amount", aggfunc="sum").round(2).sort_index()

def build_polars_lazy():
    lf_cust = (
        pl.scan_ndjson(CUSTOMERS_FILE)
        .unique(subset=["customer_id"], keep="first")
        .with_columns(
            pl.col("city").str.strip_chars().str.to_lowercase().replace_strict(CITY_MAP).alias("city")
        )
        .select(["customer_id", "city"])
    )

    lf_ord = (
        pl.scan_csv(ORDERS_FILE, schema_overrides={"amount": pl.String})
        .unique(keep="first")
        .with_columns([
            pl.col("status").str.strip_chars().str.to_lowercase().alias("status"),
            pl.col("amount").cast(pl.Float64, strict=False).alias("amount"),
            pl.col("order_date").str.to_date("%d.%m.%Y", strict=False).alias("order_date"),
        ])
        .filter(
            pl.col("amount").is_not_null()
            & (pl.col("amount") > 0)
            & (pl.col("amount") <= 1000)
            & (pl.col("order_date") <= pl.date(2026, 12, 31))
            & (pl.col("status") == "completed")
        )
        .with_columns(pl.col("order_date").dt.month().alias("month"))
    )

    return (
        lf_ord.join(lf_cust, on="customer_id", how="inner")
        .group_by(["city", "month"])
        .agg(pl.col("amount").sum().round(2).alias("revenue"))
        .sort(["city", "month"])
    )

if __name__ == "__main__":
    lf = build_polars_lazy()
    print("=== POLARS EXPLAIN (OPTIMIZED) ===")
    print(lf.explain(optimized=True))

    # Nəticələrin 100% eyni olduğunu yoxlayaq
    pivot_pd = run_pandas()
    pivot_pl_raw = lf.collect().pivot(index="city", on="month", values="revenue").sort("city")
    pivot_pl = pd.DataFrame(pivot_pl_raw.to_dict(as_series=False)).set_index("city")
    pivot_pl.columns = [int(c) for c in pivot_pl.columns]
    pivot_pl = pivot_pl[sorted(pivot_pl.columns)]

    max_diff = (pivot_pd - pivot_pl).abs().max().max()
    print(f"\npandas vs Polars maksimum fərq: {max_diff}")

    # 3 ölçmənin ortası
    pd_times, pl_times = [], []
    for _ in range(3):
        t0 = time.perf_counter()
        run_pandas()
        pd_times.append(time.perf_counter() - t0)

        t0 = time.perf_counter()
        build_polars_lazy().collect().pivot(index="city", on="month", values="revenue")
        pl_times.append(time.perf_counter() - t0)

    pd_avg = np.mean(pd_times) * 1000
    pl_avg = np.mean(pl_times) * 1000
    print(f"\n=== BENCHMARK (3 ölçmənin ortası) ===")
    print(f"pandas: {[round(x * 1000, 1) for x in pd_times]} ms -> orta: {pd_avg:.1f} ms")
    print(f"Polars: {[round(x * 1000, 1) for x in pl_times]} ms -> orta: {pl_avg:.1f} ms")
    print(f"Sürət fərqi: Polars {pd_avg / pl_avg:.2f}x daha sürətlidir")