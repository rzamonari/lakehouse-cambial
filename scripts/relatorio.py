"""Relatório independente de rede, derivado exclusivamente do snapshot auditado."""

import json
from pathlib import Path
from scripts.auditar import auditar, ROOT

PAGINA = ROOT.parent / "docs/index.html"


def avaliar(cotacoes):
    serie = cotacoes.sort_values("dia").set_index("dia").valor
    anteriores = serie.shift(1)
    teste = serie.loc["2025-10":"2025-12"]
    resultados = []
    for janela in (1, 5, 20):
        estimado = anteriores.rolling(janela).mean().reindex(teste.index)
        if estimado.isna().any() or teste.empty:
            raise ValueError("Histórico insuficiente")
        erro = estimado - teste
        resultados.append(
            [janela, len(teste), erro.abs().mean(), (erro**2).mean() ** 0.5]
        )
    return resultados


def render():
    d = auditar()
    mensal = d["cambio_mensal"].sort_values("mes")
    if mensal.mes.dt.month.tolist() != list(range(1, 13)):
        raise ValueError("Faltam meses")
    linhas = [
        [int(x.quantidade), float(x.media), float(x.minimo), float(x.maximo)]
        for x in mensal.itertuples()
    ]
    dados = dict(
        m=linhas,
        diario=[
            [r.dia.strftime("%d/%m"), round(float(r.valor), 4)]
            for r in d["cotacoes"].sort_values("dia").itertuples()
        ],
        trimestres=[
            [int(r.quantidade), round(float(r.media), 6), float(r.custo_brl)]
            for r in d["cambio_trimestral"].sort_values("trimestre").itertuples()
        ],
        faixas=[
            [float(r.piso_brl), int(r.quantidade)]
            for r in d["cambio_por_faixa"].sort_values("piso_brl").itertuples()
        ],
        teste=avaliar(d["cotacoes"]),
        data=json.loads((ROOT / "manifest.json").read_text())["auditado_utc"][:10],
        tabelas=[
            [k, len(v), int(v.quantidade.sum()) if "quantidade" in v else len(v)]
            for k, v in d.items()
        ],
    )
    return (
        Path(__file__)
        .with_name("relatorio.html")
        .read_text(encoding="utf8")
        .replace("__DADOS__", json.dumps(dados, allow_nan=False, default=float))
    )


if __name__ == "__main__":
    PAGINA.parent.mkdir(exist_ok=True)
    PAGINA.write_text(render(), encoding="utf8")
