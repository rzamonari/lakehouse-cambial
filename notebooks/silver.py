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

# Recalcula os candidatos sobre todo o histórico para resolver revisões entre anos.
contrato = """dia DATE COMMENT 'Data de referência do SGS 1',
    valor DECIMAL(14,6) COMMENT 'Reais por dólar americano, venda'"""
origem = f"""SELECT try_to_timestamp(x.data,'dd/MM/yyyy')::DATE dia,
    try_cast(x.valor AS DECIMAL(14,6)) valor,
    timestampadd(MICROSECOND, cast(substr(element_at(split(arquivo,'/'),-1),15,6) AS INT),
        to_timestamp(left(element_at(split(arquivo,'/'),-1),14),'yyyyMMddHHmmss')) versao,
    arquivo FROM (SELECT arquivo, explode(from_json(string(bruto),
    'ARRAY<STRUCT<data:STRING,valor:STRING>>')) x FROM {bronze})"""
chave = "dia"
regras = {"cotacao_invalida":"valor IS NULL OR valor <= 0",
          "data_futura":"dia > current_date()"}
escopo = "true"
sql(f"""CREATE TABLE IF NOT EXISTS {silver} ({contrato},
    versao TIMESTAMP COMMENT 'Captura UTC do SGS',
    arquivo STRING COMMENT 'Caminho da evidência na landing')
    USING DELTA COMMENT 'Uma linha vigente por {chave} da fonte {fonte}'""")
sql(f"CREATE OR REPLACE TEMP VIEW candidatas AS {origem}")
regras["chave_invalida"] = f"{chave} IS NULL OR trim(string({chave})) = ''"
regras["sem_versao"] = "versao IS NULL"
checks = ", ".join(f"count_if({expr}) AS {nome}" for nome,expr in regras.items())
dq = sql(f"SELECT {checks} FROM candidatas").first().asDict()
dq["duplicadas_no_arquivo"] = sql(f"""SELECT count(*)-count(distinct arquivo,{chave})
    FROM candidatas""").first()[0]
print("Violações (qualquer ocorrência interrompe o Job)", dq)
if any(dq.values()):
    raise ValueError(dq)

sql(f"""CREATE OR REPLACE TEMP VIEW recentes AS SELECT * FROM candidatas
        QUALIFY row_number() OVER(PARTITION BY {chave} ORDER BY versao DESC, arquivo DESC)=1""")
sql(f"CREATE OR REPLACE TEMP VIEW origem AS SELECT * FROM recentes WHERE {escopo}")
total = sql("SELECT count(*) FROM candidatas").first()[0]
unicos = sql("SELECT count(*) FROM recentes").first()[0]
n = sql("SELECT count(*) FROM origem").first()[0]
print("Bronze", total, "revisões descartadas", total-unicos, "fora de escopo", unicos-n, "esperado", n)
if not n:
    raise ValueError("Origem vazia")
for tabela in ("origem", silver):
    if sql(f"SELECT count(*)-count(distinct {chave}) FROM {tabela}").first()[0]:
        raise ValueError(f"Chave repetida ou nula em {tabela}")

merge = f"""MERGE INTO {silver} t USING recentes s ON t.{chave}=s.{chave}
    
    WHEN MATCHED AND s.versao > t.versao THEN UPDATE SET *
    WHEN NOT MATCHED THEN INSERT *"""
for i in (1,2):
    resultado = sql(merge).first().asDict()
    print("MERGE", i, resultado)
    if i == 2 and resultado["num_affected_rows"] != 0:
        raise ValueError("Segundo MERGE alterou linhas")
if sql(f"SELECT count(*) FROM {silver}").first()[0] != n or sql(
        f"SELECT {chave},versao FROM origem EXCEPT SELECT {chave},versao FROM {silver}").count():
    raise ValueError("Divergência entre candidatos e Silver")
