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

modelos = [
    ("cambio_trimestral", "Quanto custaria comprar US$ 10 mil por dia publicado no trimestre?",
     "year(dia) ano, quarter(dia) trimestre", "avg(valor) media, sum(valor)*10000 custo_brl"),
    ("cambio_mensal", "Em quais meses o dólar custou mais em média?",
     "trunc(dia,'MM') mes", "avg(valor) media, min(valor) minimo, max(valor) maximo"),
    ("cambio_por_faixa", "Quantos dias ficaram em cada faixa de R$ 0,25?",
     "year(dia) ano, floor(valor*4)/4 piso_brl", "avg(valor) media")]
n = sql(f"SELECT count(*) FROM {silver}").first()[0]
for nome, pergunta, dimensoes, medidas in modelos:
    tabela = f"{cat}.gold.{nome}"
    sql(f"""CREATE OR REPLACE TABLE {tabela} USING DELTA COMMENT '{pergunta}'
            AS SELECT {dimensoes}, count(*) quantidade, {medidas}
            FROM {silver} GROUP BY ALL""")
    soma = sql(f"SELECT sum(quantidade) FROM {tabela}").first()[0]
    print(tabela, soma, "Silver", n)
    if soma != n:
        raise ValueError(pergunta)

# Exportação explícita para o portfólio, separada do checkpoint e da landing.
dbutils.widgets.dropdown("exportar", "nao", ["nao", "sim"])
if dbutils.widgets.get("exportar") == "sim":
    sql(f"CREATE VOLUME IF NOT EXISTS {cat}.gold.portfolio")
    data = "dia"
    for tabela in [silver] + [f"{cat}.gold.{m[0]}" for m in modelos]:
        df = spark.table(tabela)
        filtro = f"year({data})" if tabela == silver else ("ano" if "ano" in df.columns else "year(mes)")
        destino = f"/Volumes/{cat}/gold/portfolio/{ano}/{tabela.split('.')[-1]}"
        (df.where(f"{filtro} = {ano}").drop("arquivo").coalesce(1)
         .write.mode("overwrite").parquet(destino))
