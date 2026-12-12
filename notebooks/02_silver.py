# Databricks notebook source

# COMMAND ----------

# Silver — apply the business rules from src/retail/transforms.py

import os
import sys

sys.path.append(os.path.abspath("../src"))
from retail.transforms import clean_orders, table_name

catalog = dbutils.widgets.get("catalog")
schema  = dbutils.widgets.get("schema")
env     = dbutils.widgets.get("env")

source = table_name(catalog, schema, "bronze_orders")
target = table_name(catalog, schema, "silver_orders")

# COMMAND ----------

bronze = spark.table(source)
silver = clean_orders(bronze)

silver.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(target)

kept = spark.table(target).count()
print(f"[{env}] silver kept {kept} of {bronze.count()} bronze rows")
