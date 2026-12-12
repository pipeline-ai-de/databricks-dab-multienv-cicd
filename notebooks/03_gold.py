# Databricks notebook source

# COMMAND ----------

# Gold — reporting table for BI

import os
import sys

sys.path.append(os.path.abspath("../src"))
from retail.transforms import daily_sales, table_name

catalog = dbutils.widgets.get("catalog")
schema  = dbutils.widgets.get("schema")
env     = dbutils.widgets.get("env")

source = table_name(catalog, schema, "silver_orders")
target = table_name(catalog, schema, "gold_daily_sales")

# COMMAND ----------

daily_sales(spark.table(source)).write.mode("overwrite").saveAsTable(target)

spark.sql(f"COMMENT ON TABLE {target} IS 'Daily revenue by country ({env}). Managed by Asset Bundles.'")
display(spark.table(target).orderBy("order_date", "country").limit(20))
