import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from model import calc_newsvendor, simulate_scenarios

st.set_page_config(
    page_title="Калькулятор заказа",
    page_icon="📊",
    layout="wide",
)

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
        }
        [data-testid="stMetric"] {
            background-color: rgba(255, 255, 255, 0.04);
            border: 1px solid rgba(148, 163, 184, 0.25);
            padding: 16px 18px;
            border-radius: 14px;
        }
        h1 {
            letter-spacing: -0.02em;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Калькулятор заказа и списаний")
st.caption("Модель Newsvendor + симуляция Монте-Карло для оценки оптимального запаса")

with st.sidebar:
    st.header("Параметры товара")
    price = st.number_input("Цена продажи", min_value=1.0, value=1000.0, step=50.0)
    cost = st.number_input("Цена закупки", min_value=0.0, value=600.0, step=50.0)
    salvage = st.number_input("Цена списания / уценки", min_value=0.0, value=200.0, step=50.0)
    stock = st.number_input("Уже есть на остатке", min_value=0.0, value=0.0, step=5.0)

    st.divider()
    st.header("Спрос")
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
c1.metric("Оптимальный дозаказ", f"{metrics['optimal_order']:.0f} шт.")
c2.metric("Ожидаемая прибыль", f"{sim['mean_profit']:.0f}")
c3.metric("Средний остаток / списание", f"{sim['mean_leftover']:.1f} шт.")
c4.metric(
    "Точка безубыточности",
    "∞" if np.isinf(metrics["break_even_units"]) else f"{metrics['break_even_units']:.1f} шт.",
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
        line=dict(width=3, color="#38BDF8"),
    )
)
fig.add_vline(
    x=metrics["optimal_total_stock"],
    line_dash="dash",
    line_color="#F59E0B",
    annotation_text="Оптимум",
)
fig.update_layout(
    xaxis_title="Итоговый запас (шт.)",
    yaxis_title="Средняя прибыль",
    height=400,
    margin=dict(l=20, r=20, t=30, b=20),
)
st.plotly_chart(fig, use_container_width=True)

df_summary = pd.DataFrame(
    {
        "Сценарий": ["Пессимистичный (P10)", "Базовый (P50)", "Оптимистичный (P90)"],
        "Прибыль": [sim["p10_profit"], sim["p50_profit"], sim["p90_profit"]],
    }
)
st.dataframe(df_summary, use_container_width=True)
st.download_button(
    "Скачать сценарии (CSV)",
    data=df_summary.to_csv(index=False).encode("utf-8"),
    file_name="scenarios.csv",
    mime="text/csv",
)
