#!/usr/bin/env python3
"""
Zero-dependency publication-grade SVG chart generator for East Asia Demographics (1970-2100).
Generates:
  1. chart1_crude_birth_rate_1970_2100.svg
  2. chart2_total_population_1970_2100.svg
"""

import html
import json
import math
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = str(ROOT_DIR / "data" / "east_asia_demographics_1970_2100.json")
OUT_DIR = str(ROOT_DIR / "charts")
os.makedirs(OUT_DIR, exist_ok=True)

with open(DATA_PATH, "r", encoding="utf-8") as f:
    D = json.load(f)

CC_PATH = str(ROOT_DIR / "data" / "childcare_cost_2026_2050.json")
CC = None
if os.path.exists(CC_PATH):
    with open(CC_PATH, "r", encoding="utf-8") as f:
        CC = json.load(f)

S = D["series"]
PEAKS = D["meta"]["peaks"]
YEARS = [r["year"] for r in S["CHN_baseline"]]

FONT_STACK = "'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', -apple-system, BlinkMacSystemFont, sans-serif"

C = {
    "chn": "#C81D25",
    "chn_hi": "#E06D53",
    "chn_lo": "#7A1C24",
    "chn_un": "#8B6B3E",
    "jpn": "#1D5B9B",
    "kor": "#008B74",
    "twn": "#D97706",
    "cdr": "#64748B",
    "bg": "#F8FAFC",
    "card": "#FFFFFF",
    "grid": "#E2E8F0",
    "axis": "#94A3B8",
    "text": "#0F172A",
    "sub": "#475569",
    "muted": "#64748B",
}

def esc(s):
    return html.escape(str(s))

class Panel:
    def __init__(self, x, y, w, h, x0, x1, y0, y1, log_y=False):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.x0, self.x1 = x0, x1
        self.y0, self.y1 = y0, y1
        self.log_y = log_y

    def px(self, val):
        return self.x + (val - self.x0) / (self.x1 - self.x0) * self.w

    def py(self, val):
        if self.log_y:
            lv = math.log10(max(val, 1e-6))
            l0, l1 = math.log10(self.y0), math.log10(self.y1)
            return self.y + self.h - (lv - l0) / (l1 - l0) * self.h
        return self.y + self.h - (val - self.y0) / (self.y1 - self.y0) * self.h

    def polyline(self, xs, ys, color, width=2.2, dash=None, opacity=1.0):
        pts = " ".join(f"{self.px(xv):.2f},{self.py(yv):.2f}" for xv, yv in zip(xs, ys))
        da = f' stroke-dasharray="{dash}"' if dash else ""
        op = f' stroke-opacity="{opacity}"' if opacity < 1.0 else ""
        return f'<polyline fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"{da}{op} points="{pts}"/>'

    def band(self, xs, y_lo, y_hi, color, opacity=0.14):
        pts_top = [f"{self.px(xv):.2f},{self.py(yv):.2f}" for xv, yv in zip(xs, y_hi)]
        pts_bot = [f"{self.px(xv):.2f},{self.py(yv):.2f}" for xv, yv in reversed(list(zip(xs, y_lo)))]
        pts = " ".join(pts_top + pts_bot)
        return f'<polygon fill="{color}" fill-opacity="{opacity}" stroke="none" points="{pts}"/>'


def draw_frame(el, p, title, subtitle, x_ticks, y_ticks, x_label, y_label, forecast_x=2025):
    # Card background
    el.append(f'<rect x="{p.x - 58}" y="{p.y - 52}" width="{p.w + 150}" height="{p.h + 98}" rx="10" fill="{C["card"]}" stroke="#E2E8F0" stroke-width="1"/>')
    # Plot area background
    el.append(f'<rect x="{p.x}" y="{p.y}" width="{p.w}" height="{p.h}" fill="#FFFFFF"/>')
    # Shaded forecast zone
    if forecast_x is not None and p.x0 < forecast_x < p.x1:
        fx = p.px(forecast_x)
        el.append(f'<rect x="{fx:.2f}" y="{p.y}" width="{p.x + p.w - fx:.2f}" height="{p.h}" fill="#F1F5F9" fill-opacity="0.72"/>')
    # Titles
    el.append(f'<text x="{p.x - 42}" y="{p.y - 28}" font-size="14.5" font-weight="700" fill="{C["text"]}">{esc(title)}</text>')
    if subtitle:
        el.append(f'<text x="{p.x - 42}" y="{p.y - 10}" font-size="11.2" fill="{C["sub"]}">{esc(subtitle)}</text>')
    # Horizontal grid & Y ticks
    for yt, ylbl in y_ticks:
        yy = p.py(yt)
        if p.y - 1 <= yy <= p.y + p.h + 1:
            el.append(f'<line x1="{p.x}" y1="{yy:.2f}" x2="{p.x + p.w}" y2="{yy:.2f}" stroke="{C["grid"]}" stroke-width="1"/>')
            el.append(f'<text x="{p.x - 8}" y="{yy + 4:.2f}" text-anchor="end" font-size="11" fill="{C["sub"]}">{esc(ylbl)}</text>')
    # Vertical grid & X ticks
    for xt, xlbl in x_ticks:
        xx = p.px(xt)
        if p.x - 1 <= xx <= p.x + p.w + 1:
            el.append(f'<line x1="{xx:.2f}" y1="{p.y}" x2="{xx:.2f}" y2="{p.y + p.h}" stroke="{C["grid"]}" stroke-width="0.8" stroke-dasharray="2,3"/>')
            el.append(f'<line x1="{xx:.2f}" y1="{p.y + p.h}" x2="{xx:.2f}" y2="{p.y + p.h + 5}" stroke="{C["axis"]}" stroke-width="1"/>')
            el.append(f'<text x="{xx:.2f}" y="{p.y + p.h + 19}" text-anchor="middle" font-size="11" fill="{C["sub"]}">{esc(xlbl)}</text>')
    # Forecast divider line
    if forecast_x is not None and p.x0 < forecast_x < p.x1:
        fx = p.px(forecast_x)
        el.append(f'<line x1="{fx:.2f}" y1="{p.y}" x2="{fx:.2f}" y2="{p.y + p.h}" stroke="#64748B" stroke-width="1.2" stroke-dasharray="5,4"/>')
    # Axes border
    el.append(f'<line x1="{p.x}" y1="{p.y}" x2="{p.x}" y2="{p.y + p.h}" stroke="{C["axis"]}" stroke-width="1.2"/>')
    el.append(f'<line x1="{p.x}" y1="{p.y + p.h}" x2="{p.x + p.w}" y2="{p.y + p.h}" stroke="{C["axis"]}" stroke-width="1.2"/>')
    # Axis labels
    if x_label:
        el.append(f'<text x="{p.x + p.w / 2:.2f}" y="{p.y + p.h + 37}" text-anchor="middle" font-size="11.5" font-weight="600" fill="{C["sub"]}">{esc(x_label)}</text>')
    if y_label:
        cx, cy = p.x - 55, p.y + p.h / 2
        el.append(f'<text x="{cx:.2f}" y="{cy:.2f}" text-anchor="middle" font-size="11.5" font-weight="600" fill="{C["sub"]}" transform="rotate(-90 {cx:.2f} {cy:.2f})">{esc(y_label)}</text>')


def callout(el, p, xv, yv, dx, dy, lines, color="#0F172A", dot=True):
    x1, y1 = p.px(xv), p.py(yv)
    x2, y2 = x1 + dx, y1 + dy
    el.append(f'<line x1="{x2:.1f}" y1="{y2:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{color}" stroke-width="1.1" stroke-opacity="0.85"/>')
    if dot:
        el.append(f'<circle cx="{x1:.1f}" cy="{y1:.1f}" r="3.4" fill="{color}" stroke="#FFFFFF" stroke-width="1.2"/>')
    anchor = "start" if dx >= 0 else "end"
    tx = x2 + (4 if dx >= 0 else -4)
    for i, ln in enumerate(lines):
        fw = "700" if i == 0 else "500"
        el.append(f'<text x="{tx:.1f}" y="{y2 + i * 14 - 2:.1f}" text-anchor="{anchor}" font-size="10.8" font-weight="{fw}" fill="{color}">{esc(ln)}</text>')


def place_right_labels(el, p, items, min_gap=13.5):
    """Render right-margin labels [(val, text, color), ...] with automatic vertical anti-collision."""
    pts = sorted([{"y": p.py(val), "txt": txt, "col": col} for val, txt, col in items], key=lambda d: d["y"])
    for i in range(1, len(pts)):
        if pts[i]["y"] - pts[i - 1]["y"] < min_gap:
            pts[i]["y"] = pts[i - 1]["y"] + min_gap
    # Pull back up if bottom overflowed slightly
    if pts and pts[-1]["y"] > p.y + p.h + 4:
        shift = pts[-1]["y"] - (p.y + p.h + 4)
        for d in pts:
            d["y"] -= shift
    for d in pts:
        el.append(f'<text x="{p.x + p.w + 7:.1f}" y="{d["y"] + 3.8:.1f}" font-size="10.2" font-weight="700" fill="{d["col"]}">{esc(d["txt"])}</text>')


def series_slice(key, field, y_min=1970, y_max=2100):
    xs, ys = [], []
    for r in S[key]:
        if y_min <= r["year"] <= y_max:
            xs.append(r["year"])
            ys.append(r[field])
    return xs, ys


def build_chart1():
    W, H = 1520, 920
    el = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" style="width:100%;height:auto;max-width:{W}px;display:block;margin:0 auto;" font-family="{FONT_STACK}">',
        f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>',
        # Header
        f'<text x="36" y="40" font-size="22" font-weight="800" fill="{C["text"]}">中国与日韩台人口出生率历史轨迹及多情景预估曲线（1970–2100）</text>',
        f'<text x="36" y="64" font-size="13" fill="{C["sub"]}">坐标设置原理：粗出生率（CBR，‰，每千年中人口活产数）已剔除总人口量级差异，四地天然具备同量纲可比性；采用 0‰ 绝对零基线线性纵轴，真实反映出生密度衰减幅度。</text>',
    ]

    # Top legend bar (all 8 items fit cleanly across 1520px)
    leg_items = [
        (C["chn"], "solid", "中国主航道(U30%→0.82)"),
        (C["chn_hi"], "dash", "政策托底(U22%→1.05)"),
        (C["chn_lo"], "dot", "深度压力(U38%→0.65)"),
        (C["chn_un"], "dash", "联合国WPP 2024"),
        (C["jpn"], "solid", "日本(MHLW/IPSS)"),
        (C["kor"], "solid", "韩国(KOSTAT)"),
        (C["twn"], "solid", "中国台湾(国发会2026)"),
        (C["cdr"], "dot", "中国粗死亡率CDR"),
    ]
    lx = 36
    for col, st, txt in leg_items:
        dsh = ' stroke-dasharray="6,4"' if st == "dash" else (' stroke-dasharray="2,3"' if st == "dot" else "")
        el.append(f'<line x1="{lx}" y1="84" x2="{lx+20}" y2="84" stroke="{col}" stroke-width="2.6"{dsh}/>')
        el.append(f'<text x="{lx+25}" y="88" font-size="11.0" font-weight="600" fill="{C["text"]}">{esc(txt)}</text>')
        lx += 183

    # Panel A (Left Full Height): 1970 - 2100 CBR (0 - 36‰)
    pa = Panel(92, 152, 725, 675, 1970, 2100, 0, 36)
    draw_frame(
        el, pa,
        "A. 东亚四地粗出生率同图全景对比（1970–2100，统一千分比零基线）",
        "实线为 1970–2025 官方历史实测，虚线及阴影扇区为 2026–2100 队列要素法推演",
        [(y, str(y)) for y in range(1970, 2101, 15)] + [(2100, "2100")],
        [(v, f"{v}‰") for v in range(0, 37, 5)],
        "日历年份（1970–2100，2025 为实测/预估分界线）",
        "人口粗出生率 CBR（‰，每千年中人口年活产数）",
        forecast_x=2025,
    )
    el.append(f'<text x="{pa.px(2025) + 8:.1f}" y="{pa.y + 18}" font-size="11" font-weight="700" fill="#475569">2025 实测截止 → 预估区间</text>')

    # Stationary replacement CBR band (~12.0-12.6‰)
    ry1, ry2 = pa.py(12.6), pa.py(11.8)
    el.append(f'<rect x="{pa.x}" y="{ry1:.1f}" width="{pa.w}" height="{ry2 - ry1:.1f}" fill="#DCFCE7" fill-opacity="0.78"/>')
    el.append(f'<text x="{pa.px(2027):.1f}" y="{ry1 - 5:.1f}" font-size="10.2" font-weight="600" fill="#166534">稳态更替隐含出生率平衡带 (~12.2‰，预期寿命82岁下维持零增长)</text>')

    # Uncertainty fan for China
    xp, y_lo = series_slice("CHN_low", "cbr", 2025, 2100)
    _, y_hi = series_slice("CHN_high", "cbr", 2025, 2100)
    el.append(pa.band(xp, y_lo, y_hi, C["chn"], 0.14))

    # China CDR reference (2012-2075)
    x_cdr, y_cdr = series_slice("CHN_baseline", "cdr", 2012, 2075)
    el.append(pa.polyline(x_cdr, y_cdr, C["cdr"], 1.6, "3,3", 0.85))

    # Peers
    for key, col in [("JPN", C["jpn"]), ("KOR", C["kor"]), ("TWN", C["twn"])]:
        xh, yh = series_slice(key, "cbr", 1970, 2025)
        xp2, yp2 = series_slice(key, "cbr", 2025, 2100)
        el.append(pa.polyline(xh, yh, col, 2.2))
        el.append(pa.polyline(xp2, yp2, col, 2.0, "6,4"))

    # China scenarios
    xh, yh = series_slice("CHN_baseline", "cbr", 1970, 2025)
    xp2, yp_base = series_slice("CHN_baseline", "cbr", 2025, 2100)
    _, yp_un = series_slice("CHN_un_wpp", "cbr", 2025, 2100)
    el.append(pa.polyline(xh, yh, C["chn"], 3.1))
    el.append(pa.polyline(xp2, yp_base, C["chn"], 3.0))
    el.append(pa.polyline(xp2, y_hi, C["chn_hi"], 1.8, "7,4"))
    el.append(pa.polyline(xp2, y_lo, C["chn_lo"], 1.8, "2,3"))
    el.append(pa.polyline(xp2, yp_un, C["chn_un"], 1.6, "5,4", 0.85))

    # Callouts on Panel A (placed in clean whitespace zones)
    callout(el, pa, 1987, 23.33, 24, -30, ["1987 第三次婴儿潮峰值", "23.33‰ (出生 2,529 万)"], C["chn"])
    callout(el, pa, 2016, 13.57, 20, -68, ["2016 全面二孩脉冲", "13.57‰ (1,883 万)"], C["chn"])
    callout(el, pa, 2022, 6.77, -36, 46, ["2022 生死交叉拐点", "出生率跌破死亡率 (负增长开启)"], "#334155")
    callout(el, pa, 2025, 5.63, 26, -64, ["2025 最新公报: 5.63‰", "792万人 (首破800万关口)"], C["chn"])
    callout(el, pa, 2068, 17.55, -24, -42, ["1962–73 婴儿潮高龄谢幕", "中国粗死亡率升至 17–19‰"], C["cdr"])

    # Panel B (Top Right): Zoomed 2010 - 2100 (0 - 15‰)
    pb = Panel(955, 152, 455, 285, 2010, 2100, 0, 15)
    draw_frame(
        el, pb,
        "B. 超低出生率时代放大检视（2010–2100，0–15‰）",
        "剔除人为反弹后：2040 仅为二孩队列降速缓坡，2055 进入二次母体断崖",
        [(y, str(y)) for y in [2010, 2025, 2040, 2055, 2070, 2085, 2100]],
        [(v, f"{v}‰") for v in [0, 3, 6, 9, 12, 15]],
        "",
        "粗出生率 CBR（‰）",
        forecast_x=2025,
    )
    xp_z, ylo_z = series_slice("CHN_low", "cbr", 2025, 2100)
    _, yhi_z = series_slice("CHN_high", "cbr", 2025, 2100)
    el.append(pb.band(xp_z, ylo_z, yhi_z, C["chn"], 0.14))
    for key, col in [("JPN", C["jpn"]), ("KOR", C["kor"]), ("TWN", C["twn"])]:
        xh2, yh2 = series_slice(key, "cbr", 2010, 2025)
        xp3, yp3 = series_slice(key, "cbr", 2025, 2100)
        el.append(pb.polyline(xh2, yh2, col, 2.0))
        el.append(pb.polyline(xp3, yp3, col, 1.9, "6,4"))
    xh2, yh2 = series_slice("CHN_baseline", "cbr", 2010, 2025)
    xp3, ypb3 = series_slice("CHN_baseline", "cbr", 2025, 2100)
    el.append(pb.polyline(xh2, yh2, C["chn"], 2.8))
    el.append(pb.polyline(xp3, ypb3, C["chn"], 2.7))
    el.append(pb.polyline(xp3, yhi_z, C["chn_hi"], 1.6, "6,4"))
    el.append(pb.polyline(xp3, ylo_z, C["chn_lo"], 1.6, "2,3"))

    callout(el, pb, 2042, 4.18, 12, -88, ["① 2038–45 降速暂缓平台 (~4.1‰)", "2011–17 队列进入育龄，仅止跌无反弹"], C["chn"])
    callout(el, pb, 2064, 2.15, -18, 22, ["② 2055–65 二次母体断崖 (~2.1‰)", "2018后少子队列接棒"], C["chn_lo"])

    # Right-margin direct labels at 2100 for Panel B
    place_right_labels(el, pb, [
        (S["JPN"][-1]["cbr"], f"日本 {S['JPN'][-1]['cbr']:.1f}‰", C["jpn"]),
        (S["KOR"][-1]["cbr"], f"韩国 {S['KOR'][-1]['cbr']:.1f}‰", C["kor"]),
        (S["TWN"][-1]["cbr"], f"台湾 {S['TWN'][-1]['cbr']:.1f}‰", C["twn"]),
        (S["CHN_high"][-1]["cbr"], f"政策托底 {S['CHN_high'][-1]['cbr']:.1f}‰", C["chn_hi"]),
        (S["CHN_baseline"][-1]["cbr"], f"中(主航道) {S['CHN_baseline'][-1]['cbr']:.1f}‰", C["chn"]),
        (S["CHN_low"][-1]["cbr"], f"深度压力 {S['CHN_low'][-1]['cbr']:.1f}‰", C["chn_lo"]),
    ], min_gap=13.5)

    # Panel C (Bottom Right): TFR Comparison (1990 - 2100, 0 - 2.5)
    pc = Panel(955, 542, 455, 285, 1990, 2100, 0, 2.5)
    draw_frame(
        el, pc,
        "C. 结构拆解推导的总和生育率 TFR（V2 自下而上模型，1990–2100）",
        "TFR = [(1−不婚率U)×已婚生育数M + 非婚生] × Tempo推迟折扣",
        [(y, str(y)) for y in [1990, 2005, 2025, 2045, 2065, 2085, 2100]],
        [(v, f"{v:.1f}") for v in [0.0, 0.5, 1.0, 1.5, 2.0, 2.5]],
        "年份（1990–2100）",
        "总和生育率 TFR（子/妇女）",
        forecast_x=2025,
    )
    # 2.1 replacement & 1.0 ultra-low lines
    el.append(f'<line x1="{pc.x}" y1="{pc.py(2.1):.1f}" x2="{pc.x + pc.w}" y2="{pc.py(2.1):.1f}" stroke="#16A34A" stroke-width="1.2" stroke-dasharray="5,4"/>')
    el.append(f'<text x="{pc.x + 6}" y="{pc.py(2.1) - 5:.1f}" font-size="10.2" font-weight="700" fill="#15803D">世代更替水平 TFR = 2.10</text>')
    el.append(f'<line x1="{pc.x}" y1="{pc.py(1.0):.1f}" x2="{pc.x + pc.w}" y2="{pc.py(1.0):.1f}" stroke="#DC2626" stroke-width="1.0" stroke-dasharray="2,3"/>')

    xp_t, tlo = series_slice("CHN_low", "tfr", 2025, 2100)
    _, thi = series_slice("CHN_high", "tfr", 2025, 2100)
    el.append(pc.band(xp_t, tlo, thi, C["chn"], 0.13))
    for key, col in [("JPN", C["jpn"]), ("KOR", C["kor"]), ("TWN", C["twn"])]:
        xh3, yh3 = series_slice(key, "tfr", 1990, 2025)
        xp4, yp4 = series_slice(key, "tfr", 2025, 2100)
        el.append(pc.polyline(xh3, yh3, col, 2.0))
        el.append(pc.polyline(xp4, yp4, col, 1.9, "6,4"))
    xh3, yh3 = series_slice("CHN_baseline", "tfr", 1990, 2025)
    xp4, ypb4 = series_slice("CHN_baseline", "tfr", 2025, 2100)
    el.append(pc.polyline(xh3, yh3, C["chn"], 2.7))
    el.append(pc.polyline(xp4, ypb4, C["chn"], 2.6))
    el.append(pc.polyline(xp4, thi, C["chn_hi"], 1.6, "6,4"))
    el.append(pc.polyline(xp4, tlo, C["chn_lo"], 1.6, "2,3"))

    callout(el, pc, 2025, 0.70, -18, 38, ["2025 四地实测 TFR", "日1.14 / 中0.98 / 韩0.80 / 台0.70"], "#1E293B")

    place_right_labels(el, pc, [
        (S["JPN"][-1]["tfr"], f"日本 {S['JPN'][-1]['tfr']:.2f}", C["jpn"]),
        (S["KOR"][-1]["tfr"], f"韩国 {S['KOR'][-1]['tfr']:.2f}", C["kor"]),
        (S["CHN_high"][-1]["tfr"], f"政策托底 {S['CHN_high'][-1]['tfr']:.2f}", C["chn_hi"]),
        (S["TWN"][-1]["tfr"], f"台湾 {S['TWN'][-1]['tfr']:.2f}", C["twn"]),
        (S["CHN_baseline"][-1]["tfr"], f"中(主航道) {S['CHN_baseline'][-1]['tfr']:.2f}", C["chn"]),
        (S["CHN_low"][-1]["tfr"], f"深度压力 {S['CHN_low'][-1]['tfr']:.2f}", C["chn_lo"]),
    ], min_gap=13.5)

    # Footer
    el.append(f'<text x="36" y="892" font-size="11" fill="{C["muted"]}">数据来源：国家统计局(至2025公报)、民政部(2025结婚676.5万对/离婚393.7万对)、日本厚劳省/IPSS、韩国KOSTAT、台湾内政部/国发会(2026.08)、UN WPP 2024。</text>')
    el.append(f'<text x="36" y="910" font-size="11" fill="{C["muted"]}">V2 核心升级：显式纳入女性经济独立、男性高婚嫁前置成本(房价/彩礼)与离婚财产风险导致的双侧婚恋收缩；主航道(U→30%, M→1.13)推导远期 TFR≈0.82，与韩台实证高度吻合。</text>')
    el.append("</svg>")

    out_p = os.path.join(OUT_DIR, "chart1_crude_birth_rate_1970_2100.svg")
    with open(out_p, "w", encoding="utf-8") as f:
        f.write("\n".join(el))
    return out_p


def build_chart2():
    W, H = 1520, 960
    el = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" style="width:100%;height:auto;max-width:{W}px;display:block;margin:0 auto;" font-family="{FONT_STACK}">',
        f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>',
        f'<text x="36" y="34" font-size="22" font-weight="800" fill="{C["text"]}">中国与日韩台总人口历史及预估曲线（1970–2100）：跨 60 倍体量的科学坐标体系</text>',
        f'<text x="36" y="55" font-size="12.4" fill="{C["sub"]}">为什么总人口同图必须讲究坐标设计？中国峰值（14.13亿）是台湾（2,360万）的 60 倍、韩国的 27 倍：若用普通线性人数共轴，日韩台会被压成底边直线；若用双 Y 轴则会伪造斜率与交叉。</text>',
        f'<text x="36" y="72" font-size="12.4" fill="{C["sub"]}">本图采用三套严谨互补坐标：A/B【峰值人口=100 归一化零基线】对比收缩比例与相位；C【Log10 对数坐标】同图呈现真实体量且斜率严格等于年化增速；D【0–16亿零基线】呈现中国绝对总量。</text>',
    ]

    b2100 = S["CHN_baseline"][-1]["pop_m"]
    hi2100 = S["CHN_high"][-1]["pop_m"]
    lo2100 = S["CHN_low"][-1]["pop_m"]
    un2100 = S["CHN_un_wpp"][-1]["pop_m"]
    b2050 = next(r["pop_m"] for r in S["CHN_baseline"] if r["year"] == 2050)
    hi2050 = next(r["pop_m"] for r in S["CHN_high"] if r["year"] == 2050)
    lo2050 = next(r["pop_m"] for r in S["CHN_low"] if r["year"] == 2050)
    sub1b_yr = next(r["year"] for r in S["CHN_baseline"] if r["year"] >= 2026 and r["pop_m"] < 1000.0)

    leg2 = [
        (C["chn"], "solid", f"中国主航道(→{b2100/100:.2f}亿)"),
        (C["chn_hi"], "dash", f"政策托底(→{hi2100/100:.2f}亿)"),
        (C["chn_lo"], "dot", f"深度压力(→{lo2100/100:.2f}亿)"),
        (C["chn_un"], "dash", f"联合国WPP(→{un2100/100:.2f}亿)"),
        (C["jpn"], "solid", "日本(1.28亿→6,520万)"),
        (C["kor"], "solid", "韩国(5,184万→2,280万)"),
        (C["twn"], "solid", "中国台湾(2,360万→735万)"),
    ]
    lx2 = 36
    for col, st, txt in leg2:
        dsh = ' stroke-dasharray="6,4"' if st == "dash" else (' stroke-dasharray="2,3"' if st == "dot" else "")
        el.append(f'<line x1="{lx2}" y1="86" x2="{lx2+20}" y2="86" stroke="{col}" stroke-width="2.6"{dsh}/>')
        el.append(f'<text x="{lx2+25}" y="90" font-size="11.0" font-weight="600" fill="{C["text"]}">{esc(txt)}</text>')
        lx2 += 206

    p_chn = PEAKS["CHN"][1]
    p_jpn = PEAKS["JPN"][1]
    p_kor = PEAKS["KOR"][1]
    p_twn = PEAKS["TWN"][1]

    # --- Panel A (Top Left): Peak = 100 Normalized Index (Calendar Year 1970-2100) ---
    p2a = Panel(92, 150, 560, 315, 1970, 2100, 0, 112)
    draw_frame(
        el, p2a,
        "A. 同图相对坐标：峰值人口 = 100 归一化指数（日历年对齐）",
        "以各自历史最高人口为 100，Y 轴从 0 起步（50 即严格代表人口规模腰斩）",
        [(y, str(y)) for y in [1970, 1990, 2010, 2025, 2050, 2075, 2100]],
        [(v, f"{v}") for v in [0, 25, 50, 75, 100]],
        "年份（1970–2100）",
        "峰值归一化指数（Peak = 100）",
        forecast_x=2025,
    )
    # Reference lines 100 and 50
    el.append(f'<line x1="{p2a.x}" y1="{p2a.py(100):.1f}" x2="{p2a.x + p2a.w}" y2="{p2a.py(100):.1f}" stroke="#64748B" stroke-width="1" stroke-dasharray="3,3"/>')
    el.append(f'<line x1="{p2a.x}" y1="{p2a.py(50):.1f}" x2="{p2a.x + p2a.w}" y2="{p2a.py(50):.1f}" stroke="#EF4444" stroke-width="1.1" stroke-dasharray="5,4"/>')
    el.append(f'<text x="{p2a.x + 8}" y="{p2a.py(50) - 5:.1f}" font-size="10.2" font-weight="600" fill="#B91C1C">50 = 峰值人口腰斩线</text>')

    xp, plo = series_slice("CHN_low", "pop_m", 2025, 2100)
    _, phi = series_slice("CHN_high", "pop_m", 2025, 2100)
    el.append(p2a.band(xp, [v / p_chn * 100 for v in plo], [v / p_chn * 100 for v in phi], C["chn"], 0.14))

    for key, pk, col in [("JPN", p_jpn, C["jpn"]), ("KOR", p_kor, C["kor"]), ("TWN", p_twn, C["twn"])]:
        xh, yh = series_slice(key, "pop_m", 1970, 2025)
        xp2, yp2 = series_slice(key, "pop_m", 2025, 2100)
        el.append(p2a.polyline(xh, [v / pk * 100 for v in yh], col, 2.2))
        el.append(p2a.polyline(xp2, [v / pk * 100 for v in yp2], col, 2.0, "6,4"))

    xh, yh = series_slice("CHN_baseline", "pop_m", 1970, 2025)
    xp2, ypb = series_slice("CHN_baseline", "pop_m", 2025, 2100)
    _, ypun = series_slice("CHN_un_wpp", "pop_m", 2025, 2100)
    el.append(p2a.polyline(xh, [v / p_chn * 100 for v in yh], C["chn"], 2.9))
    el.append(p2a.polyline(xp2, [v / p_chn * 100 for v in ypb], C["chn"], 2.8))
    el.append(p2a.polyline(xp2, [v / p_chn * 100 for v in ypun], C["chn_un"], 1.5, "5,4"))

    # Peak dots
    for pyear, col in [(2010, C["jpn"]), (2019, C["twn"]), (2020, C["kor"]), (2021, C["chn"])]:
        el.append(f'<circle cx="{p2a.px(pyear):.1f}" cy="{p2a.py(100):.1f}" r="3.8" fill="{col}" stroke="#FFF" stroke-width="1.2"/>')

    place_right_labels(el, p2a, [
        (65.20 / p_jpn * 100, "日本 50.9", C["jpn"]),
        (22.80 / p_kor * 100, "韩国 44.0", C["kor"]),
        (un2100 / p_chn * 100, f"中(UN) {un2100/p_chn*100:.1f}", C["chn_un"]),
        (hi2100 / p_chn * 100, f"政策托底 {hi2100/p_chn*100:.1f}", C["chn_hi"]),
        (b2100 / p_chn * 100, f"中(主航道) {b2100/p_chn*100:.1f}", C["chn"]),
        (7.35 / p_twn * 100, "台湾 31.1", C["twn"]),
        (lo2100 / p_chn * 100, f"深度压力 {lo2100/p_chn*100:.1f}", C["chn_lo"]),
    ], min_gap=13.5)

    # --- Panel B (Bottom Left): Peak-Year Aligned (t - t_peak: -35 to +80) ---
    p2b = Panel(92, 575, 560, 305, -35, 80, 0, 112)
    draw_frame(
        el, p2b,
        "B. 转型阶段对齐坐标：按各自人口达峰年平移对齐（t - t_peak）",
        "日本已走过达峰后 +15 年实测路径（圆点为 2025 当前位置），构成中韩台的前方参照系",
        [(t, f"{t:+d}年" if t != 0 else "达峰年(0)") for t in [-30, -15, 0, 15, 30, 45, 60, 75]],
        [(v, f"{v}") for v in [0, 25, 50, 75, 100]],
        "距各自人口达峰年的年数 t - t_peak（日2010=0 / 台2019=0 / 韩2020=0 / 中2021=0）",
        "峰值归一化指数（Peak = 100）",
        forecast_x=None,
    )
    z0 = p2b.px(0)
    el.append(f'<line x1="{z0:.1f}" y1="{p2b.y}" x2="{z0:.1f}" y2="{p2b.y + p2b.h}" stroke="#64748B" stroke-width="1.2" stroke-dasharray="5,4"/>')
    el.append(f'<line x1="{p2b.x}" y1="{p2b.py(50):.1f}" x2="{p2b.x + p2b.w}" y2="{p2b.py(50):.1f}" stroke="#EF4444" stroke-width="1.0" stroke-dasharray="5,4"/>')

    # China fan on relative time
    rel_xp = [y - 2021 for y in xp]
    el.append(p2b.band(rel_xp, [v / p_chn * 100 for v in plo], [v / p_chn * 100 for v in phi], C["chn"], 0.13))

    for key, pk_yr, pk_v, col in [
        ("JPN", 2010, p_jpn, C["jpn"]),
        ("KOR", 2020, p_kor, C["kor"]),
        ("TWN", 2019, p_twn, C["twn"]),
        ("CHN_baseline", 2021, p_chn, C["chn"]),
    ]:
        xs_h, ys_h, xs_p, ys_p = [], [], [], []
        cur_pt = None
        for r in S[key]:
            rt = r["year"] - pk_yr
            iv = r["pop_m"] / pk_v * 100.0
            if -35 <= rt <= 80:
                if r["year"] <= 2025:
                    xs_h.append(rt)
                    ys_h.append(iv)
                if r["year"] >= 2025:
                    xs_p.append(rt)
                    ys_p.append(iv)
                if r["year"] == 2025:
                    cur_pt = (rt, iv)
        lw = 2.8 if key == "CHN_baseline" else 2.1
        el.append(p2b.polyline(xs_h, ys_h, col, lw))
        el.append(p2b.polyline(xs_p, ys_p, col, lw - 0.2, "6,4" if key != "CHN_baseline" else None))
        if cur_pt:
            el.append(f'<circle cx="{p2b.px(cur_pt[0]):.1f}" cy="{p2b.py(cur_pt[1]):.1f}" r="4.5" fill="{col}" stroke="#FFF" stroke-width="1.4"/>')

    callout(el, p2b, 15, 123.37 / p_jpn * 100, 18, -28, ["日本 2025 实测点 (+15年: 96.3)", "相当于中国 2036 年的先行镜像"], C["jpn"], dot=False)
    callout(el, p2b, 44, 65.5, -34, 48, ["达峰 +35 年后中国斜率超过日韩", "源于 1962–73 庞大婴儿潮集中谢幕"], C["chn"], dot=True)

    # --- Panel C (Top Right): Log10 Absolute Scale (All 4 Regions on One Axis!) ---
    p2c = Panel(835, 150, 555, 315, 1970, 2100, 5.0, 2000.0, log_y=True)
    draw_frame(
        el, p2c,
        "C. 同图绝对坐标：Log10 对数纵轴展示四地真实人口量级",
        "对数坐标几何性质：曲线斜率 d(ln P)/dt 严格等于年化人口增减率，兼顾量级与增速对比",
        [(y, str(y)) for y in [1970, 1990, 2010, 2025, 2050, 2075, 2100]],
        [(5, "500万"), (10, "1,000万"), (25, "2,500万"), (50, "5,000万"), (100, "1亿"), (250, "2.5亿"), (500, "5亿"), (1000, "10亿"), (1500, "15亿")],
        "年份（1970–2100）",
        "总人口绝对规模（Log10 对数刻度）",
        forecast_x=2025,
    )
    el.append(p2c.band(xp, plo, phi, C["chn"], 0.15))
    for key, col, lbl2100 in [
        ("CHN_baseline", C["chn"], f"中国主航道 {b2100/100:.2f}亿"),
        ("JPN", C["jpn"], "日本 6,520万"),
        ("KOR", C["kor"], "韩国 2,280万"),
        ("TWN", C["twn"], "台湾 735万"),
    ]:
        xh, yh = series_slice(key, "pop_m", 1970, 2025)
        xp2, yp2 = series_slice(key, "pop_m", 2025, 2100)
        lw = 2.8 if key == "CHN_baseline" else 2.1
        el.append(p2c.polyline(xh, yh, col, lw))
        el.append(p2c.polyline(xp2, yp2, col, lw - 0.1, "6,4" if key != "CHN_baseline" else None))
        el.append(f'<text x="{p2c.x + p2c.w + 6}" y="{p2c.py(yp2[-1]) + 4:.1f}" font-size="10.2" font-weight="700" fill="{col}">{esc(lbl2100)}</text>')

    # --- Panel D (Bottom Right): Mainland China Zero-Baseline Absolute Population (0-16 亿) ---
    p2d = Panel(835, 575, 555, 305, 1970, 2100, 0, 16.0)
    draw_frame(
        el, p2d,
        "D. 中国大陆总人口独立绝对坐标（0–16 亿零基线，V2 结构四情景）",
        f"主航道关口：2021达峰(14.13亿) → 2050({b2050/100:.2f}亿) → {sub1b_yr}破10亿 → 2100({b2100/100:.2f}亿)",
        [(y, str(y)) for y in [1970, 1990, 2010, 2025, 2050, 2075, 2100]],
        [(v, f"{v}亿") for v in [0, 4, 8, 10, 12, 14, 16]],
        "年份（1970–2100）",
        "中国大陆总人口（亿人，零基线）",
        forecast_x=2025,
    )
    el.append(f'<line x1="{p2d.x}" y1="{p2d.py(10.0):.1f}" x2="{p2d.x + p2d.w}" y2="{p2d.py(10.0):.1f}" stroke="#CBD5E1" stroke-width="1" stroke-dasharray="4,3"/>')
    el.append(p2d.band(xp, [v / 100.0 for v in plo], [v / 100.0 for v in phi], C["chn"], 0.14))

    xh_chn, yh_chn = series_slice("CHN_baseline", "pop_m", 1970, 2025)
    el.append(p2d.polyline(xh_chn, [v / 100.0 for v in yh_chn], C["chn"], 2.9))
    el.append(p2d.polyline(xp2, [v / 100.0 for v in ypb], C["chn"], 2.9))
    el.append(p2d.polyline(xp2, [v / 100.0 for v in phi], C["chn_hi"], 1.8, "7,4"))
    el.append(p2d.polyline(xp2, [v / 100.0 for v in ypun], C["chn_un"], 1.6, "5,4"))
    el.append(p2d.polyline(xp2, [v / 100.0 for v in plo], C["chn_lo"], 1.8, "2,3"))

    callout(el, p2d, 2021, 14.126, -24, -22, ["2021 历史峰值 14.13亿"], C["chn"])
    callout(el, p2d, 2050, b2050 / 100.0, -28, 30, [f"2050 主航道: {b2050/100:.2f}亿", f"(托底{hi2050/100:.2f} / 压力{lo2050/100:.2f}亿)"], C["chn"])
    callout(el, p2d, sub1b_yr, 9.95, -30, 28, [f"{sub1b_yr} 主航道跌破 10 亿关口"], C["chn_lo"])

    place_right_labels(el, p2d, [
        (un2100 / 100.0, f"UN中方案 {un2100/100:.2f}亿", C["chn_un"]),
        (hi2100 / 100.0, f"政策托底 {hi2100/100:.2f}亿", C["chn_hi"]),
        (b2100 / 100.0, f"主航道 {b2100/100:.2f}亿", C["chn"]),
        (lo2100 / 100.0, f"深度压力 {lo2100/100:.2f}亿", C["chn_lo"]),
    ], min_gap=13.5)

    el.append(f'<text x="36" y="938" font-size="11" fill="{C["muted"]}">注：2100年总人口留存率排序：日本 50.9% &gt; 韩国 44.0% &gt; 联合国中方案 {un2100/p_chn*100:.1f}% &gt; 中国政策托底 {hi2100/p_chn*100:.1f}% &gt; 中国主航道 {b2100/p_chn*100:.1f}% ({b2100/100:.2f}亿) &gt; 台湾 31.1% &gt; 中国深度压力 {lo2100/p_chn*100:.1f}% ({lo2100/100:.2f}亿)。</text>')
    el.append("</svg>")

    out_p = os.path.join(OUT_DIR, "chart2_total_population_1970_2100.svg")
    with open(out_p, "w", encoding="utf-8") as f:
        f.write("\n".join(el))
    return out_p


def build_chart3():
    W, H = 1520, 920
    el = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" style="width:100%;height:auto;max-width:{W}px;display:block;margin:0 auto;" font-family="{FONT_STACK}">',
        f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>',
        f'<text x="36" y="36" font-size="22" font-weight="800" fill="{C["text"]}">V2 总和生育率（TFR）底层因子三情景拆解曲线（2025–2075）</text>',
        f'<text x="36" y="59" font-size="12.6" fill="{C["sub"]}">公式：TFR(t) = [ (1 − U(t)) × M(t) + B_non(t) ] × Tempo(t) + Pulse_2026(t) —— 基准（主航道）、乐观（政策托底）、悲观（深度压力）三档情景在每个子因子上均有独立轨迹。</text>',
    ]

    leg3 = [
        (C["chn"], "solid", "基准 / 主航道（U→30%, M→1.13, MAC→32.2 → TFR 0.82）"),
        (C["chn_hi"], "dash", "乐观 / 政策托底（U→22%, M→1.28, MAC→31.4 → TFR 1.05）"),
        (C["chn_lo"], "dot", "悲观 / 深度压力（U→38%, M→1.00, MAC→32.8 → TFR 0.65）"),
        (C["cdr"], "dash", "无推迟折扣的终身生育率 Quantum TFR（仅基准参照）"),
    ]
    lx = 36
    for col, st, txt in leg3:
        dsh = ' stroke-dasharray="6,4"' if st == "dash" else (' stroke-dasharray="2,3"' if st == "dot" else "")
        el.append(f'<line x1="{lx}" y1="84" x2="{lx+22}" y2="84" stroke="{col}" stroke-width="2.6"{dsh}/>')
        el.append(f'<text x="{lx+27}" y="88" font-size="11.0" font-weight="600" fill="{C["text"]}">{esc(txt)}</text>')
        lx += 362 if lx < 1000 else 320

    def plot_3scen(p, field, scale=1.0, band_color=C["chn"], show_quantum=False, labels_fmt=None):
        xs_l, y_lo = series_slice("CHN_low", field, 2025, 2075)
        _, y_hi = series_slice("CHN_high", field, 2025, 2075)
        _, y_b = series_slice("CHN_baseline", field, 2025, 2075)
        y_lo = [v * scale for v in y_lo]
        y_hi = [v * scale for v in y_hi]
        y_b = [v * scale for v in y_b]
        # Build polygon regardless of which scenario is higher/lower numerically
        poly_lo = [min(a, b) for a, b in zip(y_lo, y_hi)]
        poly_hi = [max(a, b) for a, b in zip(y_lo, y_hi)]
        el.append(p.band(xs_l, poly_lo, poly_hi, band_color, 0.14))
        if show_quantum:
            xq, yq = series_slice("CHN_baseline", "quantum_tfr", 2025, 2075)
            el.append(p.polyline(xq, yq, C["cdr"], 1.8, "5,4", 0.9))
        el.append(p.polyline(xs_l, y_b, C["chn"], 2.9))
        el.append(p.polyline(xs_l, y_hi, C["chn_hi"], 2.0, "6,4"))
        el.append(p.polyline(xs_l, y_lo, C["chn_lo"], 2.0, "2,3"))
        # 2025 anchor dot
        el.append(f'<circle cx="{p.px(2025):.1f}" cy="{p.py(y_b[0]):.1f}" r="3.8" fill="{C["chn"]}" stroke="#FFF" stroke-width="1.2"/>')
        if labels_fmt:
            place_right_labels(el, p, [
                (y_hi[-1], labels_fmt("乐观", y_hi[-1]), C["chn_hi"]),
                (y_b[-1], labels_fmt("基准", y_b[-1]), C["chn"]),
                (y_lo[-1], labels_fmt("悲观", y_lo[-1]), C["chn_lo"]),
            ], min_gap=14.0)

    # Panel A (Top Left): Lifelong Never-Married Rate U(t)
    pa = Panel(96, 152, 555, 300, 2025, 2075, 0, 45)
    draw_frame(
        el, pa,
        "A. 终身不婚率 U(t)：双侧婚恋收缩核心变量（%）",
        "女性经济独立 + 男性婚房/彩礼前置成本与离婚风险预期（2025 起点 18.0%）",
        [(y, str(y)) for y in range(2025, 2076, 10)],
        [(v, f"{v}%") for v in range(0, 46, 10)],
        "年份（2025–2075）",
        "终身不婚率 U（%，零基线）",
        forecast_x=None,
    )
    plot_3scen(pa, "never_married_pct", labels_fmt=lambda nm, v: f"{nm} {v:.1f}%")
    callout(el, pa, 2035, 25.8, -16, 46, ["2035 基准 25.8%", "(悲观 31.7% / 乐观 20.3%)"], C["chn"])

    # Panel B (Top Right): Completed Fertility of Ever-Married Women M(t)
    pb = Panel(835, 152, 555, 300, 2025, 2075, 0.8, 1.5)
    draw_frame(
        el, pb,
        "B. 已婚女性平均生育数 M(t)：成本与有效婚期约束",
        "房价/教育内卷/养育成本与离结比压缩二孩意愿（2025 起点 1.28）",
        [(y, str(y)) for y in range(2025, 2076, 10)],
        [(v, f"{v:.1f}") for v in [0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5]],
        "年份（2025–2075）",
        "已婚平均生育数 M（子/已婚妇女）",
        forecast_x=None,
    )
    el.append(f'<line x1="{pb.x}" y1="{pb.py(1.0):.1f}" x2="{pb.x + pb.w}" y2="{pb.py(1.0):.1f}" stroke="#94A3B8" stroke-width="1.0" stroke-dasharray="4,3"/>')
    el.append(f'<text x="{pb.x + 8}" y="{pb.py(1.0) - 5:.1f}" font-size="10.0" fill="#64748B">独生子女参考线 M = 1.00</text>')
    plot_3scen(pb, "marital_fert", labels_fmt=lambda nm, v: f"{nm} {v:.2f}")
    callout(el, pb, 2035, 1.18, 16, -42, ["2035 基准 1.18", "(政策托底稳守 1.28)"], C["chn"])

    # Panel C (Bottom Left): Tempo Discount Factor Tempo(t) & MAC annotations
    pc = Panel(96, 560, 555, 290, 2025, 2075, 0.80, 1.04)
    draw_frame(
        el, pc,
        "C. Bongaarts–Feeney 推迟折扣因子 Tempo(t) = 1 − 0.55·dMAC/dt",
        "平均生育年龄后移期间压低时期 TFR；2055 后 MAC 逼近天花板，折扣收敛至 1.00",
        [(y, str(y)) for y in range(2025, 2076, 10)],
        [(v, f"{v:.2f}") for v in [0.80, 0.85, 0.90, 0.95, 1.00]],
        "年份（2025–2075）",
        "Tempo 折扣系数（1.00 = 无推迟扭曲）",
        forecast_x=None,
    )
    el.append(f'<line x1="{pc.x}" y1="{pc.py(1.0):.1f}" x2="{pc.x + pc.w}" y2="{pc.py(1.0):.1f}" stroke="#16A34A" stroke-width="1.2" stroke-dasharray="5,4"/>')
    el.append(f'<text x="{pc.x + 8}" y="{pc.py(1.0) - 6:.1f}" font-size="10.0" font-weight="600" fill="#15803D">1.00（MAC 停止后移，扭曲消退）</text>')
    plot_3scen(pc, "tempo_factor", labels_fmt=lambda nm, v: f"{nm} {v:.3f}")
    callout(el, pc, 2026, 0.882, 26, 22, ["2026–2035 初育推迟最快", "MAC: 29.6→31.1–31.6岁 (折减6%–15%)"], C["chn"])

    # Panel D (Bottom Right): Synthesized TFR(t) vs Quantum TFR
    pd = Panel(835, 560, 555, 290, 2025, 2075, 0.4, 1.3)
    draw_frame(
        el, pd,
        "D. 合成结果：时期总和生育率 TFR(t) 与 Quantum TFR 对照",
        "灰虚线为基准无推迟折扣值；2026 微凸起为 2025 结婚登记 +10.8% 短期缓冲脉冲",
        [(y, str(y)) for y in range(2025, 2076, 10)],
        [(v, f"{v:.1f}") for v in [0.4, 0.6, 0.8, 1.0, 1.2]],
        "年份（2025–2075）",
        "总和生育率 TFR（子/妇女）",
        forecast_x=None,
    )
    el.append(f'<line x1="{pd.x}" y1="{pd.py(1.0):.1f}" x2="{pd.x + pd.w}" y2="{pd.py(1.0):.1f}" stroke="#DC2626" stroke-width="1.0" stroke-dasharray="2,3"/>')
    el.append(f'<text x="{pd.x + 8}" y="{pd.py(1.0) - 5:.1f}" font-size="9.8" fill="#B91C1C">超低生育线 TFR = 1.00</text>')
    plot_3scen(pd, "tfr", show_quantum=True, labels_fmt=lambda nm, v: f"{nm} {v:.2f}")
    callout(el, pd, 2026, 0.971, 20, -40, ["2026 结婚反弹脉冲", "短期缓降至 0.97"], C["chn"])

    el.append(f'<text x="36" y="896" font-size="11" fill="{C["muted"]}">说明：非婚生育贡献 B_non(t) 在东亚长期极低（基准与悲观维持 0.03，政策托底升至 0.05），图中未单列。2075–2100 年各子因子已基本进入稳态平台（U 变化 &lt;0.1pp）。</text>')
    el.append("</svg>")

    out_p = os.path.join(OUT_DIR, "chart3_tfr_factor_decomposition_2025_2075.svg")
    with open(out_p, "w", encoding="utf-8") as f:
        f.write("\n".join(el))
    return out_p


def build_chart4():
    W, H = 1520, 920
    el = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT_STACK}">',
        f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>',
        f'<text x="36" y="40" font-size="22" font-weight="800" fill="{C["text"]}">图四：东亚四地中位数年龄历史轨迹与老龄化深度预估（1970–2100）</text>',
        f'<text x="36" y="62" font-size="12.8" fill="{C["sub"]}">中国 2025–2100 年中位数年龄由 0–100 岁单岁组人口金字塔精确线性插值计算；日韩台锚定 IPSS (2023) / KOSTAT (2022–2072) / NDC (2026–2075)</text>',
    ]

    # Top legend strip
    leg_items = [
        (C["chn"], "solid", "中国主航道 (TFR→0.82)"),
        (C["chn_hi"], "dash", "中国政策托底 (TFR→1.05)"),
        (C["chn_lo"], "dot", "中国深度压力 (TFR→0.65)"),
        (C["chn_un"], "dash", "联合国 WPP 2024 对照"),
        (C["jpn"], "solid", "日本 (IPSS 2023)"),
        (C["kor"], "solid", "韩国 (KOSTAT)"),
        (C["twn"], "solid", "中国台湾 (NDC 2026)"),
    ]
    lx = 36
    for col, st, txt in leg_items:
        dsh = ' stroke-dasharray="6,4"' if st == "dash" else (' stroke-dasharray="2,3"' if st == "dot" else "")
        el.append(f'<line x1="{lx}" y1="86" x2="{lx+22}" y2="86" stroke="{col}" stroke-width="2.6"{dsh}/>')
        el.append(f'<text x="{lx+27}" y="90" font-size="11.0" font-weight="600" fill="{C["text"]}">{esc(txt)}</text>')
        lx += 206

    # Panel A (Left Full Height): 1970 - 2100 Median Age (15 - 85)
    pa = Panel(92, 152, 745, 675, 1970, 2100, 15, 85)
    draw_frame(
        el, pa,
        "A. 东亚四地中位数年龄全景对比（1970–2100，统一线性年龄轴）",
        "实线为 1970–2025 历史与当前基准；虚线及阴影扇区为 2026–2100 推演区间",
        [(y, str(y)) for y in range(1970, 2101, 15)] + [(2100, "2100")],
        [(v, f"{v}岁") for v in range(15, 86, 10)],
        "日历年份（1970–2100，2025 为实测/推演分界线）",
        "人口中位数年龄（岁）",
        forecast_x=2025,
    )
    el.append(f'<text x="{pa.px(2025) + 8:.1f}" y="{pa.y + 18}" font-size="11" font-weight="700" fill="#475569">2025 基准截止 → 预估区间</text>')

    # Demographic stage reference lines (40, 50, 60)
    for age_line, lbl_txt, lcol in [
        (40, "40岁（深度老龄化加速阈）", "#94A3B8"),
        (50, "50岁（超老龄社会平台，日本2026）", "#64748B"),
        (60, "60岁（半数人口步入花甲）", "#B91C1C"),
    ]:
        yy = pa.py(age_line)
        el.append(f'<line x1="{pa.x}" y1="{yy:.1f}" x2="{pa.x + pa.w}" y2="{yy:.1f}" stroke="{lcol}" stroke-width="1.0" stroke-dasharray="4,4" stroke-opacity="0.7"/>')
        el.append(f'<text x="{pa.x + 8:.1f}" y="{yy - 5:.1f}" font-size="9.8" font-weight="600" fill="{lcol}">{esc(lbl_txt)}</text>')

    # China uncertainty band (policy high vs deep low)
    xp, y_hi_age = series_slice("CHN_low", "median_age", 2025, 2100)    # low fertility -> higher median age
    _, y_lo_age = series_slice("CHN_high", "median_age", 2025, 2100)    # high fertility -> lower median age
    el.append(pa.band(xp, y_lo_age, y_hi_age, C["chn"], 0.14))

    # Peer curves
    for key, col in [("JPN", C["jpn"]), ("KOR", C["kor"]), ("TWN", C["twn"])]:
        xh, yh = series_slice(key, "median_age", 1970, 2025)
        xp2, yp2 = series_slice(key, "median_age", 2025, 2100)
        el.append(pa.polyline(xh, yh, col, 2.2))
        el.append(pa.polyline(xp2, yp2, col, 2.1, "6,4"))

    # China curves
    xh, yh = series_slice("CHN_baseline", "median_age", 1970, 2025)
    xp2, yp_base = series_slice("CHN_baseline", "median_age", 2025, 2100)
    _, yp_un = series_slice("CHN_un_wpp", "median_age", 2025, 2100)
    el.append(pa.polyline(xh, yh, C["chn"], 3.1))
    el.append(pa.polyline(xp2, yp_base, C["chn"], 3.0))
    el.append(pa.polyline(xp2, y_lo_age, C["chn_hi"], 1.8, "7,4"))
    el.append(pa.polyline(xp2, y_hi_age, C["chn_lo"], 1.8, "2,3"))
    el.append(pa.polyline(xp2, yp_un, C["chn_un"], 1.7, "5,4", 0.9))

    # Right-edge labels on Panel A
    def last_val(key):
        return S[key][-1]["median_age"]
    place_right_labels(el, pa, [
        (last_val("CHN_low"), f"压力 {last_val('CHN_low'):.1f}岁", C["chn_lo"]),
        (last_val("CHN_baseline"), f"主航道 {last_val('CHN_baseline'):.1f}岁", C["chn"]),
        (last_val("CHN_high"), f"托底 {last_val('CHN_high'):.1f}岁", C["chn_hi"]),
        (last_val("CHN_un_wpp"), f"UN {last_val('CHN_un_wpp'):.1f}岁", C["chn_un"]),
        (last_val("TWN"), f"台湾 {last_val('TWN'):.1f}岁", C["twn"]),
        (last_val("KOR"), f"韩国 {last_val('KOR'):.1f}岁", C["kor"]),
        (last_val("JPN"), f"日本 {last_val('JPN'):.1f}岁", C["jpn"]),
    ], min_gap=15.0)

    # Key callouts on Panel A
    callout(el, pa, 1970, 29.0, 22, -40, ["1970 日本 29.0岁", "领先中韩台约10年"], C["jpn"])
    callout(el, pa, 2025, 40.96, -125, -48, ["2025 中国 ~41.0岁", "仍比日本年轻约9岁"], C["chn"])
    callout(el, pa, 2048, 54.85, -135, -56, ["2048 中国超越日本", "达 ~55岁（加速赶超）"], C["chn"])
    callout(el, pa, 2060, 60.96, -130, 56, ["2060 中韩同步破60岁", "1962–73婴儿潮达高龄"], C["chn"])

    # Panel B (Top Right): Zoomed 2020 - 2075 (35 - 70)
    pb = Panel(975, 152, 435, 305, 2020, 2075, 35, 70)
    draw_frame(
        el, pb,
        "B. 2020–2075 核心老龄化窗口放大（35–70岁）",
        "中国中位数年龄未来 25 年（2025→2050）预计骤升 +15.0 岁",
        [(y, str(y)) for y in [2020, 2030, 2040, 2050, 2060, 2070, 2075]],
        [(v, f"{v}岁") for v in range(35, 71, 5)],
        "",
        "中位数年龄（岁）",
        forecast_x=2025,
    )
    xp_z, yhi_z = series_slice("CHN_low", "median_age", 2025, 2075)
    _, ylo_z = series_slice("CHN_high", "median_age", 2025, 2075)
    el.append(pb.band(xp_z, ylo_z, yhi_z, C["chn"], 0.14))
    for key, col in [("JPN", C["jpn"]), ("KOR", C["kor"]), ("TWN", C["twn"])]:
        xh_z, yh_z = series_slice(key, "median_age", 2020, 2025)
        xp2_z, yp2_z = series_slice(key, "median_age", 2025, 2075)
        el.append(pb.polyline(xh_z, yh_z, col, 2.0))
        el.append(pb.polyline(xp2_z, yp2_z, col, 1.9, "6,4"))
    xh_z, yh_z = series_slice("CHN_baseline", "median_age", 2020, 2025)
    xp2_z, yp_base_z = series_slice("CHN_baseline", "median_age", 2025, 2075)
    _, yp_un_z = series_slice("CHN_un_wpp", "median_age", 2025, 2075)
    el.append(pb.polyline(xh_z, yh_z, C["chn"], 2.9))
    el.append(pb.polyline(xp2_z, yp_base_z, C["chn"], 2.8))
    el.append(pb.polyline(xp2_z, ylo_z, C["chn_hi"], 1.7, "7,4"))
    el.append(pb.polyline(xp2_z, yhi_z, C["chn_lo"], 1.7, "2,3"))
    el.append(pb.polyline(xp2_z, yp_un_z, C["chn_un"], 1.5, "5,4", 0.85))
    place_right_labels(el, pb, [
        (yhi_z[-1], f"压力 {yhi_z[-1]:.1f}", C["chn_lo"]),
        (yp_base_z[-1], f"主 {yp_base_z[-1]:.1f}", C["chn"]),
        (ylo_z[-1], f"托 {ylo_z[-1]:.1f}", C["chn_hi"]),
        (yp_un_z[-1], f"UN {yp_un_z[-1]:.1f}", C["chn_un"]),
        (S["KOR"][2075 - 1970]["median_age"], f"韩 {S['KOR'][2075 - 1970]['median_age']:.1f}", C["kor"]),
        (S["JPN"][2075 - 1970]["median_age"], f"日 {S['JPN'][2075 - 1970]['median_age']:.1f}", C["jpn"]),
    ], min_gap=13.5)

    # Panel C (Bottom Right): Summary KPI Card / Aging Speed Comparison
    pc_x, pc_y, pc_w, pc_h = 917, 510, 585, 345
    el.append(f'<rect x="{pc_x}" y="{pc_y}" width="{pc_w}" height="{pc_h}" rx="10" fill="{C["card"]}" stroke="#E2E8F0" stroke-width="1"/>')
    el.append(f'<text x="{pc_x + 20}" y="{pc_y + 28}" font-size="14.5" font-weight="700" fill="{C["text"]}">C. 中位数年龄关键节点对照表（单位：岁）</text>')
    el.append(f'<text x="{pc_x + 20}" y="{pc_y + 47}" font-size="11.0" fill="{C["sub"]}">老龄化速度对比：中国 2000→2050 跃升 +27.0 岁（同期日本 +13.5 岁）</text>')

    cols = [pc_x + 24, pc_x + 92, pc_x + 178, pc_x + 266, pc_x + 346, pc_x + 422, pc_x + 498]
    headers = ["年份", "中国主航道", "中国托底/压力", "UN对照", "日本", "韩国", "台湾"]
    ty = pc_y + 80
    el.append(f'<rect x="{pc_x + 16}" y="{ty - 18}" width="{pc_w - 32}" height="28" rx="5" fill="#F1F5F9"/>')
    for cx_p, htxt in zip(cols, headers):
        anc = "start" if cx_p == cols[0] else "middle"
        el.append(f'<text x="{cx_p}" y="{ty}" text-anchor="{anc}" font-size="11.0" font-weight="700" fill="{C["text"]}">{esc(htxt)}</text>')

    tbl_years = [1970, 2000, 2025, 2035, 2040, 2050, 2060, 2075, 2100]
    for idx, yr in enumerate(tbl_years):
        ry = ty + 28 + idx * 25
        if yr == 2025:
            el.append(f'<rect x="{pc_x + 16}" y="{ry - 16}" width="{pc_w - 32}" height="23" rx="4" fill="#FEF2F2"/>')
        elif idx % 2 == 1:
            el.append(f'<rect x="{pc_x + 16}" y="{ry - 16}" width="{pc_w - 32}" height="23" fill="#F8FAFC"/>')
        i = yr - 1970
        cb = S["CHN_baseline"][i]["median_age"]
        ch = S["CHN_high"][i]["median_age"]
        cl = S["CHN_low"][i]["median_age"]
        cu = S["CHN_un_wpp"][i]["median_age"]
        jp = S["JPN"][i]["median_age"]
        kr = S["KOR"][i]["median_age"]
        tw = S["TWN"][i]["median_age"]
        yr_lbl = f"{yr}*" if yr == 2025 else str(yr)
        rng_lbl = f"{ch:.1f}–{cl:.1f}" if yr > 2025 else "—"
        vals = [yr_lbl, f"{cb:.1f}", rng_lbl, f"{cu:.1f}", f"{jp:.1f}", f"{kr:.1f}", f"{tw:.1f}"]
        for j, (cx_p, vtxt) in enumerate(zip(cols, vals)):
            anc = "start" if j == 0 else "middle"
            fw = "700" if (j in (0, 1) or yr == 2025) else "500"
            fc = C["chn"] if (j == 1 and yr >= 2025) else C["text"]
            el.append(f'<text x="{cx_p}" y="{ry}" text-anchor="{anc}" font-size="11.0" font-weight="{fw}" fill="{fc}">{esc(vtxt)}</text>')

    el.append(f'<text x="{pc_x + 20}" y="{pc_y + pc_h - 14}" font-size="9.8" fill="{C["muted"]}">*2025 为当前基准年。2100 年极端高值源自持续 TFR≈0.82 与预期寿命升至 ~90.5 岁的结构叠加。</text>')
    el.append(f'<text x="36" y="896" font-size="11" fill="{C["muted"]}">方法说明：中位数年龄指将总人口按年龄从小到大排序时处于正中间（累积 50%）的年龄值。日本/韩国/台湾远期趋稳源于其官方预测假定远期 TFR 分别收敛于 ~1.30 / ~1.08 / ~0.85。</text>')
    el.append("</svg>")

    out_p = os.path.join(OUT_DIR, "chart4_median_age_1970_2100.svg")
    with open(out_p, "w", encoding="utf-8") as f:
        f.write("\n".join(el))
    return out_p


def build_chart5():
    W, H = 1520, 960
    el = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT_STACK}">',
        f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>',
        f'<text x="36" y="40" font-size="22" font-weight="800" fill="{C["text"]}">图五：中国人口年龄金字塔演变（2025–2100，每 15 年一帧 · 主航道 TFR→0.82）</text>',
        f'<text x="36" y="62" font-size="12.8" fill="{C["sub"]}">统一按当期总人口占比（%）归一化横轴（±7%），直观呈现“纺锤型（2025）→ 倒梯形（2055）→ 倒锥子型（2085–2100）”结构翻转；虚线标出 15 岁 / 65 岁劳动年龄边界</text>',
        # Legend strip
        f'<rect x="36" y="76" width="16" height="11" rx="2" fill="#1D5B9B"/>',
        f'<text x="58" y="86" font-size="11.5" font-weight="700" fill="{C["text"]}">男性（左）</text>',
        f'<rect x="136" y="76" width="16" height="11" rx="2" fill="#C81D25"/>',
        f'<text x="158" y="86" font-size="11.5" font-weight="700" fill="{C["text"]}">女性（右）</text>',
        f'<line x1="250" y1="81" x2="278" y2="81" stroke="#64748B" stroke-width="1.4" stroke-dasharray="4,3"/>',
        f'<text x="284" y="86" font-size="11.2" fill="{C["sub"]}">15 岁 / 65 岁分界线</text>',
        f'<line x1="420" y1="81" x2="448" y2="81" stroke="#7C3AED" stroke-width="2.0"/>',
        f'<text x="454" y="86" font-size="11.2" fill="#6D28D9">当期中位数年龄位置</text>',
    ]

    pyr_meta = D["pyramids"]
    years = pyr_meta["years"]          # [2025, 2040, 2055, 2070, 2085, 2100]
    age_labels = pyr_meta["age_labels"]
    base_pyrs = pyr_meta["CHN_baseline"]
    n_bins = len(age_labels)           # 21 (0-4 .. 95-99, 100+)

    cols, rows = 3, 2
    card_w, card_h = 468, 392
    gap_x, gap_y = 22, 22
    start_x, start_y = 36, 106
    max_pct = 7.0

    for idx, yr in enumerate(years):
        r = idx // cols
        c = idx % cols
        cx = start_x + c * (card_w + gap_x)
        cy = start_y + r * (card_h + gap_y)

        rec = S["CHN_baseline"][yr - 1970]
        p = base_pyrs[str(yr)]
        male = p["male"]
        female = p["female"]
        tot = sum(male) + sum(female)
        med = rec["median_age"]
        s65 = rec["share_65"]

        # Card
        el.append(f'<rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="10" fill="{C["card"]}" stroke="#E2E8F0" stroke-width="1"/>')
        badge_bg = "#FEF2F2" if yr == 2025 else ("#F1F5F9" if yr < 2085 else "#FDF2F8")
        el.append(f'<rect x="{cx + 14}" y="{cy + 12}" width="66" height="24" rx="5" fill="{badge_bg}"/>')
        el.append(f'<text x="{cx + 47}" y="{cy + 28}" text-anchor="middle" font-size="14" font-weight="800" fill="{C["chn"] if yr == 2025 else C["text"]}">{yr}</text>')
        el.append(f'<text x="{cx + 92}" y="{cy + 28}" font-size="11.4" font-weight="700" fill="{C["text"]}">总人口 {tot / 100:.2f} 亿  ·  中位数 {med:.1f} 岁  ·  65+ 占 {s65:.1f}%</text>')

        # Plot box inside card
        px0 = cx + 52
        pw = card_w - 72
        mid_x = px0 + pw / 2.0
        py0 = cy + 48
        ph = card_h - 84
        band_h = ph / n_bins

        # Subtle background gridlines (-6%, -3%, 0, +3%, +6%)
        for pct in [-6, -3, 0, 3, 6]:
            gx = mid_x + (pct / max_pct) * (pw / 2.0)
            sw = "1.2" if pct == 0 else "0.8"
            sc = "#94A3B8" if pct == 0 else "#E2E8F0"
            dsh = "" if pct == 0 else ' stroke-dasharray="2,3"'
            el.append(f'<line x1="{gx:.1f}" y1="{py0}" x2="{gx:.1f}" y2="{py0 + ph}" stroke="{sc}" stroke-width="{sw}"{dsh}/>')
            el.append(f'<text x="{gx:.1f}" y="{py0 + ph + 16}" text-anchor="middle" font-size="9.5" fill="{C["muted"]}">{abs(pct)}%</text>')

        # Bars (bottom = 0-4, top = 100+)
        for b in range(n_bins):
            by = py0 + ph - (b + 1) * band_h + 0.8
            bh = max(1.0, band_h - 1.6)
            mp = male[b] / tot * 100.0
            fp = female[b] / tot * 100.0
            mw = min(pw / 2.0, (mp / max_pct) * (pw / 2.0))
            fw = min(pw / 2.0, (fp / max_pct) * (pw / 2.0))
            el.append(f'<rect x="{mid_x - mw:.2f}" y="{by:.2f}" width="{mw:.2f}" height="{bh:.2f}" fill="#1D5B9B" fill-opacity="0.88"/>')
            el.append(f'<rect x="{mid_x:.2f}" y="{by:.2f}" width="{fw:.2f}" height="{bh:.2f}" fill="#C81D25" fill-opacity="0.86"/>')
            # Y-axis age labels every 10 years + 100+
            if b % 2 == 0 or b == n_bins - 1:
                lbl = "100+" if b == n_bins - 1 else f"{b * 5}"
                el.append(f'<text x="{px0 - 6}" y="{by + bh / 2 + 3:.1f}" text-anchor="end" font-size="9.2" fill="{C["sub"]}">{lbl}</text>')

        # Horizontal boundary lines at age 15 (b=3) and 65 (b=13)
        for age_mark in [15, 65]:
            ly = py0 + ph - (age_mark / 5.0) * band_h
            el.append(f'<line x1="{px0}" y1="{ly:.1f}" x2="{px0 + pw}" y2="{ly:.1f}" stroke="#475569" stroke-width="1.0" stroke-dasharray="4,3" stroke-opacity="0.72"/>')

        # Median age line (purple)
        med_y = py0 + ph - (min(100.0, med) / 5.0) * band_h
        el.append(f'<line x1="{px0}" y1="{med_y:.1f}" x2="{px0 + pw}" y2="{med_y:.1f}" stroke="#7C3AED" stroke-width="2.0" stroke-opacity="0.92"/>')
        el.append(f'<text x="{px0 + pw - 2}" y="{med_y - 3:.1f}" text-anchor="end" font-size="9.2" font-weight="700" fill="#6D28D9">中位 {med:.1f}岁</text>')

    el.append(f'<text x="36" y="936" font-size="11" fill="{C["muted"]}">说明：每条横柱代表该 5 岁年龄组单性别占当期总人口的百分比（同一横轴尺度 ±7% 便于跨期对比形状演变）。2100 年顶部 100+ 开放组因预期寿命升至 ~90.5 岁且低龄组极窄而显著抬升。</text>')
    el.append("</svg>")

    out_p = os.path.join(OUT_DIR, "chart5_population_pyramid_2025_2100.svg")
    with open(out_p, "w", encoding="utf-8") as f:
        f.write("\n".join(el))
    return out_p


def build_chart6():
    """普惠公托（0–12 岁）中性方案年度预算与分龄成本结构（2026–2050）。"""
    if CC is None:
        print("Skip chart6: data/childcare_cost_2026_2050.json not found; run scripts/model_childcare.py first.")
        return None
    W, H = 1320, 760
    el = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" style="width:100%;height:auto;max-width:{W}px;display:block;margin:0 auto;" font-family="{FONT_STACK}">',
        f'<rect width="{W}" height="{H}" fill="{C["bg"]}"/>',
        f'<text x="36" y="40" font-size="22" font-weight="800" fill="{C["text"]}">图六：普惠公托（0–12 岁）中性方案年度预算与分龄成本结构（2026–2050）</text>',
        f'<text x="36" y="64" font-size="12.8" fill="{C["sub"]}">不再按“792 万新生儿 × 单孩成本”粗算：单岁队列 × 分龄真实使用率 × 分项单位成本 − 既有公办投入；2026 年起步 30% → 2030 年达产 100%，2025 年不变价。</text>',
    ]
    # Legend
    leg = [
        ("#C81D25", "0–2 岁全日制公托"),
        ("#D97706", "3–5 岁免费公幼 + 延时"),
        ("#1D5B9B", "6–12 岁课后 + 寒暑假"),
    ]
    lx = 36
    for col, txt in leg:
        el.append(f'<rect x="{lx}" y="82" width="16" height="12" rx="2" fill="{col}" fill-opacity="0.92"/>')
        el.append(f'<text x="{lx + 22}" y="93" font-size="11.5" font-weight="600" fill="{C["text"]}">{esc(txt)}</text>')
        lx += 210
    el.append('<line x1="670" y1="88" x2="700" y2="88" stroke="#475569" stroke-width="2.2" stroke-dasharray="6,4"/>')
    el.append(f'<text x="706" y="93" font-size="11.5" font-weight="600" fill="{C["text"]}">满覆盖年化目标（未计达产进度）</text>')

    p = Panel(100, 150, 900, 430, 2026, 2051, 0, 7000)
    draw_frame(
        el, p,
        "年度财政预算（堆叠柱）与满覆盖年化目标（虚线）",
        "预算在 2030 年达产后见顶，随后随 0–12 岁队列收缩自动下降",
        [(y, str(y)) for y in [2026, 2030, 2035, 2040, 2045, 2050]],
        [(v, f"{v:,}") for v in range(0, 7001, 1000)],
        "年份（2026–2050）",
        "年度财政预算 / 目标年化（亿元，2025 年不变价）",
        forecast_x=None,
    )
    series = CC["neutral_series"]
    bar_w = 22.0
    for r in series:
        x = p.px(r["year"]) - bar_w / 2.0
        parts = [
            (r["cost_u3_yi"] * r["ramp"], "#C81D25"),
            (r["cost_pre_yi"] * r["ramp"], "#D97706"),
            (r["cost_sch_yi"] * r["ramp"], "#1D5B9B"),
        ]
        cum = 0.0
        for val, col in parts:
            top = cum + val
            y_top = p.py(top)
            y_bot = p.py(cum)
            el.append(f'<rect x="{x:.1f}" y="{y_top:.1f}" width="{bar_w:.1f}" height="{max(0.0, y_bot - y_top):.1f}" fill="{col}" fill-opacity="0.88"/>')
            cum = top

    # Target full-coverage line
    xs = [r["year"] for r in series]
    ys = [r["cost_target_yi"] for r in series]
    el.append(p.polyline(xs, ys, "#475569", 2.4, "6,4"))
    # Key callout at the 2030 peak
    r2030 = next(r for r in series if r["year"] == 2030)
    callout(el, p, 2030, r2030["cost_budget_yi"], 30, -64, ["2030 达产峰值 4,994 亿", "占 GDP 0.30%"], "#B45309")
    el.append(f'<text x="36" y="632" font-size="12.2" font-weight="700" fill="{C["text"]}">关键节点：2026 起步预算 1,970 亿元（0.14% GDP）→ 2030 达产峰值 4,994 亿元（0.30% GDP）→ 2050 年 3,236 亿元（0.11% GDP）</text>')

    # Right summary card
    cx, cy, cw, ch = 1030, 150, 254, 430
    el.append(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="10" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1.2"/>')
    el.append(f'<text x="{cx + 16}" y="{cy + 26}" font-size="14" font-weight="800" fill="{C["text"]}">正向循环账本（2030）</text>')
    el.append(f'<text x="{cx + 16}" y="{cy + 44}" font-size="10.8" fill="{C["muted"]}">中性方案达产年 · 2025 年不变价</text>')
    rows = [
        ("年度财政预算", "4,994 亿元", "#C81D25"),
        ("占 GDP 比重", "0.30%", "#C81D25"),
        ("扣税收回收净成本", "3,402 亿元", "#1D5B9B"),
        ("净成本占 GDP", "0.21%", "#1D5B9B"),
        ("托育 / 课后岗位", "350 万人", "#0F766E"),
        ("女性新增就业", "192 万人", "#0F766E"),
        ("新增 GDP", "3,461 亿元", "#0F766E"),
        ("单孩 0–12 累计补贴", "6.27 万元", "#7C3AED"),
        ("终身税收现值（3%）", "24.6 万元", "#7C3AED"),
        ("毛税收覆盖倍数", "3.9×", "#7C3AED"),
        ("2026–2050 多出生", "2,792 万人", "#7C3AED"),
    ]
    ry = cy + 72
    for label, val, col in rows:
        el.append(f'<text x="{cx + 16}" y="{ry}" font-size="11.2" fill="{C["sub"]}">{esc(label)}</text>')
        el.append(f'<text x="{cx + cw - 16}" y="{ry}" text-anchor="end" font-size="12.2" font-weight="800" fill="{col}">{esc(val)}</text>')
        el.append(f'<line x1="{cx + 16}" y1="{ry + 7}" x2="{cx + cw - 16}" y2="{ry + 7}" stroke="#F1F5F9" stroke-width="1"/>')
        ry += 32

    el.append(f'<text x="36" y="646" font-size="11.2" fill="{C["muted"]}">口径说明：0–2 岁入托率由家庭照护结构分段加总（中性约 30%）；3–5 岁免费化覆盖在园儿童，延时仅覆盖约 55% 在园家庭；6–12 岁课后/假期参与率随年龄递减。</text>')
    el.append(f'<text x="36" y="668" font-size="11.2" fill="{C["muted"]}">预算 = 满覆盖目标 × 分年达产率（2026:30% / 2027:50% / 2028:70% / 2029:85% / 2030+:100%）。净成本已扣静态税收回收（支出乘数 1.3×16% + 女性新增就业 16%），未计二次乘数与其他公共服务成本。</text>')
    el.append(f'<text x="36" y="690" font-size="11.2" fill="{C["muted"]}">数据与模型：scripts/model_childcare.py → data/childcare_cost_2026_2050.json；人口分母来自本项目 V2 单岁组队列（2025 实测校准，主航道 TFR→0.82）。</text>')
    el.append(f'<text x="36" y="712" font-size="11.2" font-weight="600" fill="#1D5B9B">财政占比：按 2025 年全国一般公共预算支出约 30 万亿元计，中性满覆盖 6,565 亿占 2.19%、2030 峰值 4,994 亿占 1.67%、1 万亿上限占 3.33%；扣静态税收回收后净成本分别占 1.49% / 1.13% / 2.26%。</text>')
    el.append("</svg>")

    out_p = os.path.join(OUT_DIR, "chart6_childcare_cost_2026_2050.svg")
    with open(out_p, "w", encoding="utf-8") as f:
        f.write("\n".join(el))
    return out_p


if __name__ == "__main__":
    p1 = build_chart1()
    p2 = build_chart2()
    p3 = build_chart3()
    p4 = build_chart4()
    p5 = build_chart5()
    p6 = build_chart6()
    print("Generated SVGs:", p1, p2, p3, p4, p5, p6 if p6 else "(chart6 skipped)")
