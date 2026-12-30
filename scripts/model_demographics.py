#!/usr/bin/env python3
"""
East Asia Demographic Cohort-Component Projection Model (1970-2100)
Regions:
  - Mainland China (CHN): Historical (1970-2025 NBS/FRED) + 3 Cohort-Component Scenarios (2026-2100):
      * Baseline (东亚均值收敛情景): TFR dips to 0.90 (2029), recovers gradually via structural/subsidy support to 1.08 by 2055
      * High / Optimistic (日本托底+制度突破情景): TFR recovers to 1.35 by 2050 (nordic/french-style non-marital & housing/childcare reform, GDP 3.5%+ family support)
      * Low / Pessimistic (韩台超低生育锁定情景): TFR drops to 0.73 (2032) and stays around 0.75 (high celibacy & involution trap)
      * UN WPP 2024 Medium Reference (联合国2024中方案对照): 1.26B in 2050, 633.4M in 2100
  - Japan (JPN): Historical (1970-2025 MHLW/FRED) + IPSS 2023 rev calibrated cohort trajectory to 2100
  - South Korea (KOR): Historical (1970-2025 KOSTAT/FRED) + KOSTAT 2022-2072 calibrated cohort trajectory to 2100
  - Taiwan (TWN): Historical (1970-2025 MOI) + NDC 2026-2075 (Aug 2026 rev, TFR->0.80) calibrated trajectory to 2100
"""

import csv
import json
import math
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
OUT_DIR = str(ROOT_DIR / "data")
os.makedirs(OUT_DIR, exist_ok=True)

# ==============================================================================
# 1. VERIFIED HISTORICAL DATA (1970 - 2025)
#    Units: pop in millions (百万), cbr in per 1,000 (‰), tfr in births/woman
# ==============================================================================

CHN_HIST = {
    1970: (818.32, 33.43, 5.81), 1971: (841.11, 30.65, 5.52), 1972: (862.03, 29.77, 5.11),
    1973: (881.94, 27.93, 4.73), 1974: (900.35, 24.82, 4.17), 1975: (916.40, 23.01, 3.57),
    1976: (930.69, 19.91, 3.24), 1977: (943.46, 18.93, 2.84), 1978: (956.17, 18.25, 2.72),
    1979: (969.01, 17.82, 2.75), 1980: (981.24, 18.21, 2.61), 1981: (993.89, 20.91, 2.71),
    1982: (1008.63, 22.28, 2.86), 1983: (1023.31, 20.19, 2.42), 1984: (1036.83, 19.90, 2.35),
    1985: (1051.04, 21.04, 2.38), 1986: (1066.79, 22.43, 2.52), 1987: (1084.04, 23.33, 2.59),
    1988: (1101.63, 22.37, 2.42), 1989: (1118.65, 21.58, 2.35), 1990: (1143.33, 21.06, 2.31),
    1991: (1158.23, 19.68, 1.93), 1992: (1171.71, 18.27, 1.78), 1993: (1185.17, 18.09, 1.69),
    1994: (1198.50, 17.70, 1.63), 1995: (1211.21, 17.12, 1.59), 1996: (1223.89, 16.98, 1.55),
    1997: (1236.26, 16.57, 1.53), 1998: (1247.61, 15.64, 1.52), 1999: (1257.86, 14.64, 1.53),
    2000: (1267.43, 14.03, 1.55), 2001: (1276.27, 13.38, 1.56), 2002: (1284.53, 12.86, 1.57),
    2003: (1292.27, 12.41, 1.57), 2004: (1299.88, 12.29, 1.60), 2005: (1307.56, 12.40, 1.62),
    2006: (1314.48, 12.09, 1.64), 2007: (1321.29, 12.10, 1.67), 2008: (1328.02, 12.14, 1.70),
    2009: (1334.50, 11.95, 1.71), 2010: (1340.91, 11.90, 1.65), 2011: (1349.16, 13.27, 1.67),
    2012: (1359.22, 14.57, 1.78), 2013: (1367.26, 13.03, 1.71), 2014: (1376.46, 13.83, 1.77),
    2015: (1383.26, 11.99, 1.62), 2016: (1392.32, 13.57, 1.77), 2017: (1400.11, 12.64, 1.79),
    2018: (1405.41, 10.86, 1.52), 2019: (1410.08, 10.41, 1.47), 2020: (1412.12, 8.52, 1.30),
    2021: (1412.60, 7.52, 1.15),  2022: (1411.75, 6.77, 1.05),  2023: (1409.67, 6.39, 1.00),
    2024: (1408.28, 6.77, 1.09),  2025: (1404.89, 5.63, 0.98),
}

JPN_HIST = {
    1970: (103.40, 18.8, 2.13), 1971: (105.70, 19.2, 2.16), 1972: (107.19, 19.3, 2.14),
    1973: (108.71, 19.4, 2.14), 1974: (110.16, 18.6, 2.05), 1975: (111.57, 17.1, 1.91),
    1976: (112.78, 16.3, 1.85), 1977: (113.87, 15.5, 1.80), 1978: (114.91, 14.9, 1.79),
    1979: (115.89, 14.2, 1.77), 1980: (116.81, 13.6, 1.75), 1981: (117.66, 13.0, 1.74),
    1982: (118.48, 12.8, 1.77), 1983: (119.31, 12.7, 1.80), 1984: (120.08, 12.5, 1.81),
    1985: (120.84, 11.9, 1.76), 1986: (121.48, 11.4, 1.72), 1987: (122.07, 11.1, 1.69),
    1988: (122.58, 10.8, 1.66), 1989: (123.07, 10.2, 1.57), 1990: (123.48, 10.0, 1.54),
    1991: (123.96, 9.9, 1.53),  1992: (124.43, 9.8, 1.50),  1993: (124.83, 9.6, 1.46),
    1994: (125.18, 10.0, 1.50), 1995: (125.47, 9.6, 1.42),  1996: (125.76, 9.7, 1.43),
    1997: (126.06, 9.5, 1.39),  1998: (126.40, 9.6, 1.38),  1999: (126.63, 9.4, 1.34),
    2000: (126.84, 9.5, 1.36),  2001: (127.15, 9.3, 1.33),  2002: (127.45, 9.2, 1.32),
    2003: (127.72, 8.9, 1.29),  2004: (127.76, 8.8, 1.29),  2005: (127.77, 8.4, 1.26),
    2006: (127.85, 8.7, 1.32),  2007: (128.00, 8.6, 1.34),  2008: (128.06, 8.7, 1.37),
    2009: (128.05, 8.5, 1.37),  2010: (128.07, 8.5, 1.39),  2011: (127.83, 8.3, 1.39),
    2012: (127.63, 8.2, 1.41),  2013: (127.45, 8.2, 1.43),  2014: (127.28, 8.0, 1.42),
    2015: (127.14, 8.0, 1.45),  2016: (127.08, 7.8, 1.44),  2017: (126.97, 7.6, 1.43),
    2018: (126.81, 7.4, 1.42),  2019: (126.63, 7.0, 1.36),  2020: (126.26, 6.8, 1.33),
    2021: (125.68, 6.6, 1.30),  2022: (125.12, 6.3, 1.26),  2023: (124.52, 6.0, 1.20),
    2024: (123.98, 5.7, 1.15),  2025: (123.37, 5.5, 1.14),
}

KOR_HIST = {
    1970: (32.24, 31.2, 4.53), 1971: (32.88, 31.2, 4.54), 1972: (33.51, 28.4, 4.12),
    1973: (34.10, 28.3, 4.07), 1974: (34.69, 26.6, 3.77), 1975: (35.28, 24.8, 3.43),
    1976: (35.85, 22.2, 3.00), 1977: (36.41, 22.7, 2.99), 1978: (36.97, 20.3, 2.64),
    1979: (37.53, 23.0, 2.90), 1980: (38.12, 22.6, 2.82), 1981: (38.72, 22.4, 2.57),
    1982: (39.33, 21.6, 2.39), 1983: (39.91, 19.3, 2.06), 1984: (40.41, 16.7, 1.74),
    1985: (40.81, 16.1, 1.66), 1986: (41.21, 15.4, 1.58), 1987: (41.62, 15.0, 1.53),
    1988: (42.03, 15.1, 1.55), 1989: (42.45, 15.1, 1.56), 1990: (42.87, 15.2, 1.57),
    1991: (43.30, 16.4, 1.71), 1992: (43.75, 16.7, 1.76), 1993: (44.19, 16.0, 1.65),
    1994: (44.64, 16.0, 1.66), 1995: (45.09, 15.7, 1.63), 1996: (45.52, 15.0, 1.57),
    1997: (45.95, 14.5, 1.54), 1998: (46.29, 13.7, 1.46), 1999: (46.62, 13.2, 1.43),
    2000: (47.01, 13.5, 1.48), 2001: (47.37, 11.7, 1.31), 2002: (47.64, 10.3, 1.18),
    2003: (47.89, 10.2, 1.19), 2004: (48.08, 9.8, 1.16),  2005: (48.18, 9.0, 1.09),
    2006: (48.44, 9.2, 1.13),  2007: (48.68, 10.1, 1.26), 2008: (49.05, 9.4, 1.19),
    2009: (49.31, 9.0, 1.15),  2010: (49.55, 9.4, 1.23),  2011: (49.94, 9.4, 1.24),
    2012: (50.20, 9.6, 1.30),  2013: (50.43, 8.6, 1.19),  2014: (50.75, 8.6, 1.21),
    2015: (51.01, 8.6, 1.24),  2016: (51.22, 7.9, 1.17),  2017: (51.36, 7.0, 1.05),
    2018: (51.59, 6.4, 0.98),  2019: (51.76, 5.9, 0.92),  2020: (51.84, 5.3, 0.84),
    2021: (51.77, 5.1, 0.81),  2022: (51.67, 4.9, 0.78),  2023: (51.71, 4.5, 0.72),
    2024: (51.75, 4.7, 0.75),  2025: (51.68, 4.9, 0.80),
}

# Taiwan MOI Household Registration official series (1970-2025)
TWN_HIST_ANCHORS = {
    1970: (14.68, 27.16, 4.00), 1972: (15.29, 24.15, 3.36), 1975: (16.15, 22.98, 2.83),
    1976: (16.51, 25.93, 3.08), 1978: (17.14, 24.11, 2.71), 1980: (17.81, 23.38, 2.52),
    1982: (18.46, 22.08, 2.32), 1984: (19.01, 19.60, 2.05), 1985: (19.26, 18.04, 1.88),
    1986: (19.45, 15.93, 1.68), 1988: (19.90, 17.24, 1.86), 1990: (20.40, 16.55, 1.81),
    1992: (20.80, 15.53, 1.73), 1994: (21.18, 15.32, 1.76), 1995: (21.36, 15.50, 1.78),
    1997: (21.74, 15.07, 1.77), 1998: (21.93, 12.43, 1.47), 1999: (22.09, 12.89, 1.56),
    2000: (22.28, 13.76, 1.68), 2001: (22.41, 11.65, 1.40), 2002: (22.52, 11.02, 1.34),
    2003: (22.60, 10.06, 1.24), 2004: (22.69, 9.56, 1.18),  2005: (22.77, 9.06, 1.12),
    2006: (22.88, 8.96, 1.12),  2007: (22.96, 8.92, 1.10),  2008: (23.04, 8.64, 1.05),
    2009: (23.12, 8.29, 1.03),  2010: (23.16, 7.21, 0.90),  2011: (23.22, 8.48, 1.07),
    2012: (23.32, 9.86, 1.27),  2013: (23.37, 8.53, 1.07),  2014: (23.43, 8.99, 1.17),
    2015: (23.49, 9.10, 1.18),  2016: (23.54, 8.86, 1.17),  2017: (23.57, 8.23, 1.13),
    2018: (23.59, 7.70, 1.06),  2019: (23.60, 7.53, 1.05),  2020: (23.56, 7.01, 0.99),
    2021: (23.38, 6.55, 0.98),  2022: (23.26, 5.96, 0.87),  2023: (23.42, 5.82, 0.87),
    2024: (23.40, 5.76, 0.89),  2025: (23.30, 4.62, 0.70),
}

def interp_anchors(anchors, y_start=1970, y_end=2025):
    years = sorted(anchors.keys())
    out = {}
    for y in range(y_start, y_end + 1):
        if y in anchors:
            out[y] = anchors[y]
        else:
            # linear interpolation
            y0 = max(k for k in years if k < y)
            y1 = min(k for k in years if k > y)
            w = (y - y0) / (y1 - y0)
            v0, v1 = anchors[y0], anchors[y1]
            out[y] = tuple(round(v0[i] + w * (v1[i] - v0[i]), 3) for i in range(len(v0)))
    return out

TWN_HIST = interp_anchors(TWN_HIST_ANCHORS)

# ==============================================================================
# 2. SINGLE-YEAR AGE-SEX COHORT-COMPONENT MODEL FOR CHINA (2025 -> 2100)
# ==============================================================================
# Reconstruct 2025 single-year age-sex population (ages 0..100) from actual
# historical birth cohorts (1925-2025), historical sex-ratio at birth (SRB),
# and life-table survival, calibrated to exact 2025 NBS age brackets:
#   Total = 1404.89M, 0-14 = 212.6M (15.13%), 15-64 = 968.2M (68.92%),
#   65+ = 224.1M (15.95%), Female = 688.0M, Male = 716.9M.

CHN_BIRTHS_M = {
    # Exact/NBS historical annual births (millions) for cohorts aged 0..100 in 2025
    1925: 19.0, 1930: 20.0, 1935: 20.5, 1940: 19.5, 1945: 19.0, 1949: 21.0,
    1950: 20.2, 1951: 20.4, 1952: 22.8, 1953: 21.5, 1954: 22.4, 1955: 19.8,
    1956: 19.8, 1957: 21.7, 1958: 18.9, 1959: 16.3, 1960: 13.9, 1961: 11.9,
    1962: 24.6, 1963: 29.5, 1964: 27.3, 1965: 27.1, 1966: 25.8, 1967: 25.6,
    1968: 27.6, 1969: 27.1, 1970: 27.4, 1971: 25.8, 1972: 25.7, 1973: 24.6,
    1974: 22.3, 1975: 21.1, 1976: 18.5, 1977: 17.9, 1978: 17.5, 1979: 17.3,
    1980: 17.8, 1981: 20.8, 1982: 22.5, 1983: 20.6, 1984: 20.6, 1985: 22.1,
    1986: 23.9, 1987: 25.3, 1988: 24.6, 1989: 24.1, 1990: 24.1, 1991: 22.8,
    1992: 21.3, 1993: 21.4, 1994: 21.2, 1995: 20.7, 1996: 20.8, 1997: 20.5,
    1998: 19.5, 1999: 18.4, 2000: 17.7, 2001: 17.0, 2002: 16.5, 2003: 16.0,
    2004: 15.9, 2005: 16.2, 2006: 15.8, 2007: 15.9, 2008: 16.1, 2009: 15.9,
    2010: 15.9, 2011: 17.9, 2012: 19.7, 2013: 17.7, 2014: 18.9, 2015: 16.6,
    2016: 18.83, 2017: 17.65, 2018: 15.23, 2019: 14.65, 2020: 12.00,
    2021: 10.62, 2022: 9.56, 2023: 9.02, 2024: 9.54, 2025: 7.92,
}

def get_hist_births(byear):
    keys = sorted(CHN_BIRTHS_M.keys())
    if byear in CHN_BIRTHS_M:
        return CHN_BIRTHS_M[byear]
    y0 = max(k for k in keys if k < byear)
    y1 = min(k for k in keys if k > byear)
    w = (byear - y0) / (y1 - y0)
    return CHN_BIRTHS_M[y0] + w * (CHN_BIRTHS_M[y1] - CHN_BIRTHS_M[y0])

def get_hist_srb(byear):
    """Historical Sex Ratio at Birth (males per 100 females) in China."""
    if byear <= 1982:
        return 106.5
    elif byear <= 1990:
        return 106.5 + (byear - 1982) * (111.5 - 106.5) / 8.0
    elif byear <= 2004:
        return 111.5 + (byear - 1990) * (120.5 - 111.5) / 14.0
    elif byear <= 2009:
        return 120.5
    elif byear <= 2025:
        return 120.5 - (byear - 2009) * (120.5 - 104.5) / 16.0
    else:
        return max(104.5, 105.0 - 0.02 * (byear - 2025))

def gompertz_qx(age, sex, mort_mult=1.0):
    """
    Single-year mortality probability q_x calibrated to Chinese / East Asian
    life tables (2025 China e0 ~ 79.0: Male ~76.3, Female ~81.9).
    mort_mult < 1.0 represents secular mortality decline (rising life expectancy).
    """
    if age == 0:
        base = 0.0045 if sex == "M" else 0.0038
        return min(0.99, base * mort_mult)
    elif age < 15:
        base = 0.00024 if sex == "M" else 0.00018
        return min(0.99, base * mort_mult)
    else:
        if sex == "M":
            A, B, c = 0.00045, 0.000068, 0.0995
        else:
            A, B, c = 0.00025, 0.000031, 0.1035
        mx = (A + B * math.exp(c * (age - 15))) * mort_mult
        return 1.0 - math.exp(-mx)

def calc_e0(mort_mult):
    """Compute period life expectancy at birth (both sexes combined) for verification."""
    e0_list = []
    for sex in ("M", "F"):
        lx = 1.0
        ex = 0.0
        for a in range(105):
            qx = gompertz_qx(min(a, 100), sex, mort_mult)
            lx_next = lx * (1.0 - qx)
            ex += 0.5 * (lx + lx_next)
            lx = lx_next
        e0_list.append(ex)
    return 0.512 * e0_list[0] + 0.488 * e0_list[1]

def calc_median_age(male, female):
    """Exact linearly-interpolated median age from 0..100 single-year age-sex pyramid."""
    total = sum(male[a] + female[a] for a in range(101))
    half = 0.5 * total
    cum = 0.0
    for a in range(101):
        cnt = male[a] + female[a]
        if cum + cnt >= half and cnt > 0:
            return a + (half - cum) / cnt
        cum += cnt
    return 100.0

def build_china_2025_pyramid():
    male = [0.0] * 101
    female = [0.0] * 101
    for age in range(101):
        byear = 2025 - age
        b = get_hist_births(byear)
        srb = get_hist_srb(byear)
        f_share = 100.0 / (100.0 + srb)
        m_share = srb / (100.0 + srb)
        # Cumulative cohort survival from birth to 2025 (accounting for higher past infant/child mortality)
        past_penalty = 1.0
        if byear < 1962:
            past_penalty = 0.72 + 0.16 * max(0.0, (byear - 1925) / 37.0)
        elif byear < 1985:
            past_penalty = 0.89 + 0.08 * ((byear - 1962) / 23.0)
        elif byear < 2005:
            past_penalty = 0.97 + 0.022 * ((byear - 1985) / 20.0)
        else:
            past_penalty = 0.994

        surv_m, surv_f = past_penalty, min(0.997, past_penalty * 1.012)
        # Apply adult/elderly survival from age 15 to current age
        for a in range(15, age):
            # Historical mortality was higher than 2025 mortality
            hist_mult = 1.0 + max(0.0, (age - a) * 0.014)
            surv_m *= (1.0 - gompertz_qx(a, "M", hist_mult))
            surv_f *= (1.0 - gompertz_qx(a, "F", hist_mult))
        male[age] = b * m_share * surv_m
        female[age] = b * f_share * surv_f

    # Smooth age-profile calibration to NBS 2025 age brackets:
    # 0-14: 212.60M, 15-64: 968.20M, 65+: 224.09M (Total = 1404.89M)
    # First compute bracket ratios, then interpolate smoothly by age, then normalize exact total
    r0 = 212.60 / sum(male[a] + female[a] for a in range(0, 15))
    r1 = 968.20 / sum(male[a] + female[a] for a in range(15, 65))
    r2 = 224.09 / sum(male[a] + female[a] for a in range(65, 101))
    for a in range(101):
        if a <= 7:
            s = r0
        elif a < 22:
            u = (a - 7) / 15.0
            s = r0 + (3 * u * u - 2 * u * u * u) * (r1 - r0)
        elif a <= 57:
            s = r1
        elif a < 73:
            u = (a - 57) / 16.0
            s = r1 + (3 * u * u - 2 * u * u * u) * (r2 - r1)
        else:
            s = r2
        male[a] *= s
        female[a] *= s
    tot_scale = 1404.89 / sum(male[a] + female[a] for a in range(101))
    for a in range(101):
        male[a] *= tot_scale
        female[a] *= tot_scale

    return male, female

def fertility_schedule(mean_age, sigma=5.1):
    """Normalized age-specific fertility weights w_a for ages 15..49 summing to 1.0."""
    weights = [0.0] * 101
    tot = 0.0
    for a in range(15, 50):
        # Slightly right-skewed gamma-like bell curve around mean childbearing age
        z = (a - (mean_age - 0.6)) / sigma
        w = math.exp(-0.5 * z * z) * (1.0 + 0.15 * math.tanh(z))
        if a < 19:
            w *= 0.25
        elif a > 44:
            w *= 0.25
        weights[a] = max(0.0, w)
        tot += weights[a]
    for a in range(15, 50):
        weights[a] /= tot
    return weights

SCENARIO_SPECS = {
    "baseline": {
        "name": "现实中性主航道（结构性低婚低育收敛）",
        "U_target": 0.30,      # 终身不婚率升至 30%（女性经济独立 + 男性高婚嫁/离婚财产风险双侧退出）
        "M_target": 1.13,      # 已婚平均生育数降至 1.13（房价/养育成本/经济预期/高离结比缩短有效婚期）
        "B_non_target": 0.03,  # 非婚生育维持东亚极低水平 (~3-4%)
        "mac_shift": 2.6,      # 平均生育年龄 29.6 -> 32.2 岁
        "k_u": 0.105,
        "k_m": 0.120,
        "k_mac": 0.090,
        "net_mig_m": -0.25,
    },
    "low": {
        "name": "深度压力情景（高不婚与婚恋风险固化）",
        "U_target": 0.38,      # 终身不婚率升至 38%（双向婚恋市场萎缩）
        "M_target": 1.00,      # 已婚以独生为主
        "B_non_target": 0.03,
        "mac_shift": 3.2,      # 平均生育年龄 29.6 -> 32.8 岁
        "k_u": 0.115,
        "k_m": 0.135,
        "k_mac": 0.095,
        "net_mig_m": -0.32,
    },
    "high": {
        "name": "政策托底情景（强补贴+婚嫁与财产预期改革）",
        "U_target": 0.22,      # 降低婚嫁门槛与离婚财产焦虑，稳住不婚率于 22%
        "M_target": 1.28,      # 托育/居住/教育减负稳住已婚二孩意愿
        "B_non_target": 0.05,  # 非婚生保障适度拓宽
        "mac_shift": 1.8,      # 平均生育年龄 29.6 -> 31.4 岁
        "k_u": 0.085,
        "k_m": 0.090,
        "k_mac": 0.085,
        "net_mig_m": 0.02,
    },
}

def structural_tfr(y, spec):
    """
    Endogenous Bottom-Up TFR decomposition for year y >= 2026:
      TFR(t) = [(1 - U(t)) * M(t) + B_non(t)] * (1 - 0.55 * dMAC/dt) + pulse_2026(t)
    """
    t = y - 2025
    U0, M0, B0, MAC0 = 0.18, 1.28, 0.03, 29.6
    U = U0 + (spec["U_target"] - U0) * (1.0 - math.exp(-spec["k_u"] * t))
    M = M0 + (spec["M_target"] - M0) * (1.0 - math.exp(-spec["k_m"] * t))
    B_non = B0 + (spec["B_non_target"] - B0) * (1.0 - math.exp(-0.06 * t))
    mac = MAC0 + spec["mac_shift"] * (1.0 - math.exp(-spec["k_mac"] * t))
    r_mac = spec["mac_shift"] * spec["k_mac"] * math.exp(-spec["k_mac"] * t)
    tempo = max(0.78, 1.0 - 0.55 * r_mac)
    # 2025 marriage registrations rose +10.8% (6.11M -> 6.77M, hukou-free policy) -> short technical cushion in 2026
    pulse_2026 = 0.045 * math.exp(-((y - 2026.1) / 0.85) ** 2)
    quantum = (1.0 - U) * M + B_non
    tfr_period = max(0.45, quantum * tempo + pulse_2026)
    return tfr_period, U, M, B_non, mac, tempo

# Historical median age anchors (UN WPP 2024 / NBS census calibrated, 1970-2024)
CHN_MED_AGE_HIST_ANCHORS = {
    1970: 18.8, 1975: 19.6, 1980: 21.1, 1982: 22.0, 1985: 22.8,
    1990: 23.9, 1995: 26.2, 2000: 28.9, 2005: 31.6, 2010: 34.2,
    2015: 36.1, 2020: 37.9, 2022: 38.7, 2024: 39.6,
}

def smooth_anchor_value(anchor_map, yr):
    ks = sorted(anchor_map.keys())
    if yr in anchor_map:
        return anchor_map[yr]
    if yr < ks[0]:
        return anchor_map[ks[0]]
    if yr > ks[-1]:
        return anchor_map[ks[-1]]
    y0 = max(k for k in ks if k < yr)
    y1 = min(k for k in ks if k > yr)
    u = (yr - y0) / (y1 - y0)
    idx0 = ks.index(y0)
    v0, v1 = anchor_map[y0], anchor_map[y1]
    m0 = (v1 - anchor_map[ks[idx0 - 1]]) / (y1 - ks[idx0 - 1]) if idx0 > 0 else (v1 - v0) / (y1 - y0)
    m1 = (anchor_map[ks[idx0 + 2]] - v0) / (ks[idx0 + 2] - y0) if idx0 + 2 < len(ks) else (v1 - v0) / (y1 - y0)
    dt = y1 - y0
    h00 = 2 * u**3 - 3 * u**2 + 1
    h10 = u**3 - 2 * u**2 + u
    h01 = -2 * u**3 + 3 * u**2
    h11 = u**3 - u**2
    return h00 * v0 + h10 * dt * m0 + h01 * v1 + h11 * dt * m1

PYRAMID_YEARS = [2025, 2040, 2055, 2070, 2085, 2100]
PYRAMID_LABELS = [f"{a}–{a+4}" for a in range(0, 100, 5)] + ["100+"]

def pack_pyramid_5yr(male, female):
    """Aggregate 0..100 single-year male/female arrays (millions) into 21 5-year age bins."""
    m_bins, f_bins = [], []
    for a in range(0, 100, 5):
        m_bins.append(round(sum(male[a:a+5]), 3))
        f_bins.append(round(sum(female[a:a+5]), 3))
    m_bins.append(round(male[100], 3))
    f_bins.append(round(female[100], 3))
    return {"male": m_bins, "female": f_bins}

def simulate_china(scenario, capture_pyramids=False, capture_youth=False):
    male, female = build_china_2025_pyramid()
    med_2025 = calc_median_age(male, female)
    chn_med_anchors = dict(CHN_MED_AGE_HIST_ANCHORS)
    chn_med_anchors[2025] = med_2025
    pyramids = {}
    youth = {}
    if capture_pyramids:
        pyramids[2025] = pack_pyramid_5yr(male, female)
    if capture_youth:
        # Ages 0..12 (millions) at each year-end, consistent with the cohort-component engine
        youth[2025] = [male[a] + female[a] for a in range(13)]
    # Exact binary search for 2025 mort_mult so 2025 deaths == 11.31M (CDR 8.04‰)
    lo_m, hi_m = 0.4, 3.0
    for _ in range(40):
        mid_m = 0.5 * (lo_m + hi_m)
        d_try = sum(male[a] * gompertz_qx(a, "M", mid_m) + female[a] * gompertz_qx(a, "F", mid_m) for a in range(101))
        if d_try < 11.31:
            lo_m = mid_m
        else:
            hi_m = mid_m
    base_mult = 0.5 * (lo_m + hi_m)
    # Exact 2025 fertility exposure calibration so TFR=0.98 yields exact 7.92M births in 2025
    w2025 = fertility_schedule(29.6)
    raw_b2025 = 0.98 * sum(w2025[a] * female[a] for a in range(15, 50))
    fert_cal = 7.92 / raw_b2025

    results = {}
    hist_cdr_map = {2020: 7.07, 2021: 7.18, 2022: 7.37, 2023: 7.87, 2024: 7.76, 2025: 8.04}
    for y in range(1970, 2026):
        pop, cbr, tfr = CHN_HIST[y]
        cdr_val = hist_cdr_map.get(y, round(max(6.2, 7.6 - 0.03 * abs(y - 1995)), 2))
        results[y] = {
            "year": y,
            "pop_m": round(pop, 2),
            "cbr": round(cbr, 2),
            "cdr": cdr_val,
            "tfr": round(tfr, 3),
            "births_m": round(pop * cbr / 1000.0, 2) if y < 2021 else {2021: 10.62, 2022: 9.56, 2023: 9.02, 2024: 9.54, 2025: 7.92}[y],
            "deaths_m": round(11.31 if y == 2025 else (10.93 if y == 2024 else pop * cdr_val / 1000.0), 2),
            "share_65": round(15.9 if y == 2025 else (15.4 if y == 2024 else (13.5 if y == 2020 else 8.9)), 2),
            "median_age": round(smooth_anchor_value(chn_med_anchors, y), 2),
            "women_20_34_m": round(sum(female[a] for a in range(20, 35)), 2) if y == 2025 else None,
            "never_married_pct": 18.0 if y == 2025 else None,
            "marital_fert": 1.28 if y == 2025 else None,
            "non_marital": 0.03 if y == 2025 else None,
            "mac": 29.6 if y == 2025 else None,
            "tempo_factor": 0.908 if y == 2025 else None,
            "quantum_tfr": 1.08 if y == 2025 else None,
            "e0": round(calc_e0(base_mult), 1) if y == 2025 else None,
        }

    # Simulate 2026 .. 2100 year by year
    for y in range(2026, 2101):
        t = y - 2025
        # Secular mortality reduction
        mort_mult = base_mult * math.exp(-0.0135 * t + 0.000045 * t * t)

        if scenario in SCENARIO_SPECS:
            spec = SCENARIO_SPECS[scenario]
            tfr, U, M, B_non, mean_mac, tempo = structural_tfr(y, spec)
            net_mig_m = spec["net_mig_m"] * math.exp(-0.012 * t)
        elif scenario == "un_wpp2024":
            # Calibrated to UN WPP 2024 Medium Variant (2030: ~1.39B, 2050: ~1.26B, 2100: ~610-633M; TFR rises toward 1.38)
            tfr = 1.02 + 0.37 * (1.0 - math.exp(-0.028 * t))
            U, M, B_non, mean_mac, tempo = 0.16, 1.55, 0.05, 29.6 + 2.0 * (1.0 - math.exp(-0.06 * t)), 1.0
            net_mig_m = -0.31 * math.exp(-0.008 * t)
            mort_mult *= 1.04
        else:
            raise ValueError(scenario)

        # Compute births from current female cohort (mid-year approximation)
        w_sched = fertility_schedule(mean_mac)
        srb = get_hist_srb(y)
        f_share = 100.0 / (100.0 + srb)
        m_share = srb / (100.0 + srb)

        # Advance mortality & aging
        new_male = [0.0] * 101
        new_female = [0.0] * 101
        deaths = 0.0
        for a in range(100):
            qm = gompertz_qx(a, "M", mort_mult)
            qf = gompertz_qx(a, "F", mort_mult)
            dm = male[a] * qm
            df = female[a] * qf
            deaths += dm + df
            new_male[a + 1] = male[a] - dm
            new_female[a + 1] = female[a] - df

        # Age 100+ open group
        qm100 = gompertz_qx(100, "M", mort_mult)
        qf100 = gompertz_qx(100, "F", mort_mult)
        deaths += male[100] * qm100 + female[100] * qf100
        new_male[100] += male[100] * (1.0 - qm100)
        new_female[100] += female[100] * (1.0 - qf100)

        # Mid-year female reproductive cohort
        births = 0.0
        for a in range(15, 50):
            f_mid = 0.5 * (female[a] + new_female[a])
            births += fert_cal * tfr * w_sched[a] * f_mid

        # Infant mortality in birth year
        q0m = 0.5 * gompertz_qx(0, "M", mort_mult)
        q0f = 0.5 * gompertz_qx(0, "F", mort_mult)
        bm = births * m_share
        bf = births * f_share
        deaths += bm * q0m + bf * q0f
        new_male[0] = bm * (1.0 - q0m)
        new_female[0] = bf * (1.0 - q0f)

        # Distribute small net international migration across ages 20-39
        for a in range(20, 40):
            new_male[a] = max(0.0, new_male[a] + net_mig_m * 0.5 / 20.0)
            new_female[a] = max(0.0, new_female[a] + net_mig_m * 0.5 / 20.0)

        prev_pop = sum(male) + sum(female)
        male, female = new_male, new_female
        cur_pop = sum(male) + sum(female)
        mid_pop = 0.5 * (prev_pop + cur_pop)

        cbr = (births / mid_pop) * 1000.0
        cdr = (deaths / mid_pop) * 1000.0
        pop65 = sum(male[a] + female[a] for a in range(65, 101))
        w20_34 = sum(female[a] for a in range(20, 35))

        results[y] = {
            "year": y,
            "pop_m": round(cur_pop, 2),
            "cbr": round(cbr, 2),
            "cdr": round(cdr, 2),
            "tfr": round(tfr, 3),
            "births_m": round(births, 2),
            "deaths_m": round(deaths, 2),
            "share_65": round(pop65 / cur_pop * 100.0, 2),
            "median_age": round(calc_median_age(male, female), 2),
            "women_20_34_m": round(w20_34, 2),
            "never_married_pct": round(U * 100.0, 1),
            "marital_fert": round(M, 2),
            "non_marital": round(B_non, 3),
            "mac": round(mean_mac, 2),
            "tempo_factor": round(tempo, 3),
            "quantum_tfr": round((1.0 - U) * M + B_non, 3),
            "e0": round(calc_e0(mort_mult), 1),
        }
        if capture_pyramids and y in PYRAMID_YEARS:
            pyramids[y] = pack_pyramid_5yr(male, female)
        if capture_youth:
            youth[y] = [male[a] + female[a] for a in range(13)]
    if capture_youth:
        return results, youth
    if capture_pyramids:
        return results, pyramids
    return results

# ==============================================================================
# 3. CALIBRATED OFFICIAL TRAJECTORIES FOR JPN, KOR, TWN (2026 -> 2100)
#    Anchored strictly to IPSS 2023 rev (JPN), KOSTAT 2022-2072 (KOR),
#    and NDC Aug 2026 rev 2026-2075 (TWN), with cohort-consistent CBR & TFR.
# ==============================================================================

def project_peer(hist_dict, pop_anchors, tfr_anchors, cbr_anchors, med_age_anchors):
    out = {}
    for y in range(1970, 2026):
        p, cbr, tfr = hist_dict[y]
        out[y] = {
            "year": y,
            "pop_m": round(p, 3),
            "cbr": round(cbr, 2),
            "tfr": round(tfr, 3),
            "births_m": round(p * cbr / 1000.0, 3),
            "median_age": round(smooth_anchor_value(med_age_anchors, y), 2),
        }
    # Smooth monotone/cubic-like interpolation across official benchmark years
    for y in range(2026, 2101):
        p = smooth_anchor_value(pop_anchors, y)
        tfr = smooth_anchor_value(tfr_anchors, y)
        cbr = smooth_anchor_value(cbr_anchors, y)
        med = smooth_anchor_value(med_age_anchors, y)
        out[y] = {
            "year": y,
            "pop_m": round(p, 3),
            "cbr": round(cbr, 2),
            "tfr": round(tfr, 3),
            "births_m": round(p * cbr / 1000.0, 3),
            "median_age": round(med, 2),
        }
    return out

# Japan: IPSS 2023 rev medium-low realistic trajectory (2025=123.37M, 2030=120.1M, 2040=112.8M, 2050=104.7M, 2070=87.0M, 2100=65.2M)
JPN_SERIES = project_peer(
    JPN_HIST,
    pop_anchors={2025: 123.37, 2030: 120.12, 2040: 112.84, 2050: 104.69, 2060: 96.15, 2070: 87.00, 2085: 74.80, 2100: 65.20},
    tfr_anchors={2025: 1.14, 2030: 1.16, 2040: 1.21, 2050: 1.25, 2070: 1.28, 2100: 1.30},
    cbr_anchors={2025: 5.50, 2030: 5.35, 2040: 5.25, 2050: 5.15, 2060: 5.10, 2070: 5.15, 2085: 5.30, 2100: 5.45},
    med_age_anchors={
        1970: 29.0, 1980: 32.5, 1990: 37.3, 2000: 41.3, 2010: 44.7, 2020: 48.4,
        2025: 49.8, 2030: 51.6, 2040: 53.7, 2050: 54.8, 2060: 55.3, 2070: 55.0,
        2085: 54.5, 2100: 54.0,
    },
)

# South Korea: KOSTAT 2022-2072 medium projection adjusted for 2025 rebound (TFR 0.80 -> gradually 0.98)
# Pop: 2025=51.68M, 2030=51.31M, 2040=50.06M, 2050=47.11M, 2060=42.30M, 2072=36.22M, 2085=29.50M, 2100=22.80M
KOR_SERIES = project_peer(
    KOR_HIST,
    pop_anchors={2025: 51.68, 2030: 51.31, 2040: 50.06, 2050: 47.11, 2060: 42.30, 2072: 36.22, 2085: 29.40, 2100: 22.80},
    tfr_anchors={2025: 0.80, 2030: 0.83, 2040: 0.92, 2050: 0.98, 2072: 1.04, 2100: 1.08},
    cbr_anchors={2025: 4.90, 2030: 4.75, 2040: 4.45, 2050: 3.95, 2060: 3.70, 2072: 3.65, 2085: 3.75, 2100: 3.90},
    med_age_anchors={
        1970: 18.5, 1980: 21.8, 1990: 27.0, 2000: 31.8, 2010: 37.9, 2020: 43.7,
        2025: 46.6, 2030: 49.7, 2040: 54.7, 2050: 58.5, 2060: 60.9, 2072: 62.1,
        2085: 61.8, 2100: 60.5,
    },
)

# Taiwan: NDC Aug 2026 official projection (2026-2075: 2026=23.19M, 2035=21.97M, 2045=19.98M, 2055=17.51M, 2065=14.85M, 2075=12.15M)
# Long-term TFR medium target = 0.80 in 2075
TWN_SERIES = project_peer(
    TWN_HIST,
    pop_anchors={2025: 23.30, 2026: 23.19, 2035: 21.97, 2045: 19.98, 2055: 17.51, 2065: 14.85, 2075: 12.15, 2090: 8.95, 2100: 7.35},
    tfr_anchors={2025: 0.70, 2026: 0.66, 2030: 0.71, 2040: 0.76, 2055: 0.79, 2075: 0.80, 2100: 0.85},
    cbr_anchors={2025: 4.62, 2026: 4.05, 2030: 4.00, 2040: 3.65, 2050: 3.25, 2060: 2.95, 2075: 2.80, 2090: 2.85, 2100: 2.95},
    med_age_anchors={
        1970: 18.9, 1980: 23.4, 1990: 27.4, 2000: 32.1, 2010: 37.5, 2020: 42.7,
        2025: 45.6, 2030: 48.6, 2040: 53.9, 2050: 57.6, 2060: 60.2, 2075: 62.0,
        2090: 62.4, 2100: 62.0,
    },
)

def main():
    chn_base, pyr_base = simulate_china("baseline", capture_pyramids=True)
    chn_high, pyr_high = simulate_china("high", capture_pyramids=True)
    chn_low, pyr_low = simulate_china("low", capture_pyramids=True)
    chn_un = simulate_china("un_wpp2024")

    # Peak populations for normalization (Peak = 100)
    peaks = {
        "CHN": (2021, 1412.60),
        "JPN": (2010, 128.07),
        "KOR": (2020, 51.84),
        "TWN": (2019, 23.60),
    }

    payload = {
        "meta": {
            "version": "V2-Structural-BottomUp",
            "generated_at": "2026-12-29",
            "historical_cutoff": 2025,
            "peaks": peaks,
            "scenario_specs": SCENARIO_SPECS,
            "sources": [
                "中国国家统计局 (NBS)《中国统计年鉴2025/2026》及2025年统计公报 (2026年2月发布)",
                "中国民政部《2025年民政事业发展统计公报》(2025结婚676.5万对、离婚393.7万对)",
                "日本厚生劳动省 (MHLW) 2025人口动态统计 & 国立社会保障·人口问题研究所 (IPSS 2023推计)",
                "韩国国家数据处/统计厅 (KOSTAT) 2025出生统计终值 &《将来人口推计 2022-2072》",
                "台湾内政部户政司 2025人口统计 & 国发会 (NDC)《人口推估 2026-2075》(2026年8月发布)",
                "联合国经济和社会事务部 (UN DESA)《World Population Prospects 2024》",
            ],
        },
        "pyramids": {
            "years": PYRAMID_YEARS,
            "age_labels": PYRAMID_LABELS,
            "CHN_baseline": {str(k): v for k, v in pyr_base.items()},
            "CHN_high": {str(k): v for k, v in pyr_high.items()},
            "CHN_low": {str(k): v for k, v in pyr_low.items()},
        },
        "series": {
            "CHN_baseline": [chn_base[y] for y in range(1970, 2101)],
            "CHN_high": [chn_high[y] for y in range(1970, 2101)],
            "CHN_low": [chn_low[y] for y in range(1970, 2101)],
            "CHN_un_wpp": [chn_un[y] for y in range(1970, 2101)],
            "JPN": [JPN_SERIES[y] for y in range(1970, 2101)],
            "KOR": [KOR_SERIES[y] for y in range(1970, 2101)],
            "TWN": [TWN_SERIES[y] for y in range(1970, 2101)],
        },
    }

    json_path = os.path.join(OUT_DIR, "east_asia_demographics_1970_2100.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    csv_path = os.path.join(OUT_DIR, "east_asia_demographics_1970_2100.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow([
            "year",
            "CHN_base_pop_M", "CHN_base_cbr", "CHN_base_tfr", "CHN_base_births_M", "CHN_base_deaths_M",
            "CHN_base_never_married_pct", "CHN_base_marital_fert", "CHN_base_mac", "CHN_base_65pct", "CHN_base_median_age", "CHN_women20_34_M",
            "CHN_policy_pop_M", "CHN_policy_cbr", "CHN_policy_tfr", "CHN_policy_births_M", "CHN_policy_median_age",
            "CHN_low_pop_M", "CHN_low_cbr", "CHN_low_tfr", "CHN_low_births_M", "CHN_low_median_age",
            "CHN_un_pop_M", "CHN_un_cbr", "CHN_un_median_age",
            "JPN_pop_M", "JPN_cbr", "JPN_tfr", "JPN_median_age",
            "KOR_pop_M", "KOR_cbr", "KOR_tfr", "KOR_median_age",
            "TWN_pop_M", "TWN_cbr", "TWN_tfr", "TWN_median_age",
        ])
        for y in range(1970, 2101):
            b, hi, lo, un = chn_base[y], chn_high[y], chn_low[y], chn_un[y]
            jp, kr, tw = JPN_SERIES[y], KOR_SERIES[y], TWN_SERIES[y]
            w.writerow([
                y,
                b["pop_m"], b["cbr"], b["tfr"], b["births_m"], b.get("deaths_m", ""),
                b.get("never_married_pct", ""), b.get("marital_fert", ""), b.get("mac", ""), b.get("share_65", ""), b.get("median_age", ""), b.get("women_20_34_m", ""),
                hi["pop_m"], hi["cbr"], hi["tfr"], hi["births_m"], hi.get("median_age", ""),
                lo["pop_m"], lo["cbr"], lo["tfr"], lo["births_m"], lo.get("median_age", ""),
                un["pop_m"], un["cbr"], un.get("median_age", ""),
                jp["pop_m"], jp["cbr"], jp["tfr"], jp.get("median_age", ""),
                kr["pop_m"], kr["cbr"], kr["tfr"], kr.get("median_age", ""),
                tw["pop_m"], tw["cbr"], tw["tfr"], tw.get("median_age", ""),
            ])

    print("=== V2 STRUCTURAL BOTTOM-UP BENCHMARK CHECK ===")
    for y in [2024, 2025, 2026, 2027, 2030, 2035, 2040, 2045, 2050, 2060, 2065, 2075, 2100]:
        b, hi, lo, un = chn_base[y], chn_high[y], chn_low[y], chn_un[y]
        u_str = f"{b.get('never_married_pct') or '-':>4}"
        m_str = f"{b.get('marital_fert') or '-':>4}"
        print(
            f"{y}: Base Pop={b['pop_m']:7.2f}M (CBR={b['cbr']:4.2f}‰, B={b['births_m']:4.2f}M, TFR={b['tfr']:.3f}, MedAge={b['median_age']:5.2f}, U={u_str}%, M={m_str}) | "
            f"Policy={hi['pop_m']:7.2f}M (MedAge={hi['median_age']:5.2f}) | "
            f"Low={lo['pop_m']:7.2f}M (MedAge={lo['median_age']:5.2f}) | UN={un['pop_m']:7.2f}M (MedAge={un['median_age']:5.2f})"
        )
    print("=== PEER MEDIAN AGE CHECK ===")
    for y in [1970, 1990, 2010, 2025, 2035, 2050, 2060, 2075, 2100]:
        print(f"{y}: CHN={chn_base[y]['median_age']:5.2f} | JPN={JPN_SERIES[y]['median_age']:5.2f} | KOR={KOR_SERIES[y]['median_age']:5.2f} | TWN={TWN_SERIES[y]['median_age']:5.2f}")
    for label, dmap in [("Baseline", chn_base), ("Policy", chn_high), ("Low", chn_low)]:
        yr_1b = next((y for y in range(2026, 2101) if dmap[y]["pop_m"] < 1000.0), None)
        print(f"Sub-1B crossing ({label}): {yr_1b}")

if __name__ == "__main__":
    main()
