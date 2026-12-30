"""
普惠公托（0–12 岁）财政成本精细化队列模型
=================================================
在项目 V2 人口模型（0–100 岁分性别单岁组队列）之上，按“单岁队列 × 分龄真实使用率 ×
分项单位成本 − 既有公办投入”测算 2026–2050 年全国纯新增财政净投入，并给出
分年达产预算、就业/女性劳动供给/税收回收与“正向循环”关键指标。

核心口径：
  - 0–2 岁：全日制普惠公托，使用率由家庭照护结构分段加总（不是全员入托）；
  - 3–5 岁：免费公办园 + 延时至 18:30，学费减免覆盖在园儿童，延时服务仅覆盖有需求的家庭；
  - 6–12 岁：课后服务（16:00–19:00）+ 寒暑假托管，按单岁年龄梯度递减；
  - 成本按 2025 年不变价；一二线城市约 ×1.5–1.8，全国均值已由城乡加权。
输出：
  data/childcare_cost_2026_2050.json
  data/childcare_cost_2026_2050.csv
"""

import csv
import json
import os
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))
import model_demographics as md

DATA_DIR = str(ROOT_DIR / "data")

# ==============================================================================
# 1. 参数与单位成本构建（2025 年不变价，万元/人/年）
# ==============================================================================

# 0–2 岁全日制公托：师生比 1:4.5，含五险一金的全口径教职工成本 9.2 万元/年
U3_COST_BUILD = {
    "staff_ratio": 4.5,
    "loaded_staff_cost": 9.2,
    "personnel": round(9.2 / 4.5, 3),   # 2.044
    "meals": 0.30,                       # 250 元/月
    "materials": 0.10,
    "facility_utilities": 0.20,
    "admin_insurance_training": 0.14,
}
U3_COST = round(
    U3_COST_BUILD["personnel"] + U3_COST_BUILD["meals"] + U3_COST_BUILD["materials"]
    + U3_COST_BUILD["facility_utilities"] + U3_COST_BUILD["admin_insurance_training"], 2
)  # 2.78 万元/年

# 0–2 岁家庭照护结构分段：份额 × 中性情景下的条件入托率
U3_SEGMENTS = [
    ("双职工·无祖辈全天照护", 0.20, 0.75),
    ("双职工·有祖辈部分帮带", 0.30, 0.28),
    ("单职工/全职父母", 0.30, 0.08),
    ("单亲/隔代/特殊困难", 0.08, 0.40),
    ("农村留守及其他", 0.12, 0.10),
]
U3_BASE_TAKEUP = sum(sh * tk for _, sh, tk in U3_SEGMENTS)  # 30.2%
U3_AGE_PROFILE = {0: 0.80, 1: 1.00, 2: 1.20}  # 越小越依赖家庭照护

# 3–5 岁：全口径成本 1.50 万元/年；现有财政拨款 0.80 + 家长缴费 0.60 + 缺口 0.10
PRE_COST_BUILD = {
    "staff_ratio": 9.0,
    "loaded_staff_cost": 9.8,
    "personnel": round(9.8 / 9.0, 3),   # 1.089
    "meals": 0.18,
    "materials": 0.10,
    "facility": 0.10,
    "admin": 0.03,
    "gross": 1.50,
    "existing_public_funding": 0.80,
    "current_parent_fee": 0.60,
    "operating_gap": 0.10,
    # 免费化后财政新增：替代家长缴费 0.60 + 补齐运行缺口 0.10 = 0.70 万元/在园儿童
    "free_tuition_increment": 0.70,
    "extended_hours_increment": 0.30,  # 延时 16:00–18:30，3 小时新增师资与耗材
}

# 6–12 岁：仅计入新增运营成本（校舍与在编教师已沉没）
SCH_COST_BUILD = {
    "term_after_school": 0.26,   # 16:00–19:00，约 3 小时/天，师生比 1:18
    "vacation_care": 0.18,       # 寒暑假约 10 周，师生比 1:15
}

# 中性情景单岁使用率：6–12 岁随年龄递减（高龄儿童可自主居家/结伴）
SCHOOL_TERM_RATE = {6: 0.65, 7: 0.63, 8: 0.60, 9: 0.54, 10: 0.48, 11: 0.42, 12: 0.34}
SCHOOL_VAC_RATE = {6: 0.50, 7: 0.48, 8: 0.45, 9: 0.38, 10: 0.32, 11: 0.27, 12: 0.18}

# 三档情景：核心差异来自家庭入托意愿/质量信任、学前在园率与延时/课后需求强度
SCENARIOS = {
    "conservative": {
        "label": "保守托底",
        "desc": "仅覆盖双职工刚需与已有公办基础，延时/课后按低意愿推进",
        "u3_factor": 0.70,
        "pre_enrollment": 0.86,
        "pre_extended_rate": 0.42,
        "school_factor": 0.75,
    },
    "neutral": {
        "label": "中性普惠（正向循环基准包）",
        "desc": "0–2 按家庭照护结构真实入托，3–5 免费公办+延时，6–12 按年龄梯度课后/假期托管",
        "u3_factor": 1.00,
        "pre_enrollment": 0.90,
        "pre_extended_rate": 0.55,
        "school_factor": 1.00,
    },
    "high": {
        "label": "高覆盖对标",
        "desc": "对标东亚高覆盖普惠体系，0–2 入托率与延时/课后覆盖显著提升",
        "u3_factor": 1.35,
        "pre_enrollment": 0.94,
        "pre_extended_rate": 0.70,
        "school_factor": 1.28,
    },
}

# 分年达产：2026 年起实施，2030 年达到目标覆盖（可按实际预算节奏调整）
RAMP = {2026: 0.30, 2027: 0.50, 2028: 0.70, 2029: 0.85}

# 宏观经济（2025 年不变价）：GDP 起点 134.9 万亿元，增速逐步下台阶
GDP_2025 = 134.9
GDP_GROWTH = {}
for _y in range(2026, 2051):
    if _y == 2026:
        _r = 0.045
    elif _y == 2027:
        _r = 0.042
    elif _y <= 2030:
        _r = 0.040 - (_y - 2028) * 0.002
    elif _y <= 2040:
        _r = max(0.028, 0.036 - (_y - 2030) * 0.001)
    else:
        _r = max(0.020, 0.028 - (_y - 2040) * 0.0008)
    GDP_GROWTH[_y] = _r

# 就业/税收回收参数（保守、静态，不含二次乘数）
JOB_PARAMS = {
    "u3_support_multiplier": 1.18,      # 保育员 + 餐饮/后勤/管理支持人员
    "pre_ext_support_multiplier": 1.15,
    "school_support_multiplier": 1.15,
    "full_day_hours": 8.0,
    "ext_hours": 3.0,
    "vacation_weeks": 10.0,
}
FEMALE_LFP_ENTRY = {   # 因获得可靠托育/课后照护而新增就业的母亲占对应参与儿童比例
    "u3": 0.12,
    "pre_ext": 0.03,
    "school_term": 0.018,
    "school_vac": 0.005,
}
GDP_PER_WORKER = 18.0       # 万元/人/年（2025 年 GDP / 就业人员 ≈ 18 万元）
TAX_GDP_RATIO = 0.16        # 一般公共预算收入 / GDP 的保守口径
SPENDING_MULTIPLIER = 1.30  # 公共服务支出乘数（基准；区间 1.1–1.5）
MULTIPLIER_LOW = 1.10
MULTIPLIER_HIGH = 1.50
# 财政口径参照：2025 年全国一般公共预算支出约 30 万亿元；四本账全口径约 50 万亿元
FISCAL_EXPENDITURE_YI = 300000.0       # 30 万亿元 = 300,000 亿元
FISCAL_EXPENDITURE_FOUR_YI = 500000.0  # 50 万亿元 = 500,000 亿元
GDP_2025_YI = 1349000.0                # 134.9 万亿元 = 1,349,000 亿元
FISCAL_SHARE_BASIS = "2025 年全国一般公共预算支出约 30 万亿元（静态口径）"

# 终身税收覆盖测算参数
LIFETIME = {
    "working_years": 40,
    "employment_rate": 0.75,
    "discount_rate": 0.03,
    "start_age": 25,
}


def u3_takeup(scen, age):
    spec = SCENARIOS[scen]
    return min(0.90, U3_BASE_TAKEUP * spec["u3_factor"] * U3_AGE_PROFILE[age])


def gdp_path():
    out = {2025: GDP_2025}
    g = GDP_2025
    for y in range(2026, 2051):
        g *= (1.0 + GDP_GROWTH[y])
        out[y] = g
    return out


GDP_PATH = gdp_path()


def compute_year(year, youth, scen):
    """youth: list of 13 floats (ages 0..12), millions."""
    spec = SCENARIOS[scen]
    youth = youth[:13]

    # ---- 0–2 岁 ----
    p_u3 = cost_u3 = 0.0
    u3_by_age = []
    for a in (0, 1, 2):
        pop = youth[a]
        rate = u3_takeup(scen, a)
        participants = pop * rate
        p_u3 += participants
        cost_u3 += participants * U3_COST * 100.0  # 百万人 × 万元 = 亿元
        u3_by_age.append({
            "age": a, "population_m": round(pop, 2), "takeup": round(rate, 3),
            "participants_m": round(participants, 2), "cost_yi": round(participants * U3_COST * 100.0, 1),
        })

    # ---- 3–5 岁 ----
    stock_pre = sum(youth[3:6])
    pre_enroll = spec["pre_enrollment"]
    pre_ext = spec["pre_extended_rate"]
    p_pre = stock_pre * pre_enroll
    p_pre_ext = p_pre * pre_ext
    cost_pre_tuition = p_pre * PRE_COST_BUILD["free_tuition_increment"] * 100.0
    cost_pre_ext = p_pre_ext * PRE_COST_BUILD["extended_hours_increment"] * 100.0
    cost_pre = cost_pre_tuition + cost_pre_ext

    # ---- 6–12 岁 ----
    p_term = p_vac = cost_sch = 0.0
    school_by_age = []
    mult = spec["school_factor"]
    for a in range(6, 13):
        pop = youth[a]
        rt = min(0.85, SCHOOL_TERM_RATE[a] * mult)
        rv = min(0.80, SCHOOL_VAC_RATE[a] * mult)
        pt, pv = pop * rt, pop * rv
        c = (pt * SCH_COST_BUILD["term_after_school"] + pv * SCH_COST_BUILD["vacation_care"]) * 100.0
        p_term += pt
        p_vac += pv
        cost_sch += c
        school_by_age.append({
            "age": a, "population_m": round(pop, 2),
            "term_rate": round(rt, 3), "vac_rate": round(rv, 3),
            "term_participants_m": round(pt, 2), "vac_participants_m": round(pv, 2),
            "cost_yi": round(c, 1),
        })

    stock = sum(youth)
    cost_total = cost_u3 + cost_pre + cost_sch

    # ---- 就业岗位（FTE）与女性劳动供给 ----
    jp = JOB_PARAMS
    jobs_m = (
        p_u3 * jp["u3_support_multiplier"] / U3_COST_BUILD["staff_ratio"]
        + p_pre_ext * (jp["ext_hours"] / jp["full_day_hours"]) / PRE_COST_BUILD["staff_ratio"] * jp["pre_ext_support_multiplier"]
        + p_term * (jp["ext_hours"] / jp["full_day_hours"]) / 18.0 * jp["school_support_multiplier"]
        + p_vac * (jp["vacation_weeks"] / 52.0) / 15.0 * jp["school_support_multiplier"]
    )  # millions of FTE
    female_new_m = (
        p_u3 * FEMALE_LFP_ENTRY["u3"]
        + p_pre_ext * FEMALE_LFP_ENTRY["pre_ext"]
        + p_term * FEMALE_LFP_ENTRY["school_term"]
        + p_vac * FEMALE_LFP_ENTRY["school_vac"]
    )
    female_gdp_yi = female_new_m * GDP_PER_WORKER * 100.0  # 百万人 × 万元/人 = 亿元
    tax_female_yi = female_gdp_yi * TAX_GDP_RATIO
    tax_spending_yi = cost_total * SPENDING_MULTIPLIER * TAX_GDP_RATIO
    tax_offset_yi = tax_female_yi + tax_spending_yi
    net_cost_yi = cost_total - tax_offset_yi

    ramp = RAMP.get(year, 1.0)
    gdp = GDP_PATH[year]

    return {
        "year": year,
        "scenario": scen,
        "stock_m": round(stock, 2),
        "stock_u3_m": round(sum(youth[:3]), 2),
        "stock_pre_m": round(stock_pre, 2),
        "stock_sch_m": round(sum(youth[6:13]), 2),
        "participants_u3_m": round(p_u3, 2),
        "participants_pre_enrolled_m": round(p_pre, 2),
        "participants_pre_ext_m": round(p_pre_ext, 2),
        "participants_term_m": round(p_term, 2),
        "participants_vac_m": round(p_vac, 2),
        "cost_u3_yi": round(cost_u3, 1),
        "cost_pre_yi": round(cost_pre, 1),
        "cost_pre_tuition_yi": round(cost_pre_tuition, 1),
        "cost_pre_ext_yi": round(cost_pre_ext, 1),
        "cost_sch_yi": round(cost_sch, 1),
        "cost_target_yi": round(cost_total, 1),
        "ramp": ramp,
        "cost_budget_yi": round(cost_total * ramp, 1),
        "cost_per_child_yuan": round(cost_total * 1e8 / (stock * 1e6), 0),
        "jobs_m": round(jobs_m, 3),
        "jobs_wan": round(jobs_m * 100.0, 0),
        "female_new_workers_wan": round(female_new_m * 100.0, 0),
        "female_gdp_yi": round(female_gdp_yi, 1),
        "tax_female_yi": round(tax_female_yi, 1),
        "tax_spending_yi": round(tax_spending_yi, 1),
        "tax_offset_yi": round(tax_offset_yi, 1),
        "net_cost_target_yi": round(net_cost_yi, 1),
        "jobs_budget_wan": round(jobs_m * 100.0 * ramp, 0),
        "female_new_workers_budget_wan": round(female_new_m * 100.0 * ramp, 0),
        "tax_offset_budget_yi": round(tax_offset_yi * ramp, 1),
        "net_cost_budget_yi": round(net_cost_yi * ramp, 1),
        "gdp_yi": round(gdp, 1),
        "pct_gdp_target": round(cost_total / (gdp * 10000.0), 5),
        "pct_gdp_budget": round(cost_total * ramp / (gdp * 10000.0), 5),
        "pct_gdp_net_target": round(net_cost_yi / (gdp * 10000.0), 5),
        "pct_gdp_net_budget": round(net_cost_yi * ramp / (gdp * 10000.0), 5),
        "gdp_uplift_multiplier_yi": round(cost_total * SPENDING_MULTIPLIER, 1),
        "gdp_uplift_total_yi": round(cost_total * SPENDING_MULTIPLIER + female_gdp_yi, 1),
        "gdp_uplift_total_budget_yi": round((cost_total * SPENDING_MULTIPLIER + female_gdp_yi) * ramp, 1),
        "pct_fiscal_target": round(cost_total / FISCAL_EXPENDITURE_YI, 5),
        "pct_fiscal_budget": round(cost_total * ramp / FISCAL_EXPENDITURE_YI, 5),
        "pct_fiscal_net_target": round(net_cost_yi / FISCAL_EXPENDITURE_YI, 5),
        "pct_fiscal_net_budget": round(net_cost_yi * ramp / FISCAL_EXPENDITURE_YI, 5),
        "pct_fiscal_four_target": round(cost_total / FISCAL_EXPENDITURE_FOUR_YI, 5),
        "pct_fiscal_four_net_target": round(net_cost_yi / FISCAL_EXPENDITURE_FOUR_YI, 5),
        "u3_by_age": u3_by_age,
        "school_by_age": school_by_age,
    }


def lifetime_metrics():
    """单个孩子 0–12 岁累计公托补贴 vs 终身税收贡献（毛口径）。"""
    u3_per_birth = sum(u3_takeup("neutral", a) * U3_COST for a in (0, 1, 2))
    pre_per_birth = 3.0 * SCENARIOS["neutral"]["pre_enrollment"] * (
        PRE_COST_BUILD["free_tuition_increment"]
        + PRE_COST_BUILD["extended_hours_increment"] * SCENARIOS["neutral"]["pre_extended_rate"]
    )
    sch_per_birth = sum(
        SCHOOL_TERM_RATE[a] * SCH_COST_BUILD["term_after_school"]
        + SCHOOL_VAC_RATE[a] * SCH_COST_BUILD["vacation_care"]
        for a in range(6, 13)
    )
    per_birth = u3_per_birth + pre_per_birth + sch_per_birth
    annual_tax = GDP_PER_WORKER * LIFETIME["employment_rate"] * TAX_GDP_RATIO
    undiscounted = annual_tax * LIFETIME["working_years"]
    pv_factor = sum(
        (1.0 + LIFETIME["discount_rate"]) ** (-t)
        for t in range(LIFETIME["start_age"], LIFETIME["start_age"] + LIFETIME["working_years"])
    )
    pv = annual_tax * pv_factor
    return {
        "u3_per_birth_wan": round(u3_per_birth, 2),
        "preschool_per_birth_wan": round(pre_per_birth, 2),
        "school_per_birth_wan": round(sch_per_birth, 2),
        "total_per_birth_wan": round(per_birth, 2),
        "lifetime_tax_undiscounted_wan": round(undiscounted, 1),
        "lifetime_tax_pv_wan": round(pv, 1),
        "cover_ratio_undiscounted": round(undiscounted / per_birth, 1),
        "cover_ratio_pv": round(pv / per_birth, 1),
    }


def _benefit_row(label, cost_yi, jobs_wan, female_wan, female_gdp_yi, net_cost_yi, gdp_yi):
    """年度流量收益与财政占比；乘数区间 1.1–1.5，税收/GDP 16%。"""
    female_tax = female_gdp_yi * TAX_GDP_RATIO
    mult_low = cost_yi * MULTIPLIER_LOW
    mult_mid = cost_yi * SPENDING_MULTIPLIER
    mult_high = cost_yi * MULTIPLIER_HIGH
    tax_low = mult_low * TAX_GDP_RATIO + female_tax
    tax_mid = mult_mid * TAX_GDP_RATIO + female_tax
    tax_high = mult_high * TAX_GDP_RATIO + female_tax
    return {
        "label": label,
        "cost_yi": round(cost_yi, 1),
        "pct_gdp": round(cost_yi / gdp_yi, 5),
        "pct_fiscal": round(cost_yi / FISCAL_EXPENDITURE_YI, 5),
        "pct_fiscal_four": round(cost_yi / FISCAL_EXPENDITURE_FOUR_YI, 5),
        "jobs_wan": round(jobs_wan, 0),
        "female_workers_wan": round(female_wan, 0),
        "female_gdp_yi": round(female_gdp_yi, 1),
        "multiplier_gdp_mid_yi": round(mult_mid, 1),
        "multiplier_gdp_range_yi": [round(mult_low, 1), round(mult_high, 1)],
        "total_gdp_uplift_mid_yi": round(mult_mid + female_gdp_yi, 1),
        "total_gdp_uplift_range_yi": [round(mult_low + female_gdp_yi, 1), round(mult_high + female_gdp_yi, 1)],
        "gdp_uplift_x_cost_mid": round((mult_mid + female_gdp_yi) / cost_yi, 2),
        "tax_offset_mid_yi": round(tax_mid, 1),
        "tax_offset_range_yi": [round(tax_low, 1), round(tax_high, 1)],
        "net_cost_mid_yi": round(cost_yi - tax_mid, 1),
        "net_cost_range_yi": [round(cost_yi - tax_high, 1), round(cost_yi - tax_low, 1)],
        "pct_fiscal_net_mid": round((cost_yi - tax_mid) / FISCAL_EXPENDITURE_YI, 5),
        "pct_gdp_net_mid": round((cost_yi - tax_mid) / gdp_yi, 5),
    }


def build_payload():
    base, youth_base = md.simulate_china("baseline", capture_youth=True)
    high, youth_high = md.simulate_china("high", capture_youth=True)

    years = list(range(2026, 2051))

    # 三情景目标年化成本（不叠加达产进度）与中性情景区间预算
    scenario_series = {}
    for scen in ("conservative", "neutral", "high"):
        scenario_series[scen] = [compute_year(y, youth_base[y], scen) for y in years]

    neutral_series = scenario_series["neutral"]

    # 正向循环：政策托底人口（TFR→1.05）vs 主航道人口，同一中性补贴口径
    policy_loop = []
    cum_base = cum_policy = cum_diff = 0.0
    cum_budget = cum_net = 0.0
    for y in years:
        r_base = neutral_series[y - 2026]
        r_pol = compute_year(y, youth_high[y], "neutral")
        diff = (r_pol["cost_target_yi"] - r_base["cost_target_yi"]) * r_base["ramp"]
        cum_base += r_base["cost_target_yi"] * r_base["ramp"]
        cum_policy += r_pol["cost_target_yi"] * r_pol["ramp"]
        cum_diff += diff
        cum_budget += r_base["cost_budget_yi"]
        cum_net += r_base["net_cost_target_yi"] * r_base["ramp"]
        policy_loop.append({
            "year": y,
            "extra_births_m": round(high[y]["births_m"] - base[y]["births_m"], 3),
            "cost_base_budget_yi": r_base["cost_budget_yi"],
            "cost_policy_budget_yi": round(r_pol["cost_target_yi"] * r_base["ramp"], 1),
            "extra_cost_budget_yi": round(diff, 1),
        })
    extra_births_total_m = sum(high[y]["births_m"] - base[y]["births_m"] for y in range(2026, 2051))
    lifetime = lifetime_metrics()
    lifetime["extra_births_2026_2050_m"] = round(extra_births_total_m, 2)
    lifetime["incremental_cost_per_extra_birth_wan"] = round(
        (cum_diff * 1e8) / (extra_births_total_m * 1e6) / 1e4, 2
    ) if extra_births_total_m else None
    lifetime["cumulative_budget_2026_2050_yi"] = round(cum_budget, 1)
    lifetime["cumulative_net_budget_2026_2050_yi"] = round(cum_net, 1)

    # 关键年份汇总
    key_years = [2026, 2027, 2028, 2029, 2030, 2035, 2040, 2045, 2050]
    key_rows = [neutral_series[y - 2026] for y in key_years]

    # 2026 细分参考
    y2026 = neutral_series[0]

    # 年度收益与财政占比（静态口径，按 2025 年一般公共预算支出约 30 万亿元）
    r26 = scenario_series["neutral"][0]
    r30 = next(r for r in scenario_series["neutral"] if r["year"] == 2030)
    r_high = scenario_series["high"][0]
    cap_scale = 10000.0 / r26["cost_target_yi"]
    benefit_scenarios = [
        _benefit_row("中性满覆盖（2026）", r26["cost_target_yi"], r26["jobs_wan"],
                     r26["female_new_workers_wan"], r26["female_gdp_yi"],
                     r26["net_cost_target_yi"], GDP_PATH[2026] * 10000.0),
        _benefit_row("中性达产峰值（2030）", r30["cost_target_yi"], r30["jobs_wan"],
                     r30["female_new_workers_wan"], r30["female_gdp_yi"],
                     r30["net_cost_target_yi"], GDP_PATH[2030] * 10000.0),
        _benefit_row("高覆盖对标（2026）", r_high["cost_target_yi"], r_high["jobs_wan"],
                     r_high["female_new_workers_wan"], r_high["female_gdp_yi"],
                     r_high["net_cost_target_yi"], GDP_PATH[2026] * 10000.0),
        _benefit_row("1 万亿元上限（中性结构线性放大，对照 2025 GDP）", 10000.0,
                     r26["jobs_wan"] * cap_scale, r26["female_new_workers_wan"] * cap_scale,
                     r26["female_gdp_yi"] * cap_scale, r26["net_cost_target_yi"] * cap_scale,
                     GDP_2025_YI),
    ]

    payload = {
        "meta": {
            "generated_by": "scripts/model_childcare.py",
            "base_year": 2025,
            "price_basis": "2025年不变价",
            "unit_cost_build": {
                "u3": U3_COST_BUILD,
                "preschool": PRE_COST_BUILD,
                "school_age": SCH_COST_BUILD,
            },
            "u3_segments": [
                {"name": name, "share": share, "neutral_takeup": tk}
                for name, share, tk in U3_SEGMENTS
            ],
            "u3_base_takeup": round(U3_BASE_TAKEUP, 4),
            "u3_age_profile": U3_AGE_PROFILE,
            "school_term_rate": SCHOOL_TERM_RATE,
            "school_vac_rate": SCHOOL_VAC_RATE,
            "scenarios": SCENARIOS,
            "ramp": RAMP,
            "macro": {
                "gdp_2025_yi": GDP_2025,
                "gdp_growth": GDP_GROWTH,
                "gdp_per_worker_wan": GDP_PER_WORKER,
                "tax_gdp_ratio": TAX_GDP_RATIO,
                "spending_multiplier": SPENDING_MULTIPLIER,
                "female_lfp_entry": FEMALE_LFP_ENTRY,
                "lifetime": LIFETIME,
            },
        },
        "key_years": key_rows,
        "scenarios_2026": {
            scen: scenario_series[scen][0] for scen in ("conservative", "neutral", "high")
        },
        "neutral_series": neutral_series,
        "policy_loop": policy_loop,
        "lifetime": lifetime,
        "benefit_scenarios": benefit_scenarios,
        "fiscal_reference": {
            "general_public_budget_yi": FISCAL_EXPENDITURE_YI,
            "four_accounts_yi": FISCAL_EXPENDITURE_FOUR_YI,
            "gdp_2025_yi": GDP_2025_YI,
            "multiplier_range": [MULTIPLIER_LOW, MULTIPLIER_HIGH],
            "tax_gdp_ratio": TAX_GDP_RATIO,
            "basis": FISCAL_SHARE_BASIS,
        },
        "y2026": y2026,
    }
    return payload


def write_outputs(payload):
    os.makedirs(DATA_DIR, exist_ok=True)
    json_path = os.path.join(DATA_DIR, "childcare_cost_2026_2050.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    csv_path = os.path.join(DATA_DIR, "childcare_cost_2026_2050.csv")
    fields = [
        "year", "stock_0_12_m", "stock_0_2_m", "stock_3_5_m", "stock_6_12_m",
        "participants_0_2_m", "participants_3_5_enrolled_m", "participants_3_5_ext_m",
        "participants_6_12_term_m", "participants_6_12_vac_m",
        "cost_0_2_yi", "cost_3_5_yi", "cost_6_12_yi", "cost_target_yi",
        "ramp", "cost_budget_yi", "pct_gdp_target", "pct_gdp_budget",
        "jobs_wan", "female_new_workers_wan", "tax_offset_yi", "net_cost_target_yi",
        "pct_gdp_net_target",
    ]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(fields)
        for r in payload["neutral_series"]:
            w.writerow([
                r["year"], r["stock_m"], r["stock_u3_m"], r["stock_pre_m"], r["stock_sch_m"],
                r["participants_u3_m"], r["participants_pre_enrolled_m"], r["participants_pre_ext_m"],
                r["participants_term_m"], r["participants_vac_m"],
                r["cost_u3_yi"], r["cost_pre_yi"], r["cost_sch_yi"], r["cost_target_yi"],
                r["ramp"], r["cost_budget_yi"], r["pct_gdp_target"], r["pct_gdp_budget"],
                r["jobs_wan"], r["female_new_workers_wan"], r["tax_offset_yi"],
                r["net_cost_target_yi"], r["pct_gdp_net_target"],
            ])
    return json_path, csv_path


def main():
    payload = build_payload()
    jp, cp = write_outputs(payload)
    print("=== 普惠公托（0–12 岁）精细化队列成本模型 ===")
    print(f"0–2 岁中性入托率 {U3_BASE_TAKEUP*100:.1f}%（按家庭结构分段） | 0–2 单孩成本 {U3_COST:.2f} 万/年")
    print("情景对比（2026 年满覆盖年化目标成本）：")
    for scen in ("conservative", "neutral", "high"):
        r = payload["scenarios_2026"][scen]
        print(f"  {SCENARIOS[scen]['label']}: {r['cost_target_yi']:.0f} 亿元 (GDP {r['pct_gdp_target']*100:.2f}%) | "
              f"0–2 参与 {r['participants_u3_m']*100:.0f} 万, 3–5 延时 {r['participants_pre_ext_m']*100:.0f} 万, "
              f"6–12 课后 {r['participants_term_m']*100:.0f} 万")
    print("中性方案分年预算（含达产进度）：")
    for r in payload["key_years"]:
        print(f"  {r['year']}: 目标 {r['cost_target_yi']:.0f} 亿 → 预算 {r['cost_budget_yi']:.0f} 亿 "
              f"({r['pct_gdp_budget']*100:.2f}% GDP) | 岗位 {r['jobs_wan']:.0f} 万 | "
              f"女性新增就业 {r['female_new_workers_wan']:.0f} 万 | 净成本 {r['net_cost_target_yi']:.0f} 亿")
    lt = payload["lifetime"]
    print(f"单孩 0–12 累计补贴 {lt['total_per_birth_wan']} 万元；终身税收现值 (3%) {lt['lifetime_tax_pv_wan']} 万元，"
          f"覆盖倍数 {lt['cover_ratio_pv']}×")
    print(f"政策托底 vs 主航道：2026–2050 多出生 {lt['extra_births_2026_2050_m']*100:.0f} 万人，"
          f"边际公托成本约 {lt['incremental_cost_per_extra_birth_wan']} 万元/人")
    print(f"2026–2050 累计预算 {lt['cumulative_budget_2026_2050_yi']:.0f} 亿元，"
          f"扣除静态税收回收后净预算 {lt['cumulative_net_budget_2026_2050_yi']:.0f} 亿元")
    print("=== 年度收益与财政占比（静态口径，2025 年一般公共预算支出约 30 万亿元）===")
    for b in payload["benefit_scenarios"]:
        print(f"  {b['label']}: {b['cost_yi']:.0f} 亿 | GDP {b['pct_gdp']*100:.2f}% | "
              f"占一般公共预算支出 {b['pct_fiscal']*100:.2f}% | 净成本 {b['net_cost_mid_yi']:.0f} 亿 "
              f"(占财政 {b['pct_fiscal_net_mid']*100:.2f}%) | 年度 GDP 带动 {b['total_gdp_uplift_mid_yi']:.0f} 亿 "
              f"({b['gdp_uplift_x_cost_mid']:.1f}×) | 税收回收 {b['tax_offset_mid_yi']:.0f} 亿 | 岗位 {b['jobs_wan']:.0f} 万")
    print("Wrote:", jp)
    print("Wrote:", cp)


if __name__ == "__main__":
    main()
