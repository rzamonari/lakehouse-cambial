# Validação do Lakehouse Cambial

## Reconciliação da carga de 2025

| Controle | Resultado | Como conferir |
|---|---:|---|
| Fatias da API | 12 | Uma lista por mês, de janeiro a dezembro |
| Registros na landing e na Bronze | 252 | Comprimento de cada lista e SHA-256 dos bytes |
| Datas distintas na Silver | 252 | Uma cotação vigente por dia publicado |
| Segundo MERGE na execução de referência | 0 linhas alteradas | Métricas de inserção, atualização e exclusão no log da Silver |
| Gold mensal | 12 grupos | 252 dias |
| Gold trimestral | 4 grupos | 252 dias |
| Gold por faixa | 4 grupos | 252 dias |

A série SGS 1 não oferece um total independente na resposta. A conferência detecta diferenças de persistência entre a lista recebida, o arquivo e a Bronze. Não detecta omissões do provedor. Feriados e fins de semana não recebem valores artificiais. Os controles da ingestão e do MERGE são resultados da carga original. Uma consulta posterior à API pode refletir revisões.

O [script de auditoria](../scripts/auditar.py) confere quatro hashes SHA-256 e recalcula os grupos e medidas das três Gold a partir da Silver exportada. O teste de redistribuição de contagens comprova que um erro entre meses pode ser detectado mesmo quando o total do ano permanece igual. Uma cópia local não substitui a execução do Auto Loader ou a inspeção do histórico Delta.

## Qualidade e recuperação

A coleta rejeita respostas vazias, formatos inválidos, datas repetidas ou fora do mês e valores não positivos ou não finitos. A Silver registra as violações antes do MERGE e interrompe o Job se alguma regra falhar.

| Regra na Silver | Violações na carga de referência |
|---|---:|
| Cotação nula ou não positiva | 0 |
| Data futura | 0 |
| Chave ausente | 0 |
| Versão de captura ausente | 0 |
| Data duplicada no mesmo arquivo | 0 |

A data pode reaparecer em outro arquivo por revisão. A captura UTC mais recente prevalece. A API não fornece a versão de cada registro, portanto uma alteração pode atualizar a versão de todos os dias do mês. A ausência em uma resposta posterior não exclui uma cotação anterior. Não remova o checkpoint isoladamente. Corrija a causa da falha, preserve a landing e reexecute o Job.

## Simulação de compras

O desembolso corresponde à soma das cotações de venda multiplicada pelos dólares comprados por dia. Com US$ 10.000 em cada uma das 252 datas, o total foi R$ 14.075.460,00. O preço médio anual dá o mesmo peso a cada observação diária. A simulação não inclui tributos, tarifas, spread adicional ou outros custos de execução.

## Teste temporal

A avaliação usa as 64 datas publicadas de outubro a dezembro de 2025. Antes de calcular as médias móveis, a série é deslocada em uma observação. Assim, a estimativa de cada dia usa somente dados anteriores. O primeiro dia de outubro pode usar setembro.

| Histórico disponível | MAE (R$/US$) | RMSE (R$/US$) |
|---|---:|---:|
| Última cotação | 0,02363 | 0,03149 |
| Últimos 5 dias publicados | 0,03765 | 0,04843 |
| Últimos 20 dias publicados | 0,05482 | 0,07235 |

MAE é o erro absoluto médio. RMSE é a raiz da média dos erros ao quadrado. O cálculo para US$ 10 mil usa o MAE antes do arredondamento. Os R$ 236,34 medem o desvio médio do orçamento por compra, sem indicar ganho financeiro. O teste considera um trimestre e uma série sujeita a revisões. Não permite generalizar o resultado para outros períodos.
