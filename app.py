"""Portfólio analítico local, sem conexão com o Databricks."""

import streamlit as st
import altair as alt
from scripts.auditar import auditar

st.set_page_config(page_title="Lakehouse Cambial | 2025", layout="wide")
st.markdown(
    """<style>.block-container{max-width:1450px;padding-top:3rem}
[data-testid="stMetric"]{border-top:3px solid #129483;padding:12px 0}
[data-testid="stMetricValue"]{font-weight:650}</style>""",
    unsafe_allow_html=True,
)
dados = auditar()
st.sidebar.caption("PLENO   /   LAKEHOUSE")
tema = st.sidebar.radio("Explorar", ["Câmbio", "Auditoria"])
st.sidebar.divider()
meses = "Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez".split()


def br(x, n=0):
    return f"{x:,.{n}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def indicadores(*itens):
    for col, (nome, valor) in zip(st.columns(len(itens)), itens):
        col.metric(nome, valor)


def tabela(df, nome):
    st.dataframe(df, hide_index=True, width="stretch")
    st.download_button(
        "Baixar CSV",
        df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
        nome + ".csv",
        "text/csv",
    )


if tema == "Auditoria":
    st.title("Conferência das camadas")
    st.success(
        "Integridade dos quatro arquivos confirmada. Todos os grupos e medidas da Gold conferem com a Silver."
    )
    st.dataframe(
        [
            {
                "Tabela": k,
                "Camada": "Silver" if k == "cotacoes" else "Gold",
                "Linhas": len(v),
                "Registros representados": int(v.quantidade.sum())
                if "quantidade" in v
                else len(v),
            }
            for k, v in dados.items()
        ],
        hide_index=True,
        width="stretch",
    )
    st.caption(
        "Cada agregação representa o mesmo universo. Não some contagens de tabelas diferentes."
    )
    nome = st.selectbox("Inspecionar tabela", list(dados))
    tabela(dados[nome], nome)
    st.stop()

inicio, fim = st.sidebar.select_slider(
    "Período de 2025", options=meses, value=("Jan", "Dez")
)
st.sidebar.caption(
    "Recorte histórico • Unity Catalog\n\nOs filtros recalculam os indicadores sobre a Silver exportada. Abra Auditoria para consultar as Gold integrais."
)


def filtrar(df, col):
    return (
        df[df[col].dt.month.between(meses.index(inicio) + 1, meses.index(fim) + 1)]
        .sort_values(col)
        .copy()
    )


st.caption("BANCO CENTRAL DO BRASIL    /    SGS 1    •    2025")
st.title("Dólar de venda")
c = filtrar(dados["cotacoes"], "dia")
usd = st.sidebar.number_input("Compra diária em US$", min_value=1, value=10000)
media = c.valor.mean()
m = c.groupby(c.dia.dt.month).valor.mean()
indicadores(
    ("Média diária", "R$ " + br(media, 4)),
    ("Menor venda", br(c.valor.min(), 4)),
    ("Maior venda", br(c.valor.max(), 4)),
    ("Dias cotados", len(c)),
)
st.subheader("Evolução da cotação · R$ por US$ 1")
c["Média móvel"] = c.valor.rolling(5, min_periods=1).mean()
base = alt.Chart(c).encode(
    x=alt.X("dia:T", title=None, axis=alt.Axis(format="%d/%m")),
    tooltip=[
        alt.Tooltip("dia:T", format="%d/%m/%Y"),
        alt.Tooltip("valor:Q", format=".4f"),
        alt.Tooltip("Média móvel:Q", format=".4f"),
    ],
)
st.altair_chart(
    (
        base.mark_line(color="#7396bf", point=True).encode(
            y=alt.Y("valor:Q", scale=alt.Scale(zero=False), title=None)
        )
        + base.mark_line(color="#07927d", strokeWidth=3).encode(y="Média móvel:Q")
    ).properties(height=290),
    width="stretch",
)
st.caption(
    "Azul · venda diária     /     Verde · média das últimas cinco observações disponíveis no recorte."
)
a, b = st.columns(2)
a.subheader("Média por mês")
a.bar_chart(m.rename(index=lambda i: f"{i:02}").rename("R$"), color="#107d77")
b.subheader("Custo de compra no período")
b.metric(f"US$ {br(usd)} por dia cotado", "R$ " + br(usd * c.valor.sum(), 2))
b.write(
    f"Maior média em **{meses[m.idxmax() - 1]}** (R$ {br(m.max(), 4)}). Menor em **{meses[m.idxmin() - 1]}** (R$ {br(m.min(), 4)})."
)
b.caption("Simulação histórica sem tarifas, impostos ou spread adicional.")
tabela(c, "dolar")
