"""Streamlit-приложение: парадокс Монти Холла.

Запуск:  streamlit run app.py
"""

import random

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from monty_hall import confidence_interval, running_rates, simulate, theoretical_rates

st.set_page_config(page_title="Парадокс Монти Холла", page_icon="🚪", layout="wide")

st.title("🚪 Парадокс Монти Холла")
st.caption("Теория вероятностей на практике: проверяем задачу симуляцией методом Монте-Карло")

tab_game, tab_sim, tab_theory = st.tabs(["🎮 Сыграть самому", "📊 Симуляция", "📚 Почему так?"])

# ---------------------------------------------------------------------------
# 1. Интерактивная игра
# ---------------------------------------------------------------------------
DOORS = 3


def new_round() -> None:
    st.session_state.car = random.randrange(DOORS)
    st.session_state.pick = None
    st.session_state.opened = None
    st.session_state.final = None


if "car" not in st.session_state:
    new_round()
    st.session_state.history = []  # (стратегия, выиграл)

with tab_game:
    s = st.session_state
    st.subheader("Выберите дверь. За одной из них — 🚗, за двумя другими — 🐐")

    if s.pick is None:
        stage_text = "**Шаг 1.** Выберите дверь."
    elif s.final is None:
        stage_text = (
            f"**Шаг 2.** Вы выбрали дверь №{s.pick + 1}. Ведущий открыл дверь №{s.opened + 1}: там коза 🐐. "
            "Останетесь при своём выборе или смените дверь?"
        )
    else:
        won = s.final == s.car
        stage_text = ("🎉 **Вы выиграли автомобиль!**" if won else "😢 **Увы, коза.**") + (
            f" Машина была за дверью №{s.car + 1}."
        )
    st.markdown(stage_text)

    cols = st.columns(DOORS)
    for d, col in enumerate(cols):
        with col:
            if s.final is not None or d == s.opened:
                icon = "🚗" if d == s.car else "🐐"
            else:
                icon = "🚪"
            marker = ""
            if d == s.pick:
                marker = " ← ваш выбор"
            if s.final is not None and d == s.final:
                marker = " ← финальный выбор"
            st.markdown(
                f"<div style='font-size:90px;text-align:center'>{icon}</div>"
                f"<div style='text-align:center'><b>Дверь {d + 1}</b>{marker}</div>",
                unsafe_allow_html=True,
            )
            if s.pick is None and st.button(f"Выбрать {d + 1}", key=f"pick{d}", width="stretch"):
                s.pick = d
                # Ведущий открывает дверь с козой, не выбранную игроком
                s.opened = random.choice([x for x in range(DOORS) if x not in (s.pick, s.car)])
                st.rerun()

    if s.pick is not None and s.final is None:
        c1, c2 = st.columns(2)
        if c1.button("✋ Остаться", width="stretch"):
            s.final = s.pick
            s.history.append(("Остаться", s.final == s.car))
            st.rerun()
        if c2.button("🔄 Сменить дверь", width="stretch", type="primary"):
            s.final = next(x for x in range(DOORS) if x not in (s.pick, s.opened))
            s.history.append(("Сменить", s.final == s.car))
            st.rerun()

    if s.final is not None:
        st.button("▶️ Новая игра", on_click=new_round, type="primary")

    if s.history:
        st.divider()
        st.markdown("**Ваша статистика**")
        hist = pd.DataFrame(s.history, columns=["Стратегия", "Выигрыш"])
        summary = hist.groupby("Стратегия")["Выигрыш"].agg(Игр="count", Побед="sum").reset_index()
        summary["Доля побед"] = (summary["Побед"] / summary["Игр"]).map("{:.0%}".format)
        st.dataframe(summary, hide_index=True)
        if st.button("Сбросить статистику"):
            s.history = []
            st.rerun()
        st.caption("Сыграйте 20–30 раз и сравните с результатами симуляции во вкладке «Симуляция».")

# ---------------------------------------------------------------------------
# 2. Симуляция
# ---------------------------------------------------------------------------
with tab_sim:
    st.subheader("Компьютер играет тысячи раз")

    c1, c2, c3, c4 = st.columns(4)
    n_games = c1.select_slider(
        "Количество игр", options=[10, 100, 1_000, 10_000, 100_000, 1_000_000], value=10_000
    )
    n_doors = c2.slider("Количество дверей", 3, 100, 3)
    host_knows = c3.toggle("Ведущий знает, где машина", value=True,
                           help="Если выключить, ведущий открывает двери наугад, "
                                "а игры, где он случайно открыл машину, не засчитываются.")
    seed = c4.number_input("Seed (0 = случайно)", min_value=0, value=0, step=1,
                           help="Одинаковый seed даёт одинаковые результаты — удобно для отчёта.")

    if st.button("🎲 Запустить симуляцию", type="primary") or "sim" not in st.session_state:
        st.session_state.sim = simulate(n_games, n_doors, host_knows, seed or None)
        st.session_state.sim_params = (n_games, n_doors, host_knows)

    res = st.session_state.sim
    p_games, p_doors, p_knows = st.session_state.sim_params
    th_stay, th_switch = theoretical_rates(p_doors, p_knows)

    if (n_games, n_doors, host_knows) != st.session_state.sim_params:
        st.info("Параметры изменены — нажмите «Запустить симуляцию», чтобы пересчитать.")

    st.markdown(
        f"Сыграно **{res.games:,}** игр, дверей: **{p_doors}**, ведущий "
        f"{'**знает**' if p_knows else '**не знает**'}, где машина."
        + (f" Отброшено игр, где ведущий открыл машину: **{res.discarded:,}**." if res.discarded else "")
    )

    m1, m2, m3 = st.columns(3)
    lo_s, hi_s = confidence_interval(res.stay_rate, res.games)
    lo_w, hi_w = confidence_interval(res.switch_rate, res.games)
    m1.metric("Остаться: доля побед", f"{res.stay_rate:.2%}")
    m1.caption(f"Теория: {th_stay:.2%} · 95% доверительный интервал: {lo_s:.2%} – {hi_s:.2%}")
    m2.metric("Сменить: доля побед", f"{res.switch_rate:.2%}")
    m2.caption(f"Теория: {th_switch:.2%} · 95% доверительный интервал: {lo_w:.2%} – {hi_w:.2%}")
    ratio = res.switch_rate / res.stay_rate if res.stay_rate else float("nan")
    m3.metric("Смена двери выгоднее в", f"{ratio:.2f} раза")

    # --- График сходимости (прореживаем точки, чтобы график был лёгким) ---
    run = running_rates(res)
    if len(run) > 2000:
        idx = np.unique(np.geomspace(1, len(run), 2000).astype(int) - 1)
        run = run.iloc[idx]
    long = run.melt("Игра", var_name="Стратегия", value_name="Доля побед")
    colors = alt.Scale(domain=["Остаться", "Сменить"], range=["#e4572e", "#2e86ab"])

    lines = alt.Chart(long).mark_line().encode(
        x=alt.X("Игра:Q", scale=alt.Scale(type="log"), title="Число сыгранных игр (лог. шкала)"),
        y=alt.Y("Доля побед:Q", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format="%")),
        color=alt.Color("Стратегия:N", scale=colors),
        tooltip=["Игра", "Стратегия", alt.Tooltip("Доля побед:Q", format=".2%")],
    )
    theory = alt.Chart(
        pd.DataFrame({"Стратегия": ["Остаться", "Сменить"], "y": [th_stay, th_switch]})
    ).mark_rule(strokeDash=[6, 4]).encode(y=alt.Y("y:Q", title="Доля побед"), color=alt.Color("Стратегия:N", scale=colors))

    g1, g2 = st.columns([2, 1])
    with g1:
        st.markdown("**Закон больших чисел: доля побед стремится к теоретической**")
        st.altair_chart((lines + theory).properties(height=360), width="stretch")
        st.caption("Сплошные линии — симуляция, пунктир — теоретическое значение.")
    with g2:
        st.markdown("**Итог**")
        bars = pd.DataFrame(
            {"Стратегия": ["Остаться", "Сменить"], "Доля побед": [res.stay_rate, res.switch_rate]}
        )
        bar_chart = alt.Chart(bars).mark_bar().encode(
            x=alt.X("Стратегия:N", title=None),
            y=alt.Y("Доля побед:Q", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format="%")),
            color=alt.Color("Стратегия:N", scale=colors, legend=None),
        )
        labels = bar_chart.mark_text(dy=-8).encode(text=alt.Text("Доля побед:Q", format=".1%"))
        st.altair_chart((bar_chart + labels).properties(height=360), width="stretch")

    # --- Сравнение по числу дверей ---
    with st.expander("📈 Как выигрыш зависит от количества дверей"):
        rows = []
        for d in [3, 4, 5, 10, 20, 50, 100]:
            r = simulate(20_000, d, True, seed=d)
            rows.append({"Дверей": d, "Остаться (симуляция)": r.stay_rate, "Сменить (симуляция)": r.switch_rate,
                         "Остаться (теория)": 1 / d, "Сменить (теория)": (d - 1) / d})
        tbl = pd.DataFrame(rows)
        st.dataframe(
            tbl.style.format({c: "{:.1%}" for c in tbl.columns if c != "Дверей"}),
            hide_index=True, width="stretch",
        )
        st.caption("По 20 000 игр на каждую строку. Чем больше дверей, тем выгоднее менять выбор.")

    # --- Сырые данные ---
    with st.expander("🔍 Первые 20 игр и выгрузка данных"):
        sample = pd.DataFrame({
            "Игра": np.arange(1, min(20, res.games) + 1),
            "Выиграл, оставшись": res.stay_wins[:20],
            "Выиграл, сменив": res.switch_wins[:20],
        })
        st.dataframe(sample, hide_index=True)
        full = pd.DataFrame({"stay_win": res.stay_wins.astype(int), "switch_win": res.switch_wins.astype(int)})
        if res.games <= 100_000:
            st.download_button("⬇️ Скачать все игры (CSV)", full.to_csv(index_label="game").encode(),
                               "monty_hall_results.csv", "text/csv")
        else:
            st.caption("Для выгрузки CSV выберите не больше 100 000 игр.")

# ---------------------------------------------------------------------------
# 3. Теория
# ---------------------------------------------------------------------------
with tab_theory:
    st.subheader("Условие задачи")
    st.markdown(
        """
Вы участник телешоу. Перед вами **три двери**: за одной — автомобиль, за двумя другими — козы.
Вы выбираете дверь, например №1. Ведущий, **который знает**, где машина, открывает одну из оставшихся
дверей, например №3, и там коза. Затем он предлагает вам сменить выбор на дверь №2.

**Стоит ли менять дверь?**

Интуиция говорит, что осталось две двери и шансы 50 на 50. **Это неверно.**
"""
    )

    st.subheader("Решение")
    st.markdown(
        r"""
- Вероятность, что вы **сразу** выбрали машину: $P = \frac{1}{3}$.
- Вероятность, что машина за **одной из двух других** дверей: $P = \frac{2}{3}$.
- Ведущий **никогда** не открывает машину. Открыв козу, он не меняет эти $\frac{2}{3}$,
  а «перекладывает» их на единственную оставшуюся закрытую дверь.

| Где машина | Ваш выбор | Ведущий открывает | Остаться | Сменить |
|---|---|---|---|---|
| Дверь 1 | Дверь 1 | 2 или 3 | 🚗 выигрыш | 🐐 |
| Дверь 2 | Дверь 1 | 3 | 🐐 | 🚗 выигрыш |
| Дверь 3 | Дверь 1 | 2 | 🐐 | 🚗 выигрыш |

Смена двери выигрывает в **2 случаях из 3**:

$$P(\text{выигрыш} \mid \text{остаться}) = \frac{1}{3}, \qquad
P(\text{выигрыш} \mid \text{сменить}) = \frac{2}{3}$$
"""
    )

    st.subheader("Интуиция со 100 дверями")
    st.markdown(
        r"""
Представьте **100 дверей**. Вы выбрали одну, и шанс угадать $\frac{1}{100}$. Ведущий открывает **98** дверей
с козами и оставляет закрытой ещё одну. Очевидно, что машина, скорее всего, за ней:
$P = \frac{99}{100}$. С тремя дверями всё то же самое, только менее наглядно.
Попробуйте поставить 100 дверей во вкладке «Симуляция».
"""
    )

    st.subheader("Через формулу Байеса")
    st.markdown(
        r"""
Пусть игрок выбрал дверь 1, а ведущий открыл дверь 3. $A_i$ — машина за дверью $i$, $H_3$ — ведущий открыл дверь 3.

$$P(H_3 \mid A_1) = \tfrac{1}{2},\quad P(H_3 \mid A_2) = 1,\quad P(H_3 \mid A_3) = 0$$

$$P(H_3) = \tfrac{1}{3}\cdot\tfrac{1}{2} + \tfrac{1}{3}\cdot 1 + \tfrac{1}{3}\cdot 0 = \tfrac{1}{2}$$

$$P(A_2 \mid H_3) = \frac{P(H_3 \mid A_2)\,P(A_2)}{P(H_3)} = \frac{1 \cdot \tfrac{1}{3}}{\tfrac{1}{2}} = \frac{2}{3}$$
"""
    )

    st.subheader("Важно: ведущий должен знать, где машина")
    st.markdown(
        """
Если ведущий открывает дверь **наугад** и случайно не попал в машину, шансы действительно становятся **50/50**.
Всё дело в информации, которую даёт ведущий. Проверьте: выключите переключатель «Ведущий знает, где машина»
во вкладке «Симуляция».

**Метод Монте-Карло** — способ найти вероятность, многократно повторив случайный эксперимент.
По закону больших чисел доля успехов при росте числа испытаний стремится к истинной вероятности,
а погрешность убывает примерно как $1/\\sqrt{N}$.
"""
    )
