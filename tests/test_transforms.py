import os
import sys

import pytest
from pyspark.sql import SparkSession

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from retail.transforms import (  # noqa: E402
    clean_orders, daily_sales, generate_orders, quality_failures, table_name,
)


@pytest.fixture(scope="session")
def spark():
    session = (
        SparkSession.builder.master("local[1]")
        .appName("retail-tests")
        .config("spark.sql.shuffle.partitions", "1")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )
    yield session
    session.stop()


def test_table_name_builds_fqn():
    assert table_name("workspace", "retail_uat", "silver_orders") == "workspace.retail_uat.silver_orders"


@pytest.mark.parametrize("bad", ["", "retail-uat", "x; DROP TABLE y"])
def test_table_name_rejects_bad_identifiers(bad):
    with pytest.raises(ValueError):
        table_name("workspace", bad, "orders")


def test_generator_includes_bad_rows(spark):
    raw = generate_orders(spark, 50)
    assert raw.count() == 54
    assert raw.filter("unit_price < 0").count() == 1


def test_clean_orders_removes_every_bad_row(spark):
    silver = clean_orders(generate_orders(spark, 50))
    assert quality_failures(silver) == {}
    assert silver.count() == 50


def test_quality_failures_detects_problems(spark):
    raw = generate_orders(spark, 50).withColumn("amount", raw_amount())
    assert "non_positive_amount" in quality_failures(raw)


def raw_amount():
    from pyspark.sql import functions as F
    return F.col("quantity") * F.col("unit_price")


def test_daily_sales_excludes_cancelled(spark):
    silver = clean_orders(generate_orders(spark, 200))
    gold = daily_sales(silver)
    expected = (
        silver.filter("status NOT IN ('CANCELLED', 'RETURNED')")
        .agg({"amount": "sum"}).collect()[0][0]
    )
    total = gold.agg({"revenue": "sum"}).collect()[0][0]
    assert abs(total - expected) < 1.0
