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

if "price" not in st.session_state:
    st.session_state.update(PRESETS["Базовый ритейл"])
    st.session_state.active_preset = "Базовый ритейл"


def apply_preset(name: str) -> None:
    st.session_state.update(PRESETS[name])
    st.session_state.active_preset = name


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
            max-width: 1160px;
            padding-top: 1.25rem;
            padding-bottom: 3rem;
        }

        /* Сайдбар и контрастные поля ввода */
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

        /* Hero-блок */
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

        /* Карточки этапов */
        .step-card {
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

        /* Метрики и кнопки */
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

        /* Белое поле ввода чата и любые текстовые поля */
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

tab_calc, tab_scenarios, tab_assistant = st.tabs(
    ["Обзор и расчёт", "Сценарии и экспорт", "Помощник"]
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

    sim = simulate_scenarios(order_qty + stock, price, cost, salvage, mean_d, std_d)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Рекомендуемый дозаказ", f"{metrics['optimal_order']:.0f} шт.")
    c2.metric("Ожидаемая прибыль", f"{sim['mean_profit']:,.0f}".replace(",", " "))
    c3.metric("Средний остаток", f"{sim['mean_leftover']:.1f} шт.")
    c4.metric(
        "Порог на ед.",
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
        height=390,
        margin=dict(l=20, r=20, t=30, b=20),
    )
    st.plotly_chart(fig, width="stretch")

with tab_scenarios:
    order_qty_tab = float(round(metrics["optimal_order"], 1))
    sim_tab = simulate_scenarios(order_qty_tab + stock, price, cost, salvage, mean_d, std_d)
    df_summary = pd.DataFrame(
        {
            "Сценарий": ["Пессимистичный (P10)", "Базовый (P50)", "Оптимистичный (P90)"],
            "Прибыль": [
                round(sim_tab["p10_profit"], 0),
                round(sim_tab["p50_profit"], 0),
                round(sim_tab["p90_profit"], 0),
            ],
        }
    )
    st.dataframe(df_summary, width="stretch", hide_index=True)
    st.download_button(
        "Скачать CSV (Excel-friendly)",
        data=df_summary.to_csv(index=False, sep=";").encode("utf-8-sig"),
        file_name="scenarios.csv",
        mime="text/csv",
    )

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
        f"остаток {stock:.0f}, спрос {mean_d} ± {std_d}."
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

            context = (
                f"Параметры: цена={price}, закупка={cost}, уценка={salvage}, "
                f"остаток={stock}, спрос={mean_d}±{std_d}, дозаказ={order_qty}, "
                f"оптимум={metrics['optimal_order']:.0f}, ср.прибыль={sim['mean_profit']:.0f}, "
                f"ср.остаток={sim['mean_leftover']:.1f}."
            )
            try:
                from google import genai

                client = genai.Client(api_key=api_key)
                resp = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=(
                        "Ты аналитик по управлению запасами. Отвечай кратко и по делу на русском. "
                        f"Контекст расчёта: {context}\nВопрос: {prompt}"
                    ),
                )
                reply = resp.text or "Не удалось получить текст ответа."
            except Exception as exc:
                reply = f"Ошибка запроса к Gemini: {exc}"

            st.session_state.assistant_messages.append({"role": "assistant", "content": reply})
            with st.chat_message("assistant"):
                st.markdown(reply)
