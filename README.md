# Lakehouse Cambial

**Quando o dólar ficou mais caro e em qual trimestre uma empresa precisaria de mais caixa para comprá-lo todos os dias?** A análise usa a cotação diária de venda do dólar americano publicada pelo Banco Central do Brasil e simula a compra de US$ 10 mil em cada dia com cotação em 2025.

[Gráficos](#resultados-e-gráficos) · [Mapa de evidências](#mapa-de-evidências) · [Validação](docs/VALIDACAO.md) · [Consultas SQL](consultas.sql) · [Como reproduzir](#como-reproduzir)

| Dias com cotação | Média anual | Mínima diária | Máxima diária |
|---:|---:|---:|---:|
| **252** | **R$ 5,5855** | **R$ 5,2729** | **R$ 6,2086** |

## Resultados e gráficos

### 1. Evolução do dólar de venda

Janeiro teve a maior média mensal, **R$ 6,0218**, e novembro a menor, **R$ 5,3409**. Em 107 dos 252 dias publicados, a cotação ficou entre R$ 5,25 e menos de R$ 5,50.

[![Cotação diária de venda em 2025 e distribuição por faixas de preço](docs/images/cotacoes.png)](docs/images/cotacoes.png)

### 2. Planejamento de caixa

O primeiro trimestre teve a maior cotação média. O terceiro exigiu **R$ 26.424,00 a mais** porque teve cinco dias adicionais de compra. Para dimensionar o caixa, a quantidade de compras importa tanto quanto o preço por dólar.

[![Simulação trimestral de compras de US$ 10 mil por dia com cotação](docs/images/caixa.png)](docs/images/caixa.png)

| Trimestre | Dias de compra | Preço médio por US$ 1 | Desembolso simulado |
|---|---:|---:|---:|
| 1º | 61 | R$ 5,8522 | R$ 3.569.813,00 |
| 2º | 61 | R$ 5,6661 | R$ 3.456.297,00 |
| 3º | 66 | R$ 5,4488 | R$ 3.596.237,00 |
| 4º | 64 | R$ 5,3955 | R$ 3.453.113,00 |
| **Ano** | **252** | **R$ 5,5855** | **R$ 14.075.460,00** |

O cálculo usa as cotações diárias antes de arredondar as médias. Não inclui tarifas, tributos ou spread adicional.

### 3. Qual estimativa errou menos?

No último trimestre de 2025, a última cotação disponível teve o menor erro absoluto médio entre os três métodos avaliados. Para uma compra de US$ 10 mil, o erro médio foi de **R$ 236,34**. Esse resultado descreve o período de teste e não garante desempenho futuro.

[![Comparação do erro absoluto médio e do RMSE em 64 dias de teste](docs/images/estimativas.png)](docs/images/estimativas.png)

As três imagens são capturas do [relatório interativo](docs/index.html). Clique em cada uma para ampliá-la. Para alterar os filtros e o valor da compra, baixe o arquivo HTML e abra-o no navegador. Ele funciona offline.

## Mapa de evidências

| # | Requisito | Onde conferir |
|---:|---|---|
| 1 | Catálogo, schemas e volumes | [Provisionamento no Unity Catalog](notebooks/bronze.py) |
| 2 | Extração e conferência da landing | [Cliente SGS e validação das 12 fatias](notebooks/coleta.py) |
| 3 | Bronze parametrizada e incremental | [Auto Loader e checkpoints](notebooks/bronze.py) · [Parâmetros](databricks.yml) |
| 4 | Contrato, comentários e MERGE | [Silver](notebooks/silver.py) · [Teste de idempotência](docs/VALIDACAO.md) |
| 5 | Qualidade dos dados | [Cinco regras e contagens](docs/VALIDACAO.md) · [Testes de coleta](tests/test_coleta.py) |
| 6 | Gold orientada ao consumo | [Três tabelas analíticas](notebooks/gold.py) · [Auditoria por grupo](scripts/auditar.py) |
| 7 | Versionamento e testes | [Histórico da main](https://github.com/rzamonari/lakehouse-cambial/commits/main/) · [GitHub Actions](.github/workflows/qualidade.yml) |
| 8 | Orquestração | [Job serverless e dashboard no bundle](databricks.yml) |
| 9 | Grão, chave e versão | [Decisões de engenharia](#decisões-de-engenharia) |
| 10 | Acesso | [API pública sem chave](notebooks/coleta.py) · [Autenticação da CLI](#como-reproduzir) |

## Arquitetura e camadas

```mermaid
flowchart LR
    A["Banco Central<br/>SGS 1"] --> B["Landing<br/>JSON mensal"]
    B -->|Auto Loader| C["Bronze<br/>Arquivo bruto"]
    C -->|Explode e MERGE| D["Silver<br/>Uma cotação por dia"]
    D --> E["Gold<br/>Mês, trimestre e faixa"]
    E --> F["Dashboard Databricks"]
    D --> G["Parquet e auditoria"]
    E --> G
    G --> H["Relatório HTML e Streamlit"]
```

| Camada | Objeto em `pleno_cambio` | Carga de referência |
|---|---|---|
| Landing | `bronze.landing` | 12 arquivos JSON |
| Bronze | `bronze.sgs1_raw` | 12 arquivos com 252 registros |
| Silver | `silver.cotacoes` | 252 datas distintas |
| Gold | `gold.cambio_mensal` | 12 meses · 252 dias |
| Gold | `gold.cambio_trimestral` | 4 trimestres · 252 dias |
| Gold | `gold.cambio_por_faixa` | 4 faixas · 252 dias |

## Decisões de engenharia

- **Extração.** Cada chamada solicita um mês completo. O SGS retorna uma lista sem total independente. A coleta confere o conteúdo recebido com o arquivo relido. A Bronze compara caminho, quantidade e hash dos bytes.
- **Incrementalidade.** Uma mudança na lista gera um novo arquivo. O Auto Loader processa os arquivos ainda não registrados no checkpoint de fonte e ano, em `bronze.checkpoints`. A Silver relê o histórico para resolver revisões.
- **Chave e versão.** O grão da Silver é uma cotação por `dia`. A API não fornece um campo de revisão por registro. O instante UTC da captura ordena as versões. O MERGE aceita somente capturas mais recentes e verifica se a segunda execução altera zero linhas.
- **Escopo.** Entram apenas as datas publicadas, sem preencher feriados ou fins de semana. Valores inválidos e chaves inconsistentes interrompem o Job. A média anual pondera igualmente cada dia publicado.
- **Consumo.** A Gold usa Delta e SQL. Cada tabela representa o mesmo universo em um grão diferente. A [auditoria](scripts/auditar.py) recalcula as medidas a partir da Silver e confere os hashes do [manifesto](snapshot/manifest.json).

## Como reproduzir

### Localmente

Use Python 3.12. Para executar o teste do relatório, use também Node.js 22.

```bash
git clone https://github.com/rzamonari/lakehouse-cambial.git
cd lakehouse-cambial
python -m pip install -r requirements.txt
python -m scripts.auditar
python -m unittest discover -s tests -v
node tests/relatorio.cjs
python -m streamlit run app.py --server.address localhost
```

No Windows, [Visualizar.cmd](Visualizar.cmd) inicia o Streamlit após a instalação. Para gerar novamente as três telas do README, execute os comandos abaixo com Chrome ou Chromium instalado. Se necessário, indique o executável na variável `CHROME_BIN`.

```bash
python -m scripts.relatorio
python -m scripts.capturar
```

### Databricks Free Edition

1. Em **Workspace → Create → Git folder**, clone o repositório e selecione a branch `main`. Use uma identidade com acesso ao compute serverless e privilégios no Unity Catalog para criar ou utilizar o catálogo, schemas, volumes e tabelas.

2. Autentique a CLI pelo navegador e valide o bundle. O warehouse padrão é `Serverless Starter Warehouse`. Para escolher outro, defina `BUNDLE_VAR_warehouse_id` com o ID desejado.

   ```bash
   databricks auth login --host https://SEU-WORKSPACE --profile lakehouse
   databricks bundle validate -p lakehouse
   databricks bundle deploy -p lakehouse
   databricks bundle summary -p lakehouse
   ```

3. Execute o Job pela CLI ou em **Jobs & Pipelines → lakehouse-cambial → Run now**. O fluxo executa Bronze, Silver e Gold em sequência, com uma execução por vez.

   ```bash
   databricks bundle run -p lakehouse pipeline --params fonte=sgs1,ano=2025,extrair=sim,exportar=nao
   ```

4. Para reaproveitar a landing completa e renovar a exportação no volume `gold.portfolio`, use a sequência abaixo. A exportação substitui os diretórios anuais dedicados. Após baixar os dados, confira se os resultados documentados continuam válidos.

   ```bash
   databricks bundle run -p lakehouse pipeline --params fonte=sgs1,ano=2025,extrair=nao,exportar=sim
   python -m scripts.baixar
   python -m scripts.auditar
   python -m scripts.relatorio
   python -m scripts.capturar
   ```

O ano parametriza a ingestão. A Silver e a Gold acumulam os anos disponíveis. O relatório, o snapshot e o dashboard usam 2025. O [painel nativo](dashboards/pleno.lvdash.json) inclui preço, planejamento de caixa e reconciliação. A página de reconciliação exige leitura da Silver. A análise temporal está no relatório HTML.

## Estrutura do repositório

```text
lakehouse-cambial/
├── databricks.yml             # Job e dashboard
├── notebooks/                 # Coleta, Bronze, Silver e Gold
├── dashboards/                # Definição do painel Databricks
├── docs/
│   ├── images/                # Capturas PNG do relatório
│   ├── index.html             # Relatório independente de servidor
│   └── VALIDACAO.md           # Controles e teste temporal
├── snapshot/                  # Quatro Parquet e manifesto SHA-256
├── scripts/                   # Auditoria, download e geração das telas
├── tests/                     # Python e JavaScript
├── .github/workflows/         # Integração contínua
├── consultas.sql              # Análises e histórico Delta
├── app.py                     # Dashboard Streamlit
├── Visualizar.cmd             # Inicializador Windows
└── requirements.txt           # Dependências locais
```

## Fontes e atribuição

- [Banco Central do Brasil — Taxa de câmbio livre, dólar americano, venda diária](https://dadosabertos.bcb.gov.br/dataset/1-taxa-de-cambio---livre---dolar-americano-venda---diario).
- [Sistema Gerenciador de Séries Temporais — consulta da série 1 em JSON, janeiro de 2025](https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados?formato=json&dataInicial=01/01/2025&dataFinal=31/01/2025).

## Autor

[Ricardo Zamonari](https://github.com/rzamonari)
