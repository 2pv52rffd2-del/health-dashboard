from datetime import date, datetime

ACTIVITY_LEVELS = {
    "久坐（几乎不运动）": 1.2,
    "轻度活动（每周运动 1-3 次）": 1.375,
    "中度活动（每周运动 3-5 次）": 1.55,
    "高度活动（每周运动 6-7 次）": 1.725,
    "极高活动（体力劳动/专业训练）": 1.9,
}

MET_VALUES = {
    "跑步（8 km/h）": 8.0,
    "跑步（10 km/h）": 10.0,
    "快走（6 km/h）": 4.3,
    "游泳（中等强度）": 6.0,
    "力量训练": 5.0,
    "瑜伽": 3.0,
    "有氧操/健身操": 7.0,
    "跳绳": 11.0,
    "骑行（16 km/h）": 4.0,
    "羽毛球": 5.5,
    "篮球": 6.5,
    "爬山": 6.5,
    "舞蹈": 5.0,
    "椭圆机/划船机": 5.0,
}


def calc_bmi(weight_kg, height_cm):
    if not weight_kg or not height_cm:
        return None
    h = height_cm / 100
    return round(weight_kg / (h * h), 1)


def calc_age(birthdate):
    if not birthdate:
        return None
    try:
        bd = datetime.strptime(birthdate, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None
    today = date.today()
    age = today.year - bd.year - ((today.month, today.day) < (bd.month, bd.day))
    return age if age >= 0 else None


def calc_bmr(weight_kg, height_cm, age, gender):
    if not all([weight_kg, height_cm, age]) or not gender:
        return None
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    return round(base + 5 if gender == "男" else base - 161)


def calc_tdee(bmr, activity_level):
    if not bmr or not activity_level:
        return None
    return round(bmr * activity_level)


def calc_daily_budget(tdee, bmr, deficit=500):
    if not tdee:
        return None
    return max(tdee - deficit, bmr if bmr else tdee - deficit)


def calc_exercise_kcal(met, weight_kg, minutes):
    if not met or not weight_kg or not minutes:
        return None
    return round(met * weight_kg * minutes / 60)


def calc_weekly_loss_needed(current_weight, target_weight, target_date):
    """返回每周需要减重的 kg 数；目标日期无效或已过返回 None。"""
    if not current_weight or not target_weight or not target_date:
        return None
    try:
        td = datetime.strptime(target_date, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None
    days = (td - date.today()).days
    if days <= 0:
        return None
    return round((current_weight - target_weight) / (days / 7), 2)


def predict_next_period(last_start, cycle_length):
    if not last_start or not cycle_length:
        return None
    try:
        ls = datetime.strptime(last_start, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None
    from datetime import timedelta
    return (ls + timedelta(days=cycle_length)).isoformat()


def predict_ovulation(last_start, cycle_length):
    """排卵日 ≈ 下次月经前 14 天。"""
    nxt = predict_next_period(last_start, cycle_length)
    if not nxt:
        return None
    from datetime import timedelta
    return (datetime.strptime(nxt, "%Y-%m-%d").date() - timedelta(days=14)).isoformat()


if __name__ == "__main__":
    # 简单自测
    assert calc_bmi(60, 165) == 22.0
    assert calc_bmr(60, 165, 30, "女") == round(10 * 60 + 6.25 * 165 - 5 * 30 - 161)
    assert calc_tdee(1300, 1.375) == 1788
    assert calc_daily_budget(1788, 1300) == 1300  # 不低于 BMR
    assert calc_daily_budget(2500, 1300) == 2000
    assert calc_exercise_kcal(8.0, 60, 30) == 240
    nxt = predict_next_period("2026-11-01", 28)
    assert nxt == "2026-11-29", nxt
    assert predict_ovulation("2026-11-01", 28) == "2026-11-15"
    print("calculations 自测通过")
