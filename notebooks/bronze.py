# Databricks notebook source
dbutils.widgets.text("fonte", "sgs1")
dbutils.widgets.text("ano", "2025")
fonte = dbutils.widgets.get("fonte")
ano = int(dbutils.widgets.get("ano"))
if fonte != "sgs1":
    raise ValueError(fonte)
cat = "pleno_cambio"
bronze = f"{cat}.bronze.{fonte}_raw"
silver = f"{cat}.silver.cotacoes"
sql = spark.sql
sql("SET TIME ZONE 'UTC'")

from coleta import executar
from pyspark.sql import functions as F

dbutils.widgets.dropdown("extrair", "sim", ["sim", "nao"])
sql(f"CREATE CATALOG IF NOT EXISTS {cat}")
for camada in ("bronze", "silver", "gold"):
    sql(f"CREATE SCHEMA IF NOT EXISTS {cat}.{camada}")
for volume in ("landing", "checkpoints"):
    sql(f"CREATE VOLUME IF NOT EXISTS {cat}.bronze.{volume}")

base = f"/Volumes/{cat}/bronze"
raiz = f"{base}/landing/{fonte}"
esperado = executar(raiz, fonte, ano, dbutils.widgets.get("extrair") == "sim")
ckpt = f"{base}/checkpoints/{fonte}/{ano}"
fluxo = (spark.readStream.format("cloudFiles")
         .option("cloudFiles.format", "binaryFile")
         .option("cloudFiles.partitionColumns", "")
         .load(f"{raiz}/ano={ano}")
         .select(F.regexp_replace("path", "^dbfs:", "").alias("arquivo"),
                 F.lit(ano).alias("ano"), F.current_timestamp().alias("ingerido_em"),
                 F.col("content").alias("bruto")))
(fluxo.writeStream.format("delta").option("checkpointLocation", ckpt)
 .trigger(availableNow=True).toTable(bronze).awaitTermination())

array = "string(bruto)"
linhas = sql(f"""SELECT arquivo, json_array_length({array}) qtd, sha2(bruto,256) sha
                 FROM {bronze} WHERE ano={ano}""").collect()
if len(linhas) != len(esperado) or {r.arquivo:(r.qtd,r.sha) for r in linhas} != esperado:
    raise ValueError("Divergência landing/Bronze em arquivo, quantidade ou SHA-256")
print("Landing = Bronze", len(linhas), "arquivos", sum(r.qtd for r in linhas), "registros")
