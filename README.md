# Lakehouse Cambial | Pleno 2025

Análise da venda diária do dólar em reais com a [série SGS 1 do Banco Central](https://dadosabertos.bcb.gov.br/dataset/1-taxa-de-cambio---livre---dolar-americano-venda---diario). Em quais meses o dólar custou mais em média e como a frequência das compras altera a necessidade de caixa?

O recorte de 2025 tem 252 dias publicados. Janeiro teve a maior média (R$ 6,0218) e novembro a menor (R$ 5,3409). Na simulação de US$ 10 mil por dia publicado, o terceiro trimestre exigiu mais caixa, apesar de o primeiro ter o maior preço médio.

## Execução local

Abra docs/index.html ou instale as dependências com Python 3.12.

```bash
python -m pip install -r requirements.txt
python -m scripts.auditar
python -m streamlit run app.py
```

## Databricks

O bundle lakehouse-cambial usa o catálogo pleno_cambio. A identidade do Job precisa criar catálogo, schemas, volumes e tabelas, e ter acesso ao SQL Warehouse. Conecte a CLI ao perfil lakehouse via OAuth. O fluxo é bronze → silver → gold.

```bash
databricks bundle validate -p lakehouse
databricks bundle deploy -p lakehouse
databricks bundle run -p lakehouse pipeline --params fonte=sgs1,ano=2025,extrair=sim,exportar=sim
python -m scripts.baixar
python -m scripts.relatorio
python -m unittest discover -s tests
node tests/relatorio.cjs
```

A Bronze reconcilia 12 listas mensais da API com a landing e o Auto Loader. A Silver mantém uma cotação por dia. A captura UTC é a versão porque o SGS não fornece data de revisão. A Gold reúne médias mensais, faixas de R$ 0,25 e custos trimestrais. A exportação atualiza o volume gold.portfolio antes do download. Para reaproveitar a landing use extrair=nao. A série pública dispensa chave.
