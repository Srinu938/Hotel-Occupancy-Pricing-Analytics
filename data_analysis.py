"""Local Python batch runner, no Colab dependencies. Optional Spark SQL/Parquet."""
from pathlib import Path
import argparse
import json
import pandas as pd
from analytics import prepare, summarize

GROUPS = {"overview": [], "monthly": ["month", "hotel"], "hotel_summary": ["hotel"],
          "lead_time": ["lead_band"], "segment": ["market_segment"]}

def spark_exports(d, out):
    from pyspark.sql import SparkSession
    spark = SparkSession.builder.master("local[2]").appName("HotelAnalytics").getOrCreate()
    try:
        fields = ["hotel","month","market_segment","lead_band","is_canceled","room_nights","estimated_revenue"]
        records = d[fields].copy()
        for c in fields[:4]:
            records[c] = records[c].astype(str)
        sdf = spark.createDataFrame(records)
        dest = str((out / "bookings.parquet").resolve())
        sdf.write.mode("overwrite").parquet(dest)
        spark.read.parquet(dest).createOrReplaceTempView("bookings")
        for name, keys in GROUPS.items():
            prefix = ", ".join(keys) + ", " if keys else ""
            clause = " GROUP BY " + ", ".join(keys) if keys else ""
            query = f"""SELECT {prefix}COUNT(*) AS bookings,
                SUM(is_canceled) AS cancellations,
                SUM(room_nights) AS room_nights,
                SUM(estimated_revenue) AS estimated_revenue,
                COUNT(*) - SUM(is_canceled) AS non_canceled,
                100.0 * AVG(is_canceled) AS cancellation_pct,
                SUM(estimated_revenue) / NULLIF(SUM(room_nights), 0) AS realized_adr
                FROM bookings{clause}"""
            spark.sql(query).toPandas().to_csv(out / f"{name}.csv", index=False)
    finally:
        spark.stop()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/hotel_bookings.csv")
    parser.add_argument("--output", default="results")
    parser.add_argument("--spark", action="store_true", help="Use Spark SQL and export Parquet")
    args = parser.parse_args()
    data, audit = prepare(pd.read_csv(args.input))
    if data.empty:
        raise SystemExit("No usable bookings after cleaning.")
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    (out / "data_quality.json").write_text(json.dumps(audit, indent=2))
    if args.spark:
        spark_exports(data, out)
    else:
        for name, keys in GROUPS.items():
            summarize(data, keys).to_csv(out / f"{name}.csv", index=False)
    print(json.dumps(audit, indent=2))
    print(pd.read_csv(out / "overview.csv").to_string(index=False))
    print(f"Exports: {out.resolve()}")

if __name__ == "__main__":
    main()
