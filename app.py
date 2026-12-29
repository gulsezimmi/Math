import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from model import calc_newsvendor, simulate_scenarios

st.set_page_config(
    page_title="Sonder Stock · Advisory Inventory Model",
    page_icon="◆",
    layout="wide",
)

PRESETS = {
    "Базовый ритейл": {
        "price": 1000.0,
        "cost": 600.0,
        "salvage": 200.0,
        "stock": 0.0,
        "mean_d": 120,
        "std_d": 30,
    },
    "Скоропорт / фрукты": {
        "price": 900.0,
        "cost": 550.0,
        "salvage": 100.0,
        "stock": 15.0,
        "mean_d": 160,
        "std_d": 45,
    },
    "Сезон / обувь": {
        "price": 18000.0,
        "cost": 9500.0,
        "salvage": 5500.0,
        "stock": 4.0,
        "mean_d": 45,
        "std_d": 16,
    },
}

DEFAULT_SKU_ROWS = [
    {"SKU": "Фрукты / скоропорт", "Цена": 900.0, "Закупка": 550.0, "Уценка": 100.0, "Остаток": 15.0, "Спрос": 160.0, "Сигма": 45.0},
    {"SKU": "Обувь / сезон", "Цена": 18000.0, "Закупка": 9500.0, "Уценка": 5500.0, "Остаток": 4.0, "Спрос": 45.0, "Сигма": 16.0},
    {"SKU": "Базовый товар", "Цена": 1000.0, "Закупка": 600.0, "Уценка": 200.0, "Остаток": 0.0, "Спрос": 120.0, "Сигма": 30.0},
]

if "price" not in st.session_state:
    st.session_state.update(PRESETS["Базовый ритейл"])
    st.session_state.active_preset = "Базовый ритейл"

if "sku_df" not in st.session_state:
    st.session_state.sku_df = pd.DataFrame(DEFAULT_SKU_ROWS)


def apply_preset(name: str) -> None:
    st.session_state.update(PRESETS[name])
    st.session_state.active_preset = name


def extract_profit_samples(sim_result, total_q, price, cost, salvage, mean_d, std_d, n_sim=2000):
    if isinstance(sim_result, dict) and isinstance(sim_result.get("profits"), (list, np.ndarray)):
        profits = np.asarray(sim_result["profits"], dtype=float)
        leftovers = np.asarray(sim_result.get("leftovers", np.maximum(total_q - np.random.normal(mean_d, std_d, len(profits)), 0)), dtype=float)
        shortages = np.asarray(sim_result.get("shortages", np.maximum(np.random.normal(mean_d, std_d, len(profits)) - total_q, 0)), dtype=float)
        return profits, leftovers, shortages

    rng = np.random.default_rng(42)
    demands = np.maximum(rng.normal(mean_d, max(std_d, 1e-6), n_sim), 0.0)
    sold = np.minimum(total_q, demands)
    leftover = np.maximum(total_q - demands, 0.0)
    shortage = np.maximum(demands - total_q, 0.0)
    profits = sold * price + leftover * salvage - total_q * cost
    return profits, leftover, shortage


st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500&display=swap');

        .stApp,
        [data-testid="stAppViewContainer"] {
            background-color: #F4F5F7 !important;
            color: #111827 !important;
            font-family: 'Inter', -apple-system, sans-serif;
        }
        header[data-testid="stHeader"] {
            background-color: #F4F5F7 !important;
            border-bottom: 1px solid #E2E8F0;
        }
        .block-container {
            max-width: 1180px;
            padding-top: 1.25rem;
            padding-bottom: 3rem;
        }

        /* Сайдбар */
        section[data-testid="stSidebar"] {
            background-color: #0F1C2E !important;
            border-right: 1px solid #1E324D;
        }
        section[data-testid="stSidebar"] .block-container {
            padding-left: 1.1rem !important;
            padding-right: 1.1rem !important;
        }
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] span {
            color: #E2E8F0 !important;
        }
        section[data-testid="stSidebar"] div[data-baseweb="input"],
        section[data-testid="stSidebar"] div[data-baseweb="base-input"] {
            background-color: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 8px !important;
        }
        section[data-testid="stSidebar"] input {
            background-color: #FFFFFF !important;
            color: #0F1C2E !important;
            -webkit-text-fill-color: #0F1C2E !important;
            font-family: 'JetBrains Mono', monospace;
            font-weight: 500;
        }
        section[data-testid="stSidebar"] [data-testid="stNumberInputStepDown"],
        section[data-testid="stSidebar"] [data-testid="stNumberInputStepUp"] {
            background-color: #F1F5F9 !important;
            color: #0F1C2E !important;
        }
        section[data-testid="stSidebar"] [data-testid="stNumberInputStepDown"] svg,
        section[data-testid="stSidebar"] [data-testid="stNumberInputStepUp"] svg {
            fill: #0F1C2E !important;
        }

        /* Hero */
        .hero-box {
            background: linear-gradient(125deg, #0D1B2A 0%, #162B44 62%, #1F3A52 100%);
            border: 1px solid #28415E;
            border-radius: 14px;
            padding: 28px 32px;
            margin-bottom: 18px;
        }
        .hero-kicker {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            color: #D4A24C !important;
            -webkit-text-fill-color: #D4A24C !important;
            margin-bottom: 8px;
        }
        .hero-title,
        .hero-box h1 {
            font-family: 'Cormorant Garamond', Georgia, serif;
            font-size: 2.3rem;
            font-weight: 700;
            line-height: 1.08;
            margin: 0 0 10px 0;
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
        }
        .hero-sub {
            font-size: 0.96rem;
            line-height: 1.5;
            color: #CBD5E1 !important;
            -webkit-text-fill-color: #CBD5E1 !important;
            max-width: 720px;
            margin: 0;
        }

        /* Карточки */
        .step-card,
        .delta-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-top: 3px solid #C59B43;
            border-radius: 10px;
            padding: 14px 16px;
            height: 100%;
        }
        .step-num {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.74rem;
            color: #9A7324;
            font-weight: 600;
        }
        .step-title {
            font-weight: 600;
            font-size: 0.95rem;
            color: #0F1C2E;
            margin: 4px 0;
        }
        .step-desc {
            font-size: 0.84rem;
            color: #475569;
            margin: 0;
        }
        .cr-track {
            width: 100%;
            height: 10px;
            background: #E2E8F0;
            border-radius: 999px;
            overflow: hidden;
            margin: 8px 0 6px 0;
        }
        .cr-fill {
            height: 100%;
            background: linear-gradient(90deg, #0F1C2E 0%, #C59B43 100%);
        }

        [data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 4px solid #0F1C2E;
            border-radius: 10px;
            padding: 14px 16px;
        }
        [data-testid="stMetricLabel"] {
            font-size: 0.76rem;
            color: #64748B;
            font-weight: 500;
        }
        [data-testid="stMetricValue"] {
            font-family: 'JetBrains Mono', monospace;
            font-size: 1.5rem;
            color: #0F1C2E;
        }
        .stButton > button {
            border-radius: 8px;
            border: 1px solid #C59B43;
            background: #0F1C2E;
            color: #F8FAFC;
            font-weight: 500;
        }
        .stButton > button:hover {
            background: #C59B43;
            color: #0F1C2E;
            border-color: #C59B43;
        }

        /* Белое поле ввода чата */
        [data-testid="stChatInput"],
        [data-testid="stChatInput"] > div,
        [data-testid="stChatInput"] [data-baseweb="textarea"],
        [data-testid="stChatInput"] textarea {
            background-color: #FFFFFF !important;
            color: #0F1C2E !important;
            -webkit-text-fill-color: #0F1C2E !important;
            caret-color: #0F1C2E !important;
            border-color: #CBD5E1 !important;
        }
        [data-testid="stChatInput"] textarea::placeholder {
            color: #64748B !important;
            -webkit-text-fill-color: #64748B !important;
            opacity: 1 !important;
        }
        [data-testid="stChatInputSubmitButton"] button {
            background-color: #0F1C2E !important;
            color: #FFFFFF !important;
            border-radius: 8px !important;
        }
        [data-testid="stChatMessage"] {
            background-color: #FFFFFF !important;
            border: 1px solid #E2E8F0 !important;
            border-radius: 12px !important;
            color: #0F1C2E !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero-box">
        <div class="hero-kicker">Sonder Stock · Decision Advisory</div>
        <h1 class="hero-title">Structured Inventory & Risk Planning</h1>
        <p class="hero-sub">
            Модель Newsvendor и симуляция Монте-Карло для расчёта оптимального заказа,
            контроля списаний и оценки сценариев прибыли в рознице.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.caption("Готовые сценарии для быстрой проверки:")
p_cols = st.columns(len(PRESETS))
for col, name in zip(p_cols, PRESETS.keys()):
    label = f"● {name}" if st.session_state.get("active_preset") == name else name
    col.button(
        label,
        key=f"preset_{name}",
        width="stretch",
        on_click=apply_preset,
        args=(name,),
    )

with st.sidebar:
    st.markdown("### Параметры товара")
    price = st.number_input("Цена продажи", min_value=1.0, key="price", step=50.0)
    cost = st.number_input("Цена закупки", min_value=0.0, key="cost", step=50.0)
    salvage = st.number_input("Уценка / списание", min_value=0.0, key="salvage", step=50.0)
    stock = st.number_input("Остаток на полке", min_value=0.0, key="stock", step=5.0)

    st.divider()
    st.markdown("### Профиль спроса")
    mean_d = st.slider("Средний спрос", 10, 500, key="mean_d", step=5)
    std_d = st.slider("Разброс (σ)", 1, 200, key="std_d", step=5)

metrics = calc_newsvendor(price, cost, salvage, mean_d, std_d, stock)
cu = max(price - cost, 0.0)
co = max(cost - salvage, 0.0)
critical_ratio = (cu / (cu + co)) if (cu + co) > 0 else 0.5

tab_calc, tab_scenarios, tab_portfolio, tab_assistant = st.tabs(
    ["Обзор и расчёт", "Сценарии и экспорт", "Корзина SKU", "Помощник"]
)

with tab_calc:
    s1, s2, s3 = st.columns(3)
    s1.markdown(
        '<div class="step-card"><div class="step-num">01 · CRITICAL RATIO</div>'
        '<div class="step-title">Баланс дефицита и остатка</div>'
        '<p class="step-desc">Сравнивает упущенную маржу с убытком от уценки.</p></div>',
        unsafe_allow_html=True,
    )
    s2.markdown(
        '<div class="step-card"><div class="step-num">02 · MONTE CARLO</div>'
        '<div class="step-title">2000 реализаций спроса</div>'
        '<p class="step-desc">Проверяет средний остаток и устойчивость прибыли.</p></div>',
        unsafe_allow_html=True,
    )
    s3.markdown(
        '<div class="step-card"><div class="step-num">03 · DECISION</div>'
        '<div class="step-title">Рекомендация к закупке</div>'
        '<p class="step-desc">Учитывает текущий остаток на полке перед заказом.</p></div>',
        unsafe_allow_html=True,
    )

    st.write("")
    order_qty = st.slider(
        "Объём дозаказа для проверки",
        min_value=0.0,
        max_value=float(max(mean_d * 2.5, 50)),
        value=float(round(metrics["optimal_order"], 1)),
        step=1.0,
    )

    sim_opt = simulate_scenarios(metrics["optimal_total_stock"], price, cost, salvage, mean_d, std_d)
    sim = simulate_scenarios(order_qty + stock, price, cost, salvage, mean_d, std_d)
    profit_delta = sim["mean_profit"] - sim_opt["mean_profit"]
    qty_delta = order_qty - metrics["optimal_order"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Рекомендуемый дозаказ", f"{metrics['optimal_order']:.0f} шт.")
    c2.metric("Ожидаемая прибыль", f"{sim['mean_profit']:,.0f}".replace(",", " "))
    c3.metric("Средний остаток", f"{sim['mean_leftover']:.1f} шт.")
    c4.metric(
        "Порог на ед.",
        "∞" if np.isinf(metrics["break_even_units"]) else f"{metrics['break_even_units']:.1f} шт.",
    )

    d_col1, d_col2 = st.columns([1.2, 1])
    with d_col1:
        sign_q = "+" if qty_delta > 0 else ""
        sign_p = "+" if profit_delta > 0 else ""
        st.markdown(
            f"""
            <div class="delta-card">
                <div class="step-num">План vs Оптимум</div>
                <div class="step-title">Отклонение по заказу: {sign_q}{qty_delta:.0f} шт.</div>
                <p class="step-desc">
                    Изменение ожидаемой прибыли относительно оптимума:
                    <b>{sign_p}{profit_delta:,.0f}</b>
                </p>
            </div>
            """.replace(",", " "),
            unsafe_allow_html=True,
        )
    with d_col2:
        regime = "Склонность к запасу" if critical_ratio >= 0.5 else "Контроль списаний"
        st.markdown(
            f"""
            <div class="delta-card">
                <div class="step-num">Critical Ratio · {critical_ratio:.2f}</div>
                <div class="step-title">{regime}</div>
                <div class="cr-track"><div class="cr-fill" style="width:{critical_ratio*100:.1f}%"></div></div>
                <p class="step-desc">Cu = {cu:.0f} · Co = {co:.0f}</p>
            </div>
            """,
            unsafe_allow_html=True,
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
            line=dict(width=2.6, color="#0F1C2E"),
        )
    )
    fig.add_vline(
        x=metrics["optimal_total_stock"],
        line_dash="dash",
        line_color="#C59B43",
        annotation_text="Оптимум",
        annotation_position="top left",
    )
    fig.update_layout(
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color="#0F1C2E", family="Inter, sans-serif"),
        xaxis=dict(title="Итоговый запас (шт.)", gridcolor="#EEF2F6"),
        yaxis=dict(title="Средняя прибыль", gridcolor="#EEF2F6"),
        height=380,
        margin=dict(l=20, r=20, t=30, b=20),
    )
    st.plotly_chart(fig, width="stretch")

profits_arr, leftovers_arr, shortages_arr = extract_profit_samples(
    sim, order_qty + stock, price, cost, salvage, mean_d, std_d
)
p10, p50, p90 = np.percentile(profits_arr, [10, 50, 90])
prob_loss = float(np.mean(profits_arr < 0) * 100)
prob_shortage = float(np.mean(shortages_arr > 0) * 100)

with tab_scenarios:
    r1, r2, r3 = st.columns(3)
    r1.metric("Вероятность убытка", f"{prob_loss:.1f}%")
    r2.metric("Вероятность дефицита", f"{prob_shortage:.1f}%")
    r3.metric("Медиана прибыли (P50)", f"{p50:,.0f}".replace(",", " "))

    hist = go.Figure()
    hist.add_trace(
        go.Histogram(
            x=profits_arr,
            nbinsx=40,
            marker_color="#0F1C2E",
            opacity=0.85,
            name="Симуляции",
        )
    )
    for val, label, color in [
        (p10, "P10", "#B91C1C"),
        (p50, "P50", "#C59B43"),
        (p90, "P90", "#0F766E"),
    ]:
        hist.add_vline(x=val, line_dash="dash", line_color=color, annotation_text=label)
    hist.update_layout(
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color="#0F1C2E", family="Inter, sans-serif"),
        xaxis=dict(title="Прибыль в сценарии", gridcolor="#EEF2F6"),
        yaxis=dict(title="Число реализаций", gridcolor="#EEF2F6"),
        height=350,
        margin=dict(l=20, r=20, t=28, b=20),
    )
    st.plotly_chart(hist, width="stretch")

    df_summary = pd.DataFrame(
        {
            "Метрика": [
                "Цена продажи",
                "Цена закупки",
                "Уценка",
                "Остаток",
                "Средний спрос",
                "Сигма",
                "Оптимальный дозаказ",
                "Critical Ratio",
                "P10 прибыли",
                "P50 прибыли",
                "P90 прибыли",
                "Вероятность убытка (%)",
                "Вероятность дефицита (%)",
            ],
            "Значение": [
                price,
                cost,
                salvage,
                stock,
                mean_d,
                std_d,
                round(metrics["optimal_order"], 1),
                round(critical_ratio, 3),
                round(p10, 0),
                round(p50, 0),
                round(p90, 0),
                round(prob_loss, 1),
                round(prob_shortage, 1),
            ],
        }
    )
    st.dataframe(df_summary, width="stretch", hide_index=True)
    st.download_button(
        "Скачать полный отчёт CSV",
        data=df_summary.to_csv(index=False, sep=";").encode("utf-8-sig"),
        file_name="sonder_stock_report.csv",
        mime="text/csv",
    )

with tab_portfolio:
    st.markdown("Отредактируйте таблицу позиций — ниже пересчитаются бюджет и ожидаемые списания.")
    edited_df = st.data_editor(
        st.session_state.sku_df,
        num_rows="dynamic",
        width="stretch",
        key="sku_editor",
    )

    rows = []
    for _, row in edited_df.iterrows():
        sku_name = str(row.get("SKU", "SKU"))
        p = float(row.get("Цена", 0.0) or 0.0)
        c = float(row.get("Закупка", 0.0) or 0.0)
        s = float(row.get("Уценка", 0.0) or 0.0)
        st_q = float(row.get("Остаток", 0.0) or 0.0)
        m_d = float(row.get("Спрос", 0.0) or 0.0)
        sd = float(row.get("Сигма", 1.0) or 1.0)
        if p <= 0 or m_d <= 0:
            continue
        m_res = calc_newsvendor(p, c, s, m_d, sd, st_q)
        ord_q = max(m_res["optimal_order"], 0.0)
        s_res = simulate_scenarios(ord_q + st_q, p, c, s, m_d, sd)
        rows.append(
            {
                "SKU": sku_name,
                "Дозаказ (шт.)": round(ord_q, 0),
                "Бюджет закупки": round(ord_q * c, 0),
                "Ож. прибыль": round(s_res["mean_profit"], 0),
                "Ож. остаток (шт.)": round(s_res["mean_leftover"], 1),
                "Ож. списание": round(s_res["mean_leftover"] * max(c - s, 0.0), 0),
            }
        )

    if rows:
        res_df = pd.DataFrame(rows)
        k1, k2, k3 = st.columns(3)
        k1.metric("Суммарный бюджет закупки", f"{res_df['Бюджет закупки'].sum():,.0f}".replace(",", " "))
        k2.metric("Суммарная ож. прибыль", f"{res_df['Ож. прибыль'].sum():,.0f}".replace(",", " "))
        k3.metric("Ожидаемые потери на остатках", f"{res_df['Ож. списание'].sum():,.0f}".replace(",", " "))
        st.dataframe(res_df, width="stretch", hide_index=True)

with tab_assistant:
    delta = order_qty - metrics["optimal_order"]
    if abs(delta) < 1:
        verdict = "Текущий дозаказ близок к оптимуму модели Newsvendor."
    elif delta > 0:
        verdict = f"Вы заказываете на {delta:.0f} шт. больше оптимума — растёт риск остатков и уценки."
    else:
        verdict = f"Вы заказываете на {abs(delta):.0f} шт. меньше оптимума — выше риск упустить спрос."

    st.markdown(f"**Авторазбор:** {verdict}")
    st.caption(
        f"Входные данные: цена {price:.0f}, закупка {cost:.0f}, уценка {salvage:.0f}, "
        f"остаток {stock:.0f}, спрос {mean_d} ± {std_d}, CR={critical_ratio:.2f}."
    )

    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if not api_key:
        st.info(
            "Для живого ИИ-чата добавьте `GEMINI_API_KEY` в Settings → Secrets на Streamlit Cloud. "
            "Авторазбор выше работает без ключей."
        )
    else:
        if "assistant_messages" not in st.session_state:
            st.session_state.assistant_messages = []

        role_col, clear_col = st.columns([3, 1])
        role_mode = role_col.radio(
            "Режим помощника",
            ["Аналитик магазина", "Экзаменатор жюри"],
            horizontal=True,
        )
        if clear_col.button("Очистить историю", width="stretch"):
            st.session_state.assistant_messages = []
            st.rerun()

        q_cols = st.columns(3)
        quick_prompts = [
            "Объясни риск списаний на этих цифрах",
            "Что будет, если спрос упадёт на 20%?",
            "Как коротко ответить жюри про допущения модели?",
        ]
        pending_prompt = None
        for col, qp in zip(q_cols, quick_prompts):
            if col.button(qp, key=f"qp_{qp}", width="stretch"):
                pending_prompt = qp

        for msg in st.session_state.assistant_messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        user_msg = st.chat_input("Задайте вопрос по расчёту, модели или защите...")
        prompt = user_msg or pending_prompt

        if prompt:
            st.session_state.assistant_messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            role_instruction = (
                "Ты аналитик розницы: давай конкретные шаги по закупке, остаткам и уценке."
                if role_mode == "Аналитик магазина"
                else "Ты строгий член жюри: задавай каверзные вопросы про допущения модели и проверяй логику."
            )
            context = (
                f"Параметры: цена={price}, закупка={cost}, уценка={salvage}, остаток={stock}, "
                f"спрос={mean_d}±{std_d}, CR={critical_ratio:.2f}, дозаказ={order_qty}, "
                f"оптимум={metrics['optimal_order']:.0f}, P10={p10:.0f}, P50={p50:.0f}, P90={p90:.0f}, "
                f"P(убыток)={prob_loss:.1f}%."
            )
            try:
                from google import genai

                client = genai.Client(api_key=api_key)
                resp = client.models.generate_content(
                    model="models/gemini-3.5-flash-lite",
                    contents=(
                        f"{role_instruction} Отвечай кратко и по делу на русском.\n"
                        f"Контекст: {context}\nВопрос: {prompt}"
                    ),
                )
                reply = resp.text or "Не удалось получить текст ответа."
            except Exception as exc:
                reply = f"Ошибка запроса к Gemini: {exc}"

            st.session_state.assistant_messages.append({"role": "assistant", "content": reply})
            with st.chat_message("assistant"):
                st.markdown(reply)
