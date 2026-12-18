-- Qual mês teve a maior média de venda?
SELECT mes, quantidade, round(media, 4) AS brl_por_usd, minimo, maximo
FROM pleno_cambio.gold.cambio_mensal
WHERE year(mes) = 2025
ORDER BY media DESC;

-- O limite superior de cada faixa é exclusivo.
SELECT piso_brl, piso_brl + 0.25 AS teto_exclusivo, quantidade,
       round(100 * quantidade / sum(quantidade) OVER (), 1) AS percentual
FROM pleno_cambio.gold.cambio_por_faixa
WHERE ano = 2025 ORDER BY piso_brl;

-- Desembolso para US$ 10 mil por dia com cotação.
SELECT trimestre, quantidade AS dias, round(media, 4) AS brl_por_usd,
       custo_brl, custo_brl - first_value(custo_brl) OVER (ORDER BY trimestre) AS diferenca_vs_t1
FROM pleno_cambio.gold.cambio_trimestral
WHERE ano = 2025 ORDER BY trimestre;

-- Os quatro totais devem coincidir.
SELECT 'Silver' AS camada, count(*) AS dias FROM pleno_cambio.silver.cotacoes WHERE year(dia)=2025
UNION ALL SELECT 'Mensal', sum(quantidade) FROM pleno_cambio.gold.cambio_mensal WHERE year(mes)=2025
UNION ALL SELECT 'Trimestral', sum(quantidade) FROM pleno_cambio.gold.cambio_trimestral WHERE ano=2025
UNION ALL SELECT 'Faixas', sum(quantidade) FROM pleno_cambio.gold.cambio_por_faixa WHERE ano=2025;

DESCRIBE HISTORY pleno_cambio.silver.cotacoes;
-- Para consultar uma versão retida, substitua N pelo número exibido no histórico.
-- SELECT count(*) FROM pleno_cambio.silver.cotacoes VERSION AS OF N;
