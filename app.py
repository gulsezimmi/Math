import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from model import calc_newsvendor, simulate_scenarios

st.set_page_config(
    page_title="Sonder Stock — Калькулятор заказа",
    page_icon="🗞️",
    layout="wide",
)
# Временная попытка верификации для Google Search Console
st.markdown(
    '<meta name="google-site-verification" content="EewyhD2G35oLkOOrpu0sLf86Hpnx82RFYeYczYx6fVo" />',
    unsafe_allow_html=True,
)
st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600;700&family=IBM+Plex+Mono:wght@400;500&family=Inter:wght@400;500;600&display=swap');

        .stApp {
            background-color: #F3ECE0;
            color: #162430;
            font-family: 'Inter', sans-serif;
        }
        .block-container {
            max-width: 1080px;
            padding-top: 1.5rem;
            padding-bottom: 3rem;
        }
        section[data-testid="stSidebar"] {
            background-color: #E7DEC9;
            border-right: 1px dashed rgba(22, 36, 48, 0.35);
        }
        .hero-card {
            background: #12202B;
            color: #F3ECE0;
            padding: 28px 32px;
            border-radius: 18px;
            margin-bottom: 20px;
        }
        .hero-kicker {
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.75rem;
            letter-spacing: 0.16em;
            text-transform: uppercase;
            color: #C9B99A;
            margin-bottom: 8px;
        }
        .hero-title {
            font-family: 'Cormorant Garamond', Georgia, serif;
            font-size: 2.5rem;
            line-height: 1.05;
            margin: 0 0 8px 0;
            font-weight: 700;
        }
        .hero-sub {
            color: #DDD3BE;
            font-size: 0.95rem;
            margin: 0;
        }
        [data-testid="stMetric"] {
            background-color: #FBF7EE;
            border: 1px solid rgba(22, 36, 48, 0.16);
            border-radius: 12px;
            padding: 14px 16px;
        }
        [data-testid="stMetricLabel"] {
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #5C6770;
        }
        [data-testid="stMetricValue"] {
            font-family: 'Cormorant Garamond', Georgia, serif;
            font-size: 2rem;
            color: #12202B;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero-card">
        <div class="hero-kicker">Newsvendor · Monte Carlo · Inventory Ledger</div>
        <div class="hero-title">What stock should we keep today?</div>
        <div class="hero-sub">Калькулятор оптимального заказа, остатков и списаний для малого бизнеса</div>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("### Параметры товара")
    price = st.number_input("Цена продажи", min_value=1.0, value=1000.0, step=50.0)
    cost = st.number_input("Цена закупки", min_value=0.0, value=600.0, step=50.0)
    salvage = st.number_input("Цена списания / уценки", min_value=0.0, value=200.0, step=50.0)
    stock = st.number_input("Уже есть на остатке", min_value=0.0, value=0.0, step=5.0)

    st.divider()
    st.markdown("### Спрос")
    mean_d = st.slider("Средний спрос за период", 10, 500, 120, step=5)
    std_d = st.slider("Разброс спроса (σ)", 1, 200, 30, step=5)

metrics = calc_newsvendor(price, cost, salvage, mean_d, std_d, stock)

order_qty = st.slider(
    "Объём заказа для проверки сценариев",
    min_value=0.0,
    max_value=float(max(mean_d * 2.5, 50)),
    value=float(round(metrics["optimal_order"], 1)),
    step=1.0,
)
sim = simulate_scenarios(order_qty + stock, price, cost, salvage, mean_d, std_d)

c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "Оптимальный дозаказ",
    f"{metrics['optimal_order']:.0f} шт.",
    help="Рекомендуемый объём закупки с учётом текущего остатка и критического отношения Newsvendor.",
)
c2.metric(
    "Ожидаемая прибыль",
    f"{sim['mean_profit']:.0f}",
    help="Средняя прибыль по результатам симуляции Монте-Карло.",
)
c3.metric(
    "Средний остаток",
    f"{sim['mean_leftover']:.1f} шт.",
    help="Среднее число непроданных единиц, уходящих в уценку или списание.",
)
c4.metric(
    "Точка безубыточности",
    "∞" if np.isinf(metrics["break_even_units"]) else f"{metrics['break_even_units']:.1f} шт.",
    help="Теоретический минимум продаж без учёта непроданных остатков (cost / (price - salvage)). Реальный риск смотрите в таблице P10/P50/P90.",
)

grid_q = np.linspace(0, max(mean_d * 2.2, 60), 60)
expected_profits = [
    simulate_scenarios(q, price, cost, salvage, mean_d, std_d, n_sim=800)["mean_profit"]
    for q in grid_q
]

fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=grid_q,
        y=expected_profits,
        mode="lines",
        name="Ожидаемая прибыль",
        line=dict(width=3, color="#12202B"),
    )
)
fig.add_vline(
    x=metrics["optimal_total_stock"],
    line_dash="dash",
    line_color="#9C6B30",
    annotation_text="Оптимум",
)
fig.update_layout(
    paper_bgcolor="#FBF7EE",
    plot_bgcolor="#FBF7EE",
    font=dict(color="#162430"),
    xaxis_title="Итоговый запас (шт.)",
    yaxis_title="Средняя прибыль",
    height=390,
    margin=dict(l=20, r=20, t=30, b=20),
)
st.plotly_chart(fig, use_container_width=True)

st.markdown("### Сценарии прибыли и выгрузка")
st.caption(
    "P10 — пессимистичный сценарий (10% худших симуляций), P50 — медиана, P90 — оптимистичный. "
    "CSV удобно сохранить для отчёта или таблицы в Excel."
)

df_summary = pd.DataFrame(
    {
        "Сценарий": ["Пессимистичный (P10)", "Базовый (P50)", "Оптимистичный (P90)"],
        "Прибыль": [sim["p10_profit"], sim["p50_profit"], sim["p90_profit"]],
    }
)
st.dataframe(df_summary, use_container_width=True)
st.download_button(
    "Скачать сценарии (CSV)",
    data=df_summary.to_csv(index=False).encode("utf-8-sig"),
    file_name="scenarios.csv",
    mime="text/csv",
)
