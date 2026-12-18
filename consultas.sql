-- Databricks SQL. O mês com maior média de venda é o primeiro.
SELECT mes, quantidade, round(media,4) AS brl_por_usd, minimo, maximo
FROM pleno_cambio.gold.cambio_mensal WHERE year(mes)=2025 ORDER BY media DESC;

SELECT piso_brl, piso_brl+0.25 AS teto_exclusivo, quantidade
FROM pleno_cambio.gold.cambio_por_faixa WHERE ano=2025 ORDER BY piso_brl;

DESCRIBE HISTORY pleno_cambio.silver.cotacoes;
-- Escolha uma versão ainda retida observada no histórico.
SELECT count(*) FROM pleno_cambio.silver.cotacoes VERSION AS OF 0;
