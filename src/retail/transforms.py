"""
Transformations shared by the notebooks.

Kept free of notebook globals (spark, dbutils) so they can be unit-tested
on a plain laptop or a GitHub runner with a local SparkSession.
"""

import random
from datetime import datetime, timedelta

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F
from pyspark.sql.window import Window

VALID_STATUSES = ["PLACED", "SHIPPED", "DELIVERED", "CANCELLED", "RETURNED"]
COUNTRIES = ["GB", "IE", "FR", "DE", "ES", "NL"]


def table_name(catalog: str, schema: str, table: str) -> str:
    """Fully qualified Unity Catalog name — the only place env-specific naming happens."""
    for part in (catalog, schema, table):
        if not part or not part.replace("_", "").isalnum():
            raise ValueError(f"Invalid identifier: {part!r}")
    return f"{catalog}.{schema}.{table}"


def generate_orders(spark: SparkSession, row_count: int, seed: int = 7) -> DataFrame:
    """Synthetic raw orders, including a few deliberately bad rows for the quality checks."""
    rng = random.Random(seed)
    now = datetime(2026, 12, 1)
    rows = []
    for i in range(row_count):
        ts = now - timedelta(minutes=rng.randint(0, 60 * 24 * 30))
        rows.append((
            f"ORD-{i:07d}",
            f"CUST-{rng.randint(1, max(1, row_count // 10)):05d}",
            rng.choice(COUNTRIES),
            rng.choice(VALID_STATUSES),
            rng.randint(1, 5),
            round(rng.uniform(3, 400), 2),
            ts,
        ))
    # Bad data on purpose: a duplicate, a negative amount, a null customer, an unknown status
    if row_count >= 4:
        rows.append(rows[0])
        rows.append(("ORD-BAD-001", "CUST-00001", "GB", "PLACED", 1, -10.0, now))
        rows.append(("ORD-BAD-002", None, "GB", "PLACED", 1, 10.0, now))
        rows.append(("ORD-BAD-003", "CUST-00001", "GB", "LOST", 1, 10.0, now))

    schema = "order_id string, customer_id string, country string, status string, " \
             "quantity int, unit_price double, order_ts timestamp"
    return spark.createDataFrame(rows, schema)


def clean_orders(raw: DataFrame) -> DataFrame:
    """Silver rules: valid keys, positive price, known status, one row per order_id."""
    latest = Window.partitionBy("order_id").orderBy(F.col("order_ts").desc())
    return (
        raw
        .filter(F.col("order_id").isNotNull() & F.col("customer_id").isNotNull())
        .filter(F.col("unit_price") > 0)
        .filter(F.col("quantity") > 0)
        .filter(F.col("status").isin(VALID_STATUSES))
        .withColumn("_rn", F.row_number().over(latest))
        .filter("_rn = 1")
        .drop("_rn")
        .withColumn("country", F.upper(F.trim("country")))
        .withColumn("amount", F.round(F.col("quantity") * F.col("unit_price"), 2))
        .withColumn("order_date", F.to_date("order_ts"))
    )


def daily_sales(silver: DataFrame) -> DataFrame:
    """Gold: revenue per day and country, excluding cancelled and returned orders."""
    return (
        silver
        .filter(~F.col("status").isin("CANCELLED", "RETURNED"))
        .groupBy("order_date", "country")
        .agg(
            F.countDistinct("order_id").alias("orders"),
            F.round(F.sum("amount"), 2).alias("revenue"),
        )
    )


def quality_failures(silver: DataFrame) -> dict:
    """Checks the published silver table must pass. Returns {check_name: failing_row_count}."""
    checks = {
        "duplicate_order_id": silver.count() - silver.select("order_id").distinct().count(),
        "non_positive_amount": silver.filter(F.col("amount") <= 0).count(),
        "null_customer": silver.filter(F.col("customer_id").isNull()).count(),
        "unknown_status": silver.filter(~F.col("status").isin(VALID_STATUSES)).count(),
    }
    return {name: n for name, n in checks.items() if n > 0}
