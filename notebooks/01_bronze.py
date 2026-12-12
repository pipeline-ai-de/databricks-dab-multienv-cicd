# Databricks notebook source

# COMMAND ----------

# Bronze — land raw orders. Catalog/schema/env come from job parameters, set per bundle target.

import os
import sys

sys.path.append(os.path.abspath("../src"))
from retail.transforms import generate_orders, table_name

catalog   = dbutils.widgets.get("catalog")
schema    = dbutils.widgets.get("schema")
env       = dbutils.widgets.get("env")
row_count = int(dbutils.widgets.get("row_count"))

target = table_name(catalog, schema, "bronze_orders")
print(f"[{env}] writing {row_count} rows to {target}")

# COMMAND ----------

from pyspark.sql import functions as F

(
    generate_orders(spark, row_count)
    .withColumn("ingested_at", F.current_timestamp())
    .withColumn("env", F.lit(env))
    .write.mode("overwrite").option("overwriteSchema", "true")
    .saveAsTable(target)
)

print(f"Bronze rows: {spark.table(target).count()}")
