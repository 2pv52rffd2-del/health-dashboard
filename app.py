import json
from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from modules.calculations import (
    ACTIVITY_LEVELS,
    MET_VALUES,
    calc_age,
    calc_bmi,
    calc_bmr,
    calc_daily_budget,
    calc_exercise_kcal,
    calc_tdee,
    calc_weekly_loss_needed,
    predict_next_period,
    predict_ovulation,
)
from modules.food_data import BUILTIN_FOODS, MEAL_TYPES
from modules.planner import (
    build_calendar_html,
    combo_kcal,
    generate_month_plan,
    generate_week_meal_plan,
    period_day_sets,
    week_plan_start,
)
from modules.storage import load_data, save_data

st.set_page_config(page_title="个人健康管理工作台", page_icon="💪", layout="wide")


def check_password():
    """云端部署时设置了 APP_PASSWORD 就要求输入密码，本地不设置则直接进入。"""
    try:
        expected = st.secrets.get("APP_PASSWORD")
    except Exception:
        expected = None
    if not expected:
        return True
    if st.session_state.get("auth_ok"):
        return True
    st.title("🔒 个人健康管理工作台")
    pwd = st.text_input("请输入访问密码", type="password")
    if pwd:
        if pwd == expected:
            st.session_state.auth_ok = True
            st.rerun()
        else:
            st.error("密码错误，请重试")
    return False


if not check_password():
    st.stop()

st.title("💪 个人健康管理工作台")

data = load_data()


def persist():
    save_data(data)
    st.rerun()


def today_str():
    return date.today().isoformat()


def get_current_weight():
    if not data["weights"]:
        return None
    return sorted(data["weights"], key=lambda w: w["date"])[-1]["weight_kg"]


def get_food_map():
    foods = dict(BUILTIN_FOODS)
    for f in data["custom_foods"]:
        foods[f["name"]] = (f["kcal"], f["carbs"], f["protein"], f["fat"])
    return foods


def day_kcal(d):
    return sum(m["kcal"] for m in data["meals"] if m["date"] == d)


today_kcal = day_kcal(today_str())


tab_overview, tab_profile, tab_weight, tab_food, tab_exercise, tab_calendar = st.tabs(
    ["📊 概览", "👤 身体数据与目标", "⚖️ 体重记录", "🍚 饮食与热量", "🏃 运动记录", "🗓️ 月历与计划"]
)

# ---------------- 概览 ----------------
with tab_overview:
    weight = get_current_weight()
    profile = data["profile"]
    age = calc_age(profile["birthdate"])
    bmr = calc_bmr(weight, profile["height_cm"], age, profile["gender"])
    tdee = calc_tdee(bmr, profile["activity_level"])
    budget = calc_daily_budget(tdee, bmr)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("当前体重", f"{weight:.1f} kg" if weight else "未记录")
    if weight and profile["target_weight_kg"]:
        diff = weight - profile["target_weight_kg"]
        c2.metric("距目标体重", f"{diff:.1f} kg", delta=f"目标 {profile['target_weight_kg']} kg", delta_color="inverse")
    else:
        c2.metric("距目标体重", "—")
    c3.metric("今日热量摄入", f"{today_kcal:.0f} kcal / {budget or '—'} kcal")
    week_ex = [e for e in data["exercises"] if e["date"] >= (date.today() - timedelta(days=7)).isoformat()]
    c4.metric("本周运动", f"{len(week_ex)} 次")

    colL, colR = st.columns(2)
    with colL:
        st.subheader("体重趋势")
        if data["weights"]:
            dfw = pd.DataFrame(sorted(data["weights"], key=lambda w: w["date"]))
            dfw["date"] = pd.to_datetime(dfw["date"])
            dfw["ma7"] = dfw["weight_kg"].rolling(7, min_periods=1).mean()
            fig = go.Figure()
            fig.add_scatter(x=dfw["date"], y=dfw["weight_kg"], name="体重", mode="lines+markers")
            fig.add_scatter(x=dfw["date"], y=dfw["ma7"], name="7日均线")
            if profile["target_weight_kg"]:
                fig.add_hline(y=profile["target_weight_kg"], line_dash="dash", line_color="green",
                              annotation_text="目标体重")
            fig.update_layout(height=350, margin=dict(l=0, r=0, t=20, b=0))
            st.plotly_chart(fig, width="stretch")
        else:
            st.info("还没有体重记录，去「体重记录」页添加吧")
    with colR:
        st.subheader("近 7 天 摄入 vs 消耗")
        rows = []
        for i in range(6, -1, -1):
            d = (date.today() - timedelta(days=i)).isoformat()
            intake = sum(m["kcal"] for m in data["meals"] if m["date"] == d)
            burn = sum(e["kcal"] for e in data["exercises"] if e["date"] == d)
            burn += bmr or 0  # 加基础代谢，体现全天总消耗
            rows.append({"date": d[5:], "摄入": round(intake), "消耗": round(burn)})
        df7 = pd.DataFrame(rows)
        fig2 = go.Figure([
            go.Bar(x=df7["date"], y=df7["摄入"], name="摄入"),
            go.Bar(x=df7["date"], y=df7["消耗"], name="消耗"),
        ])
        fig2.update_layout(barmode="group", height=350, margin=dict(l=0, r=0, t=20, b=0))
        st.plotly_chart(fig2, width="stretch")

    st.subheader("数据备份")
    bc1, bc2 = st.columns(2)
    with bc1:
        st.download_button("⬇️ 导出全部数据 (JSON)", json.dumps(data, ensure_ascii=False, indent=2),
                           file_name=f"health_backup_{today_str()}.json", mime="application/json")
    with bc2:
        uploaded = st.file_uploader("⬆️ 导入备份 JSON", type=["json"])
        if uploaded is not None:
            imported = json.load(uploaded)
            if isinstance(imported, dict) and "profile" in imported:
                save_data(imported)
                st.success("导入成功，正在刷新…")
                st.rerun()
            else:
                st.error("文件格式不正确")

# ---------------- 身体数据与目标 ----------------
with tab_profile:
    p = data["profile"]
    with st.form("profile_form"):
        c1, c2 = st.columns(2)
        name = c1.text_input("昵称", value=p["name"])
        gender = c2.selectbox("性别", ["女", "男"], index=0 if p["gender"] == "女" else 1)
        c3, c4 = st.columns(2)
        birthdate = c3.text_input("出生日期（YYYY-MM-DD）", value=p["birthdate"],
                                  placeholder="1995-06-15")
        height = c4.number_input("身高 (cm)", min_value=100.0, max_value=230.0,
                                 value=float(p["height_cm"] or 165.0), step=0.5)
        c5, c6 = st.columns(2)
        act_label = c5.selectbox("日常活动水平", list(ACTIVITY_LEVELS.keys()),
                                 index=list(ACTIVITY_LEVELS.values()).index(p["activity_level"])
                                 if p["activity_level"] in ACTIVITY_LEVELS.values() else 1)
        body_fat = c6.number_input("体脂率 %（选填）", min_value=0.0, max_value=60.0,
                                   value=float(p["body_fat_pct"] or 0.0), step=0.1)
        st.divider()
        c7, c8 = st.columns(2)
        target_weight = c7.number_input("目标体重 (kg)", min_value=30.0, max_value=200.0,
                                        value=float(p["target_weight_kg"] or 55.0), step=0.5)
        target_date = c8.text_input("目标日期（YYYY-MM-DD）", value=p["target_date"],
                                    placeholder="2027-06-01")
        if st.form_submit_button("💾 保存"):
            p.update({
                "name": name, "gender": gender, "birthdate": birthdate.strip(),
                "height_cm": height, "activity_level": ACTIVITY_LEVELS[act_label],
                "body_fat_pct": body_fat or None,
                "target_weight_kg": target_weight,
                "target_date": target_date.strip(),
            })
            persist()

    weight = get_current_weight()
    age = calc_age(p["birthdate"])
    bmi = calc_bmi(weight, p["height_cm"])
    bmr = calc_bmr(weight, p["height_cm"], age, p["gender"])
    tdee = calc_tdee(bmr, p["activity_level"])
    budget = calc_daily_budget(tdee, bmr)
    weekly = calc_weekly_loss_needed(weight, p["target_weight_kg"], p["target_date"])

    st.subheader("自动计算")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("BMI", bmi if bmi else "—")
    m2.metric("基础代谢 BMR", f"{bmr} kcal" if bmr else "—")
    m3.metric("每日总消耗 TDEE", f"{tdee} kcal" if tdee else "—")
    m4.metric("减脂热量预算", f"{budget} kcal" if budget else "—")
    if bmi:
        cat = "偏瘦" if bmi < 18.5 else "正常" if bmi < 24 else "超重" if bmi < 28 else "肥胖"
        st.caption(f"BMI 分类：{cat}（中国标准）")
    if weekly is not None:
        st.info(f"📌 从当前 {weight:.1f} kg 到目标 {p['target_weight_kg']} kg（{p['target_date']}），"
                f"平均每周需减 **{weekly} kg**（建议每周 0.5~1 kg，循序渐进）")

# ---------------- 体重记录 ----------------
with tab_weight:
    with st.form("weight_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        w_date = c1.date_input("日期", value=date.today())
        w_kg = c2.number_input("体重 (kg)", min_value=30.0, max_value=200.0, step=0.1, format="%.1f")
        if st.form_submit_button("➕ 添加记录"):
            data["weights"] = [w for w in data["weights"] if w["date"] != w_date.isoformat()]
            data["weights"].append({"date": w_date.isoformat(), "weight_kg": w_kg})
            persist()

    if data["weights"]:
        dfw = pd.DataFrame(sorted(data["weights"], key=lambda w: w["date"], reverse=True))
        fig = go.Figure()
        dfw_asc = dfw.iloc[::-1]
        dfw_asc = dfw_asc.copy()
        dfw_asc["ma7"] = dfw_asc["weight_kg"].rolling(7, min_periods=1).mean()
        fig.add_scatter(x=dfw_asc["date"], y=dfw_asc["weight_kg"], name="体重", mode="lines+markers")
        fig.add_scatter(x=dfw_asc["date"], y=dfw_asc["ma7"], name="7日均线")
        if data["profile"]["target_weight_kg"]:
            fig.add_hline(y=data["profile"]["target_weight_kg"], line_dash="dash", line_color="green")
        fig.update_layout(height=350, margin=dict(l=0, r=0, t=20, b=0))
        st.plotly_chart(fig, width="stretch")

        del_target = st.selectbox("删除某条记录", dfw["date"] + " — " + dfw["weight_kg"].astype(str) + " kg")
        if st.button("🗑️ 删除所选"):
            d = del_target.split(" ")[0]
            data["weights"] = [w for w in data["weights"] if w["date"] != d]
            persist()
    else:
        st.info("暂无体重记录")

# ---------------- 饮食与热量 ----------------
with tab_food:
    food_map = get_food_map()

    with st.expander("➕ 添加自定义食物"):
        with st.form("custom_food_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            fn = c1.text_input("食物名称")
            fk = c2.number_input("热量 kcal / 100g", min_value=0.0, step=1.0)
            c3, c4, c5 = st.columns(3)
            fc = c3.number_input("碳水 g", min_value=0.0, step=0.1)
            fp = c4.number_input("蛋白质 g", min_value=0.0, step=0.1)
            ff = c5.number_input("脂肪 g", min_value=0.0, step=0.1)
            if st.form_submit_button("保存食物"):
                if fn.strip():
                    data["custom_foods"] = [f for f in data["custom_foods"] if f["name"] != fn.strip()]
                    data["custom_foods"].append({"name": fn.strip(), "kcal": fk, "carbs": fc,
                                                 "protein": fp, "fat": ff})
                    persist()

    with st.form("meal_form", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        m_date = c1.date_input("日期", value=date.today(), key="mdate")
        m_type = c2.selectbox("餐次", MEAL_TYPES)
        m_food = c3.selectbox("食物", sorted(food_map.keys()))
        m_grams = c4.number_input("克数 (g)", min_value=1.0, max_value=2000.0, value=100.0, step=10.0)
        kcal, carbs, protein, fat = food_map[m_food]
        est = kcal * m_grams / 100
        st.caption(f"估算：{est:.0f} kcal（碳水 {carbs * m_grams / 100:.1f}g / 蛋白 {protein * m_grams / 100:.1f}g / 脂肪 {fat * m_grams / 100:.1f}g）")
        if st.form_submit_button("➕ 添加"):
            data["meals"].append({
                "date": m_date.isoformat(), "meal_type": m_type, "food": m_food,
                "grams": m_grams, "kcal": round(est, 1),
                "carbs": round(carbs * m_grams / 100, 1),
                "protein": round(protein * m_grams / 100, 1),
                "fat": round(fat * m_grams / 100, 1),
            })
            persist()

    d_sel = st.date_input("查看日期", value=date.today(), key="meal_view")
    d_sel = d_sel.isoformat()
    day_meals = [m for m in data["meals"] if m["date"] == d_sel]
    total_kcal = sum(m["kcal"] for m in day_meals)
    p = data["profile"]
    weight = get_current_weight()
    age = calc_age(p["birthdate"])
    bmr = calc_bmr(weight, p["height_cm"], age, p["gender"])
    budget = calc_daily_budget(calc_tdee(bmr, p["activity_level"]), bmr)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("当日总摄入", f"{total_kcal:.0f} kcal")
    m2.metric("热量预算", f"{budget} kcal" if budget else "—")
    m3.metric("剩余可吃", f"{(budget or 0) - total_kcal:.0f} kcal" if budget else "—")
    m4.metric("碳水/蛋白/脂肪",
              f"{sum(m['carbs'] for m in day_meals):.0f} / {sum(m['protein'] for m in day_meals):.0f} / {sum(m['fat'] for m in day_meals):.0f} g")

    if day_meals:
        dfm = pd.DataFrame(day_meals)
        st.dataframe(dfm[["meal_type", "food", "grams", "kcal", "carbs", "protein", "fat"]]
                     .rename(columns={"meal_type": "餐次", "food": "食物", "grams": "克数",
                                      "kcal": "热量", "carbs": "碳水", "protein": "蛋白", "fat": "脂肪"}),
                     width="stretch", hide_index=True)
        idx = st.number_input("删除第几行（从 0 开始）", min_value=0, max_value=len(day_meals) - 1, step=1)
        if st.button("🗑️ 删除该行"):
            target = day_meals[int(idx)]
            data["meals"].remove(target)
            persist()

    st.divider()
    st.subheader("🍱 一周饮食计划")
    ws = week_plan_start()
    mp = data["profile"]
    weight = get_current_weight()
    age = calc_age(mp["birthdate"])
    bmr = calc_bmr(weight, mp["height_cm"], age, mp["gender"])
    budget = calc_daily_budget(calc_tdee(bmr, mp["activity_level"]), bmr)
    st.caption(f"计划周期：{ws.isoformat()}（周一） ~ {(ws + timedelta(days=6)).isoformat()}（周日）· 每周六自动生成下一周，直接照着吃即可")
    plan_rows = []
    for day in generate_week_meal_plan(ws):
        plan_rows.append({
            "日期": f"{day['date'][5:]} {day['weekday']}",
            "早餐": f"{day['breakfast'][0]}（约{combo_kcal(day['breakfast'])} kcal）",
            "午餐": f"{day['lunch'][0]}（约{combo_kcal(day['lunch'])} kcal）",
            "晚餐": f"{day['dinner'][0]}（约{combo_kcal(day['dinner'])} kcal）",
            "加餐": f"{day['snack'][0]}（约{combo_kcal(day['snack'])} kcal）",
            "全天热量": f"{day['total_kcal']} kcal",
        })
    st.dataframe(pd.DataFrame(plan_rows), width="stretch", hide_index=True)
    if budget:
        week_plan = generate_week_meal_plan(ws)
        avg = round(sum(d["total_kcal"] for d in week_plan) / len(week_plan))
        over = avg - budget
        if over > 100:
            st.warning(f"⚠️ 计划日均 {avg} kcal，超出你的预算 {budget} kcal 约 {over} kcal，建议晚餐主食减半或去掉加餐")
        else:
            st.success(f"✅ 计划日均 {avg} kcal，在你的预算 {budget} kcal 内")
    with st.expander("查看每餐食材明细"):
        for day in generate_week_meal_plan(ws):
            st.markdown(f"**{day['date']} {day['weekday']}**")
            for label, combo in [("早餐", day["breakfast"]), ("午餐", day["lunch"]),
                                 ("晚餐", day["dinner"]), ("加餐", day["snack"])]:
                items = " + ".join(f"{f} {g}g" for f, g in combo[1])
                st.caption(f"- {label} {combo[0]}：{items}（约 {combo_kcal(combo)} kcal）")

# ---------------- 运动记录 ----------------
with tab_exercise:
    with st.form("exercise_form", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        e_date = c1.date_input("日期", value=date.today(), key="edate")
        e_type = c2.selectbox("运动类型", list(MET_VALUES.keys()))
        e_min = c3.number_input("时长（分钟）", min_value=5, max_value=600, value=30, step=5)
        weight = get_current_weight()
        met = MET_VALUES[e_type]
        est = calc_exercise_kcal(met, weight, e_min) if weight else None
        c4.metric("估算消耗", f"{est} kcal" if est else "先记录体重")
        if st.form_submit_button("➕ 添加"):
            data["exercises"].append({
                "date": e_date.isoformat(), "type": e_type, "minutes": e_min,
                "kcal": est or 0,
            })
            persist()

    if data["exercises"]:
        dfe = pd.DataFrame(sorted(data["exercises"], key=lambda e: e["date"], reverse=True))
        st.dataframe(dfe.rename(columns={"date": "日期", "type": "运动", "minutes": "分钟", "kcal": "消耗kcal"}),
                     width="stretch", hide_index=True)
        idx = st.number_input("删除第几行（从 0 开始）", min_value=0, max_value=len(dfe) - 1, step=1, key="del_ex")
        if st.button("🗑️ 删除该运动记录"):
            row = dfe.iloc[int(idx)]
            data["exercises"] = [e for e in data["exercises"]
                                 if not (e["date"] == row["date"] and e["type"] == row["type"]
                                         and e["minutes"] == row["minutes"])]
            persist()

        dfe["date"] = pd.to_datetime(dfe["date"])
        dfe7 = dfe[dfe["date"] >= (pd.Timestamp(date.today()) - pd.Timedelta(days=30))]
        fig = go.Figure(go.Bar(x=dfe7["date"].dt.strftime("%m-%d"), y=dfe7["kcal"]))
        fig.update_layout(title="近 30 天运动消耗", height=300, margin=dict(l=0, r=0, t=40, b=0))
        st.plotly_chart(fig, width="stretch")
    else:
        st.info("暂无运动记录")

# ---------------- 月历与计划 ----------------
with tab_calendar:
    p = data["profile"]

    # 经期数据
    cycle = p.get("cycle_length_days") or 28
    plen = p.get("period_length_days") or 5
    actual_period, predicted_period = period_day_sets(data["periods"], cycle, plen)
    lasts = sorted(data["periods"], key=lambda x: x["start"])

    # 经期记录表单
    with st.expander("🌸 记录经期", expanded=not data["periods"]):
        with st.form("period_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            p_start = c1.date_input("经期开始日", value=date.today())
            p_end = c2.date_input("经期结束日", value=date.today())
            c3, c4 = st.columns(2)
            cyc = c3.number_input("周期长度（天）", min_value=20, max_value=45, value=int(cycle), step=1)
            pl = c4.number_input("经期长度（天）", min_value=2, max_value=10, value=int(plen), step=1)
            if st.form_submit_button("➕ 添加记录"):
                data["periods"] = [x for x in data["periods"] if x["start"] != p_start.isoformat()]
                data["periods"].append({"start": p_start.isoformat(), "end": p_end.isoformat()})
                p["cycle_length_days"] = cyc
                p["period_length_days"] = pl
                persist()
        if lasts:
            del_p = st.selectbox("删除记录", [x["start"] for x in lasts], key="del_period")
            if st.button("🗑️ 删除所选经期记录"):
                data["periods"] = [x for x in data["periods"] if x["start"] != del_p]
                persist()

    if lasts:
        last = lasts[-1]
        nxt = predict_next_period(last["start"], cycle)
        ovu = predict_ovulation(last["start"], cycle)
        m1, m2, m3 = st.columns(3)
        m1.metric("上次经期", f"{last['start']} ~ {last['end']}")
        m2.metric("预测下次经期", nxt or "—")
        m3.metric("预测排卵日", ovu or "—")

    # 月度训练计划：每月初自动生成（确定性），经期日自动安排休息/拉伸
    st.subheader("📋 月度训练计划")
    st.caption("每月 1 号自动生成当月计划，参考 Jo姐燃脂走/有氧操 + 帕梅拉力量/HIIT/拉伸，经期自动切换为休息")
    if st.button("🔄 重新生成本月计划"):
        data["month_plans"] = {}
        persist()
    month_plans = data["month_plans"]

    def month_plan(y, m):
        key = f"{y}-{m:02d}"
        if key not in month_plans:
            month_plans[key] = generate_month_plan(y, m, actual_period, predicted_period)
            save_data(data)
        return month_plans[key]

    # 月历导航
    if "cal_y" not in st.session_state:
        st.session_state.cal_y = date.today().year
        st.session_state.cal_m = date.today().month
    nav1, nav2, nav3 = st.columns([1, 2, 1])
    if nav1.button("◀ 上月"):
        y, m = st.session_state.cal_y, st.session_state.cal_m - 1
        if m == 0:
            y, m = y - 1, 12
        st.session_state.cal_y, st.session_state.cal_m = y, m
        st.rerun()
    if nav3.button("下月 ▶"):
        y, m = st.session_state.cal_y, st.session_state.cal_m + 1
        if m == 13:
            y, m = y + 1, 1
        st.session_state.cal_y, st.session_state.cal_m = y, m
        st.rerun()
    nav2.markdown(f"### {st.session_state.cal_y} 年 {st.session_state.cal_m} 月")

    cal_y, cal_m = st.session_state.cal_y, st.session_state.cal_m
    plan = month_plan(cal_y, cal_m)
    exercise_dates = {e["date"] for e in data["exercises"]}
    cell_info = {}
    for iso, workout in plan.items():
        info = {"workout": workout, "done": bool(data["plan_done"].get(iso))}
        if iso in actual_period:
            info["tag"] = "period"
        elif iso in predicted_period:
            info["tag"] = "predicted"
        elif info["done"] or (iso in exercise_dates and "休息" not in workout):
            info["tag"] = "done"
        cell_info[iso] = info
    today_iso = today_str()
    for d_iso in list(cell_info):
        if d_iso == today_iso:
            cell_info[d_iso]["is_today"] = True
    st.markdown(build_calendar_html(cal_y, cal_m, cell_info), unsafe_allow_html=True)
    st.caption("🟪 深粉=记录经期　🟨 浅粉=预测经期　🟩 绿=已完成　红框=今天")

    # 本周打卡
    st.subheader("✅ 本周打卡")
    this_monday = date.today() - timedelta(days=date.today().weekday())
    cols = st.columns(7)
    plan_changed = False
    for i, col in enumerate(cols):
        d = this_monday + timedelta(days=i)
        iso = d.isoformat()
        with col:
            st.markdown(f"**{d.strftime('%m-%d')} 周{'一二三四五六日'[i]}**")
            wk = plan.get(iso) or month_plan(d.year, d.month).get(iso, "")
            if wk:
                st.caption(wk)
            if "休息" in wk or not wk:
                st.checkbox("休息日", value=True, disabled=True, key=f"rest_{iso}")
            else:
                val = st.checkbox("完成", value=bool(data["plan_done"].get(iso)), key=f"done_{iso}")
                if val != bool(data["plan_done"].get(iso)):
                    data["plan_done"][iso] = val
                    plan_changed = True
    if plan_changed:
        save_data(data)
    week_isos = [(this_monday + timedelta(days=i)).isoformat() for i in range(7)]
    train_days = [i for i in week_isos if "休息" not in plan.get(i, "")]
    done_cnt = sum(1 for i in train_days if data["plan_done"].get(i))
    st.progress(done_cnt / len(train_days) if train_days else 0,
                text=f"本周训练完成 {done_cnt} / {len(train_days)} 天")
