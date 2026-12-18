"""Gera a definição Lakeview a partir de consultas de leitura com recorte fixo."""

import json
from pathlib import Path

ARQ = Path(__file__).resolve().parents[1] / "dashboards/pleno.lvdash.json"


def montar():
    datasets, pages = [], []

    def pagina(nome, titulo, sub):
        grade = []
        pages.append(
            dict(
                name=nome,
                displayName=titulo,
                pageType="PAGE_TYPE_CANVAS",
                layoutVersion="GRID_V1",
                layout=grade,
            )
        )
        grade.append(
            dict(
                widget=dict(
                    name=nome + "-intro",
                    multilineTextboxSpec=dict(
                        lines=["# " + titulo + " · 2025\n", "\n", sub]
                    ),
                ),
                position=dict(x=0, y=0, width=12, height=3),
            )
        )
        return grade

    def grafico(grade, nome, titulo, consulta, eixo, medida, linha=False, data=False):
        datasets.append(dict(name=nome, displayName=titulo, queryLines=[consulta]))
        query = dict(
            datasetName=nome,
            fields=[dict(name=k, expression=f"`{k}`") for k in ("grupo", "valor")],
            disaggregated=True,
        )
        enc = dict(
            x=dict(
                fieldName="grupo",
                displayName=eixo,
                scale=dict(type="temporal" if data else "categorical"),
            ),
            y=dict(
                fieldName="valor", displayName=medida, scale=dict(type="quantitative")
            ),
        )
        spec = dict(
            version=3,
            widgetType="line" if linha else "bar",
            encodings=enc,
            frame=dict(showTitle=True, title=titulo),
        )
        widget = dict(
            name="viz-" + nome,
            queries=[dict(name="main_query", query=query)],
            spec=spec,
        )
        grade.append(
            dict(
                widget=widget,
                position=dict(x=0, y=3 + (len(grade) - 1) * 6, width=12, height=6),
            )
        )

    c = "pleno_cambio.gold.cambio_"
    g = pagina(
        "preco",
        "Preço do dólar",
        "SGS 1 • Venda em reais por dólar. Cada dia publicado tem o mesmo peso na média mensal.",
    )
    grafico(
        g,
        "mensal",
        "Cotação média por mês",
        f"SELECT mes grupo, media valor FROM {c}mensal WHERE year(mes)=2025 ORDER BY mes",
        "Mês",
        "R$ / US$",
        True,
        True,
    )
    grafico(
        g,
        "faixas",
        "Dias publicados por faixa de R$ 0,25",
        f"SELECT cast(piso_brl as string) grupo, quantidade valor FROM {c}por_faixa WHERE ano=2025 ORDER BY piso_brl",
        "Piso da faixa (R$)",
        "Dias",
    )
    g = pagina(
        "caixa",
        "Planejamento de caixa",
        "Cenário histórico de compra de US$ 10 mil por dia publicado. O desembolso varia com a cotação e a quantidade de dias.",
    )
    for col, titulo, un in [
        ("custo_brl", "Desembolso simulado", "R$"),
        ("quantidade", "Dias publicados", "Dias"),
    ]:
        grafico(
            g,
            col,
            titulo,
            f"SELECT concat('T',trimestre) grupo, {col} valor FROM {c}trimestral WHERE ano=2025 ORDER BY trimestre",
            "Trimestre",
            un,
        )
    g = pagina(
        "controle",
        "Reconciliação",
        "Cada barra representa o mesmo universo dentro da fonte. As quatro alturas devem coincidir. A auditoria local verifica também grupos e medidas.",
    )
    for nome, tabela, tempo, prefixo, grupos in [
        (
            "Câmbio",
            "pleno_cambio.silver.cotacoes",
            "dia",
            c,
            ["mensal", "trimestral", "por_faixa"],
        ),
    ]:
        q = [
            f"SELECT 'Silver' grupo, count(*) valor FROM {tabela} WHERE year({tempo})=2025"
        ]
        for grupo in grupos:
            filtro = "year(mes)" if grupo in ("mensal", "mes") else "ano"
            q.append(
                f"SELECT '{grupo}' grupo, sum(quantidade) valor FROM {prefixo}{grupo} WHERE {filtro}=2025"
            )
        grafico(
            g,
            "controle_" + tempo,
            nome + " · Silver e três Gold",
            " UNION ALL ".join(q),
            "Grão",
            "Registros",
        )
    return dict(datasets=datasets, pages=pages)


if __name__ == "__main__":
    ARQ.parent.mkdir(exist_ok=True)
    ARQ.write_text(
        json.dumps(montar(), ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
