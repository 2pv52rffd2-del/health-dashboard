import calendar
import random
from datetime import date, timedelta

from modules.food_data import BUILTIN_FOODS

WEEKDAY_NAMES = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

# Jo姐 / 帕梅拉 风格的训练模板：weekday -> 候选训练列表
WORKOUT_TEMPLATE = {
    0: ["Jo姐 30分钟燃脂走", "Jo姐 40分钟有氧操", "Jo姐 30分钟踏步燃脂"],
    1: ["帕梅拉 15分钟臀腿 + 10分钟核心", "帕梅拉 20分钟臀腿", "帕梅拉 15分钟腹肌"],
    2: ["Jo姐 45分钟有氧舞蹈", "Jo姐 30分钟燃脂走 + 拉伸", "帕梅拉 15分钟HIIT"],
    3: ["帕梅拉 12分钟HIIT + 10分钟核心", "Jo姐 30分钟有氧操", "帕梅拉 15分钟全身燃脂"],
    4: ["Jo姐 30分钟燃脂走", "帕梅拉 20分钟有氧 + 拉伸", "Jo姐 40分钟有氧操"],
    5: ["帕梅拉 20分钟全身力量 + 拉伸", "帕梅拉 15分钟臀腿 + 15分钟核心", "Jo姐 30分钟有氧 + 帕梅拉 10分钟拉伸"],
    6: ["休息日 · 全身拉伸", "休息日", "散步30分钟 + 拉伸"],
}
PERIOD_WORKOUT = "经期 · 休息或轻度拉伸"
REST = "休息"


def period_day_sets(periods, cycle_length, period_length):
    """返回 (实际经期日期集合, 预测经期日期集合)，均为 ISO 字符串。"""
    actual, predicted = set(), set()
    today = date.today()
    for rec in periods:
        try:
            s = date.fromisoformat(rec["start"])
            e = date.fromisoformat(rec.get("end") or rec["start"])
        except ValueError:
            continue
        d = s
        while d <= e:
            actual.add(d.isoformat())
            d += timedelta(days=1)
        # 向后预测 6 个周期
        for k in range(1, 7):
            ps = s + timedelta(days=cycle_length * k)
            if ps > today + timedelta(days=200):
                break
            for i in range(period_length):
                predicted.add((ps + timedelta(days=i)).isoformat())
    predicted -= actual
    return actual, predicted


def generate_month_plan(year, month, actual_period, predicted_period):
    """每月初自动生成当月训练计划（确定性：同一个月生成结果一致）。"""
    rng = random.Random(f"workout-{year}-{month}")
    days_in_month = calendar.monthrange(year, month)[1]
    plan = {}
    for day in range(1, days_in_month + 1):
        d = date(year, month, day)
        iso = d.isoformat()
        if iso in actual_period or iso in predicted_period:
            plan[iso] = PERIOD_WORKOUT
        else:
            plan[iso] = rng.choice(WORKOUT_TEMPLATE[d.weekday()])
    return plan


# ---- 饮食计划：每餐候选组合（食物, 克数），热量按食物表实时计算 ----
BREAKFASTS = [
    ("燕麦牛奶碗 + 香蕉", [("燕麦片", 50), ("牛奶（全脂）", 250), ("香蕉", 100)]),
    ("全麦面包2片 + 鸡蛋2个 + 牛奶", [("全麦面包", 60), ("鸡蛋", 120), ("牛奶（全脂）", 250)]),
    ("红薯 + 鸡蛋 + 无糖豆浆", [("红薯", 200), ("鸡蛋", 60), ("豆浆", 300)]),
    ("玉米 + 鸡蛋 + 酸奶", [("玉米", 200), ("鸡蛋", 60), ("酸奶（无糖）", 200)]),
    ("燕麦片 + 鸡蛋 + 猕猴桃", [("燕麦片", 50), ("鸡蛋", 60), ("猕猴桃", 120)]),
    ("全麦面包 + 花生酱 + 牛奶", [("全麦面包", 60), ("花生酱（10g）", 20), ("牛奶（全脂）", 250)]),
    ("馒头 + 鸡蛋 + 豆浆", [("白馒头", 100), ("鸡蛋", 60), ("豆浆", 300)]),
]
LUNCHES = [
    ("糙米饭 + 鸡胸肉 + 西兰花", [("糙米饭", 200), ("鸡胸肉", 120), ("西兰花", 150)]),
    ("米饭 + 瘦牛肉 + 菠菜", [("米饭", 200), ("牛肉（瘦）", 100), ("菠菜", 150)]),
    ("米饭 + 虾 + 番茄炒蛋", [("米饭", 180), ("虾", 120), ("番茄", 150), ("鸡蛋", 60)]),
    ("糙米饭 + 三文鱼 + 生菜", [("糙米饭", 180), ("三文鱼", 120), ("生菜", 150)]),
    ("米饭 + 鸡腿（去皮） + 胡萝卜", [("米饭", 200), ("鸡腿（去皮）", 120), ("胡萝卜", 100)]),
    ("土豆 + 鸡胸肉 + 凉拌黄瓜", [("土豆", 200), ("鸡胸肉", 120), ("黄瓜", 150)]),
    ("米饭 + 豆腐 + 西兰花 + 虾", [("米饭", 180), ("豆腐", 150), ("西兰花", 100), ("虾", 80)]),
]
DINNERS = [
    ("玉米 + 鸡胸肉 + 菠菜", [("玉米", 150), ("鸡胸肉", 100), ("菠菜", 150)]),
    ("红薯 + 虾 + 凉拌生菜", [("红薯", 150), ("虾", 120), ("生菜", 150)]),
    ("糙米饭 + 瘦牛肉 + 西兰花", [("糙米饭", 150), ("牛肉（瘦）", 80), ("西兰花", 150)]),
    ("豆腐 + 鸡蛋 + 黄瓜", [("豆腐", 200), ("鸡蛋", 60), ("黄瓜", 150)]),
    ("土豆 + 三文鱼 + 菠菜", [("土豆", 150), ("三文鱼", 100), ("菠菜", 150)]),
    ("米饭 + 鸡腿（去皮） + 番茄", [("米饭", 150), ("鸡腿（去皮）", 100), ("番茄", 150)]),
    ("玉米 + 豆腐 + 胡萝卜", [("玉米", 150), ("豆腐", 150), ("胡萝卜", 100)]),
]
SNACKS = [
    ("苹果 + 坚果", [("苹果", 200), ("坚果（混合，10g）", 20)]),
    ("酸奶 + 蓝莓", [("酸奶（无糖）", 150), ("蓝莓", 100)]),
    ("香蕉 + 牛奶", [("香蕉", 100), ("牛奶（脱脂）", 250)]),
    ("草莓 + 酸奶", [("草莓", 200), ("酸奶（无糖）", 100)]),
    ("橙子 + 坚果", [("橙子", 200), ("坚果（混合，10g）", 20)]),
    ("猕猴桃 + 酸奶", [("猕猴桃", 120), ("酸奶（无糖）", 100)]),
    ("西瓜 + 酸奶", [("西瓜", 250), ("酸奶（无糖）", 100)]),
]

FOOD_MAP = BUILTIN_FOODS  # 自定义食物不参与计划，保证确定性


def combo_kcal(combo):
    return round(sum(FOOD_MAP[f][0] * g / 100 for f, g in combo[1]))


def week_plan_start(today=None):
    """每周六生成下一周的饮食计划：返回计划覆盖周的周一。"""
    today = today or date.today()
    last_saturday = today - timedelta(days=(today.weekday() - 5) % 7)
    return last_saturday + timedelta(days=2)


def generate_week_meal_plan(week_start):
    """生成周一到周日的饮食计划（确定性：同一周生成结果一致）。"""
    rng = random.Random(f"meal-{week_start.isoformat()}")
    breakfasts = BREAKFASTS[:]
    lunches = LUNCHES[:]
    dinners = DINNERS[:]
    snacks = SNACKS[:]
    rng.shuffle(breakfasts)
    rng.shuffle(lunches)
    rng.shuffle(dinners)
    rng.shuffle(snacks)
    plan = []
    for i in range(7):
        d = week_start + timedelta(days=i)
        b = breakfasts[i % len(breakfasts)]
        l = lunches[i % len(lunches)]
        dn = dinners[i % len(dinners)]
        s = snacks[i % len(snacks)]
        total = combo_kcal(b) + combo_kcal(l) + combo_kcal(dn) + combo_kcal(s)
        plan.append({
            "date": d.isoformat(),
            "weekday": WEEKDAY_NAMES[d.weekday()],
            "breakfast": b, "lunch": l, "dinner": dn, "snack": s,
            "total_kcal": total,
        })
    return plan


def build_calendar_html(year, month, cell_info):
    """生成月历 HTML。cell_info: {iso_date: {"workout": str, "tag": str}}，tag: period/predicted/done/today"""
    cal = calendar.Calendar(firstweekday=0)
    weeks = cal.monthdatescalendar(year, month)
    title = f"{year}年{month}月"
    html = [
        "<style>",
        ".cal-grid { border-collapse: collapse; width: 100%; table-layout: fixed; }",
        ".cal-grid th { background: #f0f2f6; padding: 6px 4px; font-size: 13px; border: 1px solid #e0e0e0; }",
        ".cal-cell { border: 1px solid #e0e0e0; height: 92px; vertical-align: top; padding: 4px; font-size: 12px; }",
        ".cal-num { font-weight: 600; color: #333; }",
        ".cal-other { background: #fafafa; color: #bbb; }",
        ".cal-today .cal-num { color: #ff4b4b; }",
        ".cal-today { outline: 2px solid #ff4b4b; outline-offset: -2px; }",
        ".cal-period { background: #ffe3ec; }",
        ".cal-predicted { background: #fff0f5; }",
        ".cal-done { background: #e8f7ee; }",
        ".cal-wk { margin-top: 3px; color: #555; line-height: 1.3; }",
        ".cal-done-flag { color: #2e8b57; }",
        "</style>",
        f"<h4 style='text-align:center;margin:4px 0 10px'>{title}</h4>",
        "<table class='cal-grid'><tr>" + "".join(f"<th>{w}</th>" for w in WEEKDAY_NAMES) + "</tr>",
    ]
    for week in weeks:
        html.append("<tr>")
        for d in week:
            in_month = d.month == month
            info = cell_info.get(d.isoformat(), {})
            classes = ["cal-cell"]
            if not in_month:
                classes.append("cal-other")
            if info.get("is_today"):
                classes.append("cal-today")
            if info.get("tag") == "period":
                classes.append("cal-period")
            elif info.get("tag") == "predicted":
                classes.append("cal-predicted")
            elif info.get("tag") == "done":
                classes.append("cal-done")
            parts = [f"<span class='cal-num'>{d.day}</span>"]
            wk = info.get("workout", "")
            if wk:
                flag = " <span class='cal-done-flag'>✅</span>" if info.get("done") else ""
                parts.append(f"<div class='cal-wk'>{wk}{flag}</div>")
            html.append(f"<td class='{' '.join(classes)}'>{''.join(parts)}</td>")
        html.append("</tr>")
    html.append("</table>")
    return "".join(html)
