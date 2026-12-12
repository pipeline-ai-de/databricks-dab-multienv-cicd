# Databricks notebook source

# COMMAND ----------

# Data quality gate — fails the job (and so the CI smoke test) if silver breaks a rule.

import os
import sys

sys.path.append(os.path.abspath("../src"))
from retail.transforms import quality_failures, table_name

catalog = dbutils.widgets.get("catalog")
schema  = dbutils.widgets.get("schema")
env     = dbutils.widgets.get("env")

silver = spark.table(table_name(catalog, schema, "silver_orders"))
gold   = spark.table(table_name(catalog, schema, "gold_daily_sales"))

# COMMAND ----------

failures = quality_failures(silver)
if gold.count() == 0:
    failures["empty_gold"] = 1

if failures:
    raise AssertionError(f"[{env}] data quality checks failed: {failures}")

print(f"[{env}] all data quality checks passed ✅")
