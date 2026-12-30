#!/usr/bin/env python3
"""
Build self-contained interactive HTML artifact for East Asia Birth Rate & Total Population Projections.
"""

import json
import os
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))
import model_demographics as md
import model_childcare as mc

DATA_PATH = str(ROOT_DIR / "data" / "east_asia_demographics_1970_2100.json")
DOCS_DIR = str(ROOT_DIR / "docs")
os.makedirs(DOCS_DIR, exist_ok=True)

with open(DATA_PATH, "r", encoding="utf-8") as f:
    payload = json.load(f)

male2025, female2025 = md.build_china_2025_pyramid()
# Calibrate base_mult & fert_cal identically to Python model for exact parity in JS live simulator
lo_m, hi_m = 0.4, 3.0
for _ in range(40):
    mid_m = 0.5 * (lo_m + hi_m)
    d_try = sum(male2025[a] * md.gompertz_qx(a, "M", mid_m) + female2025[a] * md.gompertz_qx(a, "F", mid_m) for a in range(101))
    if d_try < 11.31:
        lo_m = mid_m
    else:
        hi_m = mid_m
base_mult = 0.5 * (lo_m + hi_m)
w2025 = md.fertility_schedule(29.6)
fert_cal = 7.92 / (0.98 * sum(w2025[a] * female2025[a] for a in range(15, 50)))

payload["pyramid_2025"] = {
    "male": [round(x, 5) for x in male2025],
    "female": [round(x, 5) for x in female2025],
    "base_mult": round(base_mult, 6),
    "fert_cal": round(fert_cal, 6),
}

json_blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>东亚参照下的人口出生率与总人口预估</title>
<style>
  :root {
    --bg: #F8FAFC;
    --card: #FFFFFF;
    --border: #E2E8F0;
    --text: #0F172A;
    --sub: #475569;
    --muted: #64748B;
    --chn: #C81D25;
    --chn-hi: #E06D53;
    --chn-lo: #7A1C24;
    --chn-un: #8B6B3E;
    --custom: #7C3AED;
    --jpn: #1D5B9B;
    --kor: #008B74;
    --twn: #D97706;
    --accent-bg: #F1F5F9;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', -apple-system, BlinkMacSystemFont, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.58;
    padding: 24px 20px 56px;
  }
  .container { max-width: 1360px; margin: 0 auto; }
  header {
    background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
    color: #F8FAFC;
    border-radius: 16px;
    padding: 28px 32px;
    margin-bottom: 20px;
    box-shadow: 0 10px 28px rgba(15,23,42,0.12);
  }
  .badge-row { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
  .badge {
    font-size: 12px; font-weight: 600; padding: 4px 10px; border-radius: 999px;
    background: rgba(255,255,255,0.12); color: #E2E8F0; letter-spacing: 0.2px;
  }
  .badge.highlight { background: rgba(200,29,37,0.85); color: #FFF; }
  header h1 { font-size: 25px; font-weight: 800; margin-bottom: 8px; letter-spacing: -0.3px; }
  header p { font-size: 14px; color: #CBD5E1; max-width: 1120px; }

  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 14px;
    margin-bottom: 22px;
  }
  @media (max-width: 980px) { .kpi-grid { grid-template-columns: repeat(2, 1fr); } }
  @media (max-width: 560px) { .kpi-grid { grid-template-columns: 1fr; } }
  .kpi-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 18px;
    border-top: 4px solid var(--chn);
    box-shadow: 0 2px 6px rgba(15,23,42,0.03);
  }
  .kpi-card.jpn { border-top-color: var(--jpn); }
  .kpi-card.kor { border-top-color: var(--kor); }
  .kpi-card.twn { border-top-color: var(--twn); }
  .kpi-title { font-size: 12.5px; font-weight: 700; color: var(--sub); display: flex; justify-content: space-between; }
  .kpi-main { font-size: 24px; font-weight: 800; margin: 6px 0 4px; color: var(--text); }
  .kpi-main span { font-size: 13.5px; font-weight: 600; color: var(--sub); margin-left: 6px; }
  .kpi-foot { font-size: 12px; color: var(--muted); }

  .section-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 22px 24px;
    margin-bottom: 22px;
    box-shadow: 0 3px 10px rgba(15,23,42,0.035);
  }
  .section-head {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start;
    gap: 12px; margin-bottom: 14px;
  }
  .section-head h2 { font-size: 19px; font-weight: 800; color: var(--text); }
  .section-head p { font-size: 13px; color: var(--sub); margin-top: 3px; }

  .toolbar {
    display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
  }
  .seg-group {
    display: inline-flex; flex-wrap: wrap; background: var(--accent-bg);
    padding: 4px; border-radius: 10px; gap: 4px;
  }
  .seg-btn {
    border: none; background: transparent; color: var(--sub);
    font-size: 12.5px; font-weight: 600; padding: 6px 12px; border-radius: 7px;
    cursor: pointer; transition: all 0.15s; font-family: inherit;
  }
  .seg-btn:hover { color: var(--text); background: rgba(255,255,255,0.6); }
  .seg-btn.active {
    background: #FFFFFF; color: var(--text);
    box-shadow: 0 1px 4px rgba(15,23,42,0.1);
  }
  .seg-btn.warn.active { background: #FEF2F2; color: #B91C1C; }
  .dl-btn {
    border: 1px solid var(--border); background: #FFF; color: var(--sub);
    font-size: 12px; font-weight: 600; padding: 6px 11px; border-radius: 8px;
    cursor: pointer; font-family: inherit;
  }
  .dl-btn:hover { background: var(--accent-bg); color: var(--text); }

  .coord-callout {
    background: #F8FAFC;
    border-left: 4px solid #1D5B9B;
    border-radius: 6px;
    padding: 10px 14px;
    margin-bottom: 14px;
    font-size: 13px;
    color: #1E293B;
  }
  .coord-callout.warn {
    background: #FEF2F2;
    border-left-color: #DC2626;
    color: #7F1D1D;
  }
  .coord-callout strong { font-weight: 700; }

  .legend-bar {
    display: flex; flex-wrap: wrap; gap: 14px; align-items: center;
    padding: 8px 12px; background: #FAFBFD; border: 1px solid #EDF2F7;
    border-radius: 8px; margin-bottom: 12px; font-size: 12.5px;
  }
  .leg-item {
    display: inline-flex; align-items: center; gap: 6px; cursor: pointer; user-select: none;
    color: var(--text); font-weight: 600;
  }
  .leg-item.off { opacity: 0.35; }
  .swatch { width: 20px; height: 3px; border-radius: 2px; display: inline-block; }
  .swatch.dash { background: repeating-linear-gradient(90deg, currentColor 0 5px, transparent 5px 9px); height: 2.5px; }
  .swatch.dot { background: repeating-linear-gradient(90deg, currentColor 0 2.5px, transparent 2.5px 5.5px); height: 2.5px; }

  .canvas-wrap {
    position: relative;
    width: 100%;
    height: 460px;
  }
  canvas { width: 100%; height: 100%; display: block; cursor: crosshair; }

  .tooltip {
    position: absolute;
    pointer-events: none;
    background: rgba(15, 23, 42, 0.94);
    color: #F8FAFC;
    padding: 11px 14px;
    border-radius: 10px;
    font-size: 12px;
    min-width: 235px;
    box-shadow: 0 8px 24px rgba(15,23,42,0.28);
    display: none;
    z-index: 20;
    backdrop-filter: blur(4px);
  }
  .tt-head {
    font-size: 13px; font-weight: 800; border-bottom: 1px solid rgba(255,255,255,0.16);
    padding-bottom: 5px; margin-bottom: 6px; display: flex; justify-content: space-between;
  }
  .tt-row { display: flex; justify-content: space-between; gap: 14px; margin: 3px 0; }
  .tt-lbl { display: flex; align-items: center; gap: 6px; color: #E2E8F0; }
  .tt-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
  .tt-val { font-weight: 700; font-variant-numeric: tabular-nums; }

  /* Sandbox controls */
  .sandbox-grid {
    display: grid;
    grid-template-columns: 1.15fr 1fr;
    gap: 20px;
    align-items: stretch;
  }
  @media (max-width: 960px) { .sandbox-grid { grid-template-columns: 1fr; } }
  .controls-box {
    background: #F8FAFC; border: 1px solid var(--border); border-radius: 12px; padding: 18px;
  }
  .ctrl-row { margin-bottom: 14px; }
  .ctrl-row:last-child { margin-bottom: 0; }
  .ctrl-label {
    display: flex; justify-content: space-between; font-size: 13px; font-weight: 700; margin-bottom: 5px;
  }
  .ctrl-label span.v { color: var(--custom); font-variant-numeric: tabular-nums; }
  input[type="range"] { width: 100%; accent-color: var(--custom); cursor: pointer; }
  .preset-row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 12px; }
  .preset-btn {
    font-size: 11.8px; padding: 5px 10px; border-radius: 6px; border: 1px solid #CBD5E1;
    background: #FFF; cursor: pointer; font-family: inherit; font-weight: 600; color: var(--sub);
  }
  .preset-btn:hover { border-color: var(--custom); color: var(--custom); }

  .sim-summary {
    background: linear-gradient(135deg, #FAF5FF 0%, #F3E8FF 100%);
    border: 1px solid #DDD6FE; border-radius: 12px; padding: 18px;
    display: flex; flex-direction: column; justify-content: space-between;
  }
  .sim-kpis { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin: 10px 0; }
  .sim-kpi { background: rgba(255,255,255,0.85); border-radius: 9px; padding: 11px 13px; border: 1px solid #E9D5FF; }
  .sim-kpi .k { font-size: 11.5px; color: #6B21A8; font-weight: 600; }
  .sim-kpi .v { font-size: 20px; font-weight: 800; color: #4C1D95; margin-top: 2px; }
  .sim-kpi .d { font-size: 11.5px; color: var(--sub); }

  /* Factor & Table */
  .factor-grid {
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 12px;
  }
  @media (max-width: 960px) { .factor-grid { grid-template-columns: 1fr; } }
  .factor-item {
    border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px; background: #FAFBFD;
  }
  .factor-item h4 { font-size: 14px; font-weight: 800; margin-bottom: 6px; color: var(--text); }
  .factor-item p { font-size: 12.6px; color: var(--sub); }

  table.data-table {
    width: 100%; border-collapse: collapse; font-size: 12.6px; margin-top: 10px;
    font-variant-numeric: tabular-nums;
  }
  table.data-table th, table.data-table td {
    padding: 9px 10px; border-bottom: 1px solid var(--border); text-align: right;
  }
  table.data-table th:first-child, table.data-table td:first-child { text-align: left; font-weight: 700; }
  table.data-table thead th {
    background: #F1F5F9; color: var(--text); font-weight: 700; position: sticky; top: 0;
  }
  table.data-table tr.curr-row { background: #FEF2F2; font-weight: 700; }
  .table-scroll { overflow-x: auto; }
  footer { font-size: 12px; color: var(--muted); margin-top: 16px; text-align: center; }
</style>
</head>
<body>
<div class="container">
  <header>
    <div class="badge-row">
      <span class="badge highlight">V2 自下而上结构驱动模型 · 实测校准至 2025 公报</span>
      <span class="badge">TFR = [(1−不婚率U)×已婚生育数M + 非婚生] × Tempo推迟折扣</span>
      <span class="badge">东亚参照系：日本 IPSS · 韩国 KOSTAT · 台湾国发会(2026.08) · 联合国 WPP 2024</span>
    </div>
    <h1>东亚参照系下的人口出生率与总人口预估曲线（V2 结构驱动版，1970–2100）</h1>
    <p>摒弃主观假定 TFR 反弹路径，改从底层婚恋与经济约束推导生育率：显式拆解<strong>女性经济独立与男性婚嫁前置成本(房价/彩礼)/离婚财产分割风险导致的双侧婚恋收缩（终身不婚率 U）</strong>、<strong>已婚平均生育数（M）</strong>、<strong>初婚初育推迟（Bongaarts-Feeney Tempo 效应）</strong>及 2025 年结婚登记反弹(+10.8%)带来的 2026 短期缓冲，并保留跨 60 倍体量的严谨坐标体系。</p>
  </header>

  <!-- KPI Cards (2025 Latest Actuals + 2100 Projections) -->
  <div class="kpi-grid">
    <div class="kpi-card">
      <div class="kpi-title"><span>中国大陆 · 2025 最新公报</span><span>2021 达峰 14.13亿</span></div>
      <div class="kpi-main">5.63‰ <span>TFR ≈ 0.98 | 14.05亿</span></div>
      <div class="kpi-foot">2025 出生 792 万(离结比 ~58%)；V2 主航道(U→30%, M→1.13, TFR→0.82)预估 2050 年 12.27 亿，2100 年 4.87 亿(留存 34.5%)</div>
    </div>
    <div class="kpi-card jpn">
      <div class="kpi-title"><span>日本 · 缓坡托底上限参照</span><span>2010 达峰 1.28亿</span></div>
      <div class="kpi-main">5.50‰ <span>TFR = 1.14 | 1.234亿</span></div>
      <div class="kpi-foot">1990“1.57冲击”后长期托底于 1.14–1.45；IPSS 推计 2070 年 8,700 万，2100 年 6,520 万(留存 50.9%)</div>
    </div>
    <div class="kpi-card kor">
      <div class="kpi-title"><span>韩国 · 首都圈极化下限参照</span><span>2020 达峰 5,184万</span></div>
      <div class="kpi-main">4.90‰ <span>TFR = 0.80 | 5,168万</span></div>
      <div class="kpi-foot">2023 触及 0.72(4.5‰)极值，2024–25 疫后补婚微弹至 0.80；2072 推计 3,622 万，2100 年 2,280 万(留存 44.0%)</div>
    </div>
    <div class="kpi-card twn">
      <div class="kpi-title"><span>中国台湾 · 华人婚育文化镜像</span><span>2019 达峰 2,360万</span></div>
      <div class="kpi-main">4.62‰ <span>TFR = 0.695 | 2,330万</span></div>
      <div class="kpi-foot">2025 出生骤降 20.1% 至 10.78 万；国发会 2026.08 将长期 TFR 中推估下修至 0.80，2100 年约 735 万(留存 31.1%)</div>
    </div>
  </div>

  <!-- CHART 1: CRUDE BIRTH RATE -->
  <section class="section-card">
    <div class="section-head">
      <div>
        <h2>图一：人口出生率历史与多情景预估曲线（同图对比，1970–2100）</h2>
        <p>粗出生率（CBR，‰）本身是剔除总人口规模后的强度比率指标，四地可直接共用同一零基线线性纵轴。</p>
      </div>
      <div class="toolbar">
        <div class="seg-group" id="cbrModeGroup">
          <button class="seg-btn active" data-mode="cbr_full">全景出生率 (1970–2100, 0–36‰)</button>
          <button class="seg-btn" data-mode="cbr_zoom">低生育时代放大 (2005–2100, 0–15‰)</button>
          <button class="seg-btn" data-mode="tfr_comp">底层总和生育率 TFR (1980–2100)</button>
          <button class="seg-btn" data-mode="chn_scissors">中国出生 vs 死亡剪刀差</button>
        </div>
        <button class="dl-btn" onclick="downloadCanvas('chartCBR', '人口出生率预估曲线.png')">导出 PNG</button>
      </div>
    </div>

    <div class="coord-callout" id="cbrCoordNote">
      <strong>坐标设置意义（零基线等量纲千分比纵轴）：</strong>粗出生率以“每千名年中人口的年活产婴儿数（‰）”度量，14 亿人的中国大陆与 2,330 万人的台湾处于完全相同的密度标尺（当前均在 4.6‰–5.6‰ 之间）。纵轴严格以 <strong>0‰ 为绝对零基线</strong>，并标出预期寿命 82 岁下的<strong>稳态更替平衡带（~12.2‰）</strong>，直观揭示即使 TFR 企稳，年龄结构老化仍会在 2050–2065 年制造“二次出生率下台阶”。
    </div>

    <div class="legend-bar" id="legendBar1"></div>
    <div class="canvas-wrap">
      <canvas id="chartCBR"></canvas>
      <div class="tooltip" id="ttCBR"></div>
    </div>
  </section>

  <!-- CHART 2: TOTAL POPULATION & COORDINATE SYSTEM SWITCHER -->
  <section class="section-card">
    <div class="section-head">
      <div>
        <h2>图二：总人口历史与预估曲线（同图对比与跨量级坐标体系，1970–2100）</h2>
        <p>点击右侧坐标切换按钮，直观对比不同坐标变换下的几何含义（含线性共轴失真反例）。</p>
      </div>
      <div class="toolbar">
        <div class="seg-group" id="popModeGroup">
          <button class="seg-btn active" data-mode="peak_idx">① 峰值归一化 (Peak=100)</button>
          <button class="seg-btn" data-mode="peak_align">② 达峰年相位对齐 (t - t_peak)</button>
          <button class="seg-btn" data-mode="log_abs">③ 对数绝对规模 (Log10 同图)</button>
          <button class="seg-btn" data-mode="chn_abs">④ 中国独立绝对量级 (亿人)</button>
          <button class="seg-btn warn" data-mode="naive_linear">⚠️ 误区演示：线性直接共轴</button>
        </div>
        <button class="dl-btn" onclick="downloadCanvas('chartPop', '总人口预估曲线.png')">导出 PNG</button>
      </div>
    </div>

    <div class="coord-callout" id="popCoordNote"></div>
    <div class="legend-bar" id="legendBar2"></div>
    <div class="canvas-wrap">
      <canvas id="chartPop"></canvas>
      <div class="tooltip" id="ttPop"></div>
    </div>
  </section>

  <!-- INTERACTIVE COHORT SANDBOX -->
  <section class="section-card">
    <div class="section-head">
      <div>
        <h2>V2 自下而上结构推演沙盘：直接调整底层婚恋与养育参数（实时叠加紫色曲线）</h2>
        <p>不再拍脑袋假设 TFR，而是由 <code>TFR = [(1−不婚率 U) × 已婚平均生育数 M + 非婚生] × Tempo推迟折扣</code> 实时推导出中国 2026–2100 年逐年出生与总人口曲线。</p>
      </div>
      <div class="toolbar">
        <label style="font-size:13px;font-weight:700;color:var(--custom);display:flex;align-items:center;gap:6px;cursor:pointer;">
          <input type="checkbox" id="toggleCustom" checked onchange="onSandboxChange()"> 在上方两张图中显示【紫色自定义沙盘曲线】
        </label>
      </div>
    </div>

    <div class="sandbox-grid">
      <div class="controls-box">
        <div class="ctrl-row">
          <div class="ctrl-label">
            <span>① 远期终身不婚率目标 U（女性独立 + 男性婚嫁/离婚风险双侧退出）</span>
            <span class="v" id="valU">30%</span>
          </div>
          <input type="range" id="slU" min="10" max="45" step="1" value="30" oninput="onSandboxChange()">
        </div>
        <div class="ctrl-row">
          <div class="ctrl-label">
            <span>② 已婚女性平均终身生育数 M（房价/养育成本/经济预期/离结比）</span>
            <span class="v" id="valM">1.13 子/已婚妇女</span>
          </div>
          <input type="range" id="slM" min="0.85" max="1.85" step="0.01" value="1.13" oninput="onSandboxChange()">
        </div>
        <div class="ctrl-row">
          <div class="ctrl-label">
            <span>③ 非婚生育贡献 B_non（东亚普遍 &lt;0.05，欧美可达 0.35+）</span>
            <span class="v" id="valBnon">0.03 子/妇女</span>
          </div>
          <input type="range" id="slBnon" min="0.01" max="0.40" step="0.01" value="0.03" oninput="onSandboxChange()">
        </div>
        <div class="ctrl-row">
          <div class="ctrl-label">
            <span>④ 平均生育年龄推迟幅度 ΔMAC（触发 Bongaarts-Feeney Tempo 折扣）</span>
            <span class="v" id="valMac">+2.6 岁 (至32.2岁)</span>
          </div>
          <input type="range" id="slMac" min="0.0" max="4.0" step="0.2" value="2.6" oninput="onSandboxChange()">
        </div>
        <div class="preset-row">
          <span style="font-size:12px;color:var(--muted);line-height:26px;margin-right:4px;">一键加载结构模板：</span>
          <button class="preset-btn" onclick="applyPreset(38, 1.00, 0.03, 3.2)">深度压力 (U38%, M1.00 → TFR 0.65)</button>
          <button class="preset-btn" onclick="applyPreset(30, 1.13, 0.03, 2.6)">V2 现实主航道 (U30%, M1.13 → 0.82)</button>
          <button class="preset-btn" onclick="applyPreset(22, 1.28, 0.05, 1.8)">政策与婚嫁改革托底 (U22%, M1.28 → 1.05)</button>
          <button class="preset-btn" onclick="applyPreset(28, 1.35, 0.32, 1.6)">欧美式非婚生制度突破 (B_non=0.32 → 1.29)</button>
        </div>
      </div>

      <div class="sim-summary">
        <div>
          <div style="font-size:14.5px;font-weight:800;color:#4C1D95;">紫色结构沙盘实时推导结果（中国大陆）</div>
          <div style="font-size:12.4px;color:#6B21A8;margin-top:2px;font-weight:700;" id="simDesc">隐含远期稳态 TFR = --</div>
        </div>
        <div class="sim-kpis">
          <div class="sim-kpi">
            <div class="k">2035 年总人口 / 出生数</div>
            <div class="v" id="sim2035Pop">--</div>
            <div class="d" id="sim2035Sub">--</div>
          </div>
          <div class="sim-kpi">
            <div class="k">2050 年总人口 / 出生数</div>
            <div class="v" id="sim2050Pop">--</div>
            <div class="d" id="sim2050Sub">--</div>
          </div>
          <div class="sim-kpi">
            <div class="k">2100 年总人口 / 留存率</div>
            <div class="v" id="sim2100Pop">--</div>
            <div class="d" id="sim2100Sub">--</div>
          </div>
          <div class="sim-kpi">
            <div class="k">跌破 10 亿门槛年份</div>
            <div class="v" id="simSub1B">--</div>
            <div class="d" id="sim65Pct">--</div>
          </div>
        </div>
        <div style="font-size:12px;color:#581C87;background:rgba(255,255,255,0.65);padding:8px 11px;border-radius:8px;" id="simInsight"></div>
      </div>
    </div>
  </section>

  <!-- CHART 3: V2 TFR SUB-FACTOR DECOMPOSITION -->
  <section class="section-card">
    <div class="section-head">
      <div>
        <h2>图三：V2 TFR 公式底层因子三情景拆解曲线（2025–2075）</h2>
        <p>基准（主航道）、乐观（政策托底）、悲观（深度压力）三档情景在每个子因子上均独立演进，并与上方紫色沙盘滑块实时联动。</p>
      </div>
      <div class="toolbar">
        <div class="seg-group" id="facModeGroup">
          <button class="seg-btn active" data-mode="never_married_pct">① 终身不婚率 U(t)</button>
          <button class="seg-btn" data-mode="marital_fert">② 已婚平均生育数 M(t)</button>
          <button class="seg-btn" data-mode="tempo_factor">③ 推迟折扣 Tempo(t)</button>
          <button class="seg-btn" data-mode="mac">④ 平均生育年龄 MAC(t)</button>
          <button class="seg-btn" data-mode="tfr_quantum">⑤ 合成 TFR vs Quantum</button>
        </div>
        <button class="dl-btn" onclick="downloadCanvas('chartFactor', 'V2_TFR因子拆解曲线.png')">导出 PNG</button>
      </div>
    </div>

    <div class="coord-callout" id="facCoordNote"></div>
    <div class="canvas-wrap" style="height: 360px;">
      <canvas id="chartFactor"></canvas>
      <div class="tooltip" id="ttFactor"></div>
    </div>
  </section>

  <!-- CHART 4: MEDIAN AGE PROJECTION -->
  <section class="section-card">
    <div class="section-head">
      <div>
        <h2>图四：东亚四地中位数年龄历史轨迹与老龄化深度预估（1970–2100）</h2>
        <p>中位数年龄（总人口年龄排在 50% 位置）直接反映社会老龄化速度与深度；中国曲线与上方紫色结构沙盘实时联动。</p>
      </div>
      <div class="toolbar">
        <div class="seg-group" id="medModeGroup">
          <button class="seg-btn active" data-mode="med_full">全景 (1970–2100, 15–85岁)</button>
          <button class="seg-btn" data-mode="med_zoom">核心窗口放大 (2020–2075, 35–70岁)</button>
        </div>
        <button class="dl-btn" onclick="downloadCanvas('chartMedAge', '中位数年龄预估曲线.png')">导出 PNG</button>
      </div>
    </div>

    <div class="coord-callout" id="medCoordNote">
      <strong>读图提示：</strong>2025 年中国中位数年龄约 <strong>41.0 岁</strong>（比日本年轻约 9 岁），但在超低生育与婴儿潮老化叠加下，预计 <strong>2048 年前后追平日本（~55岁）</strong>、<strong>2060 年与韩国同步突破 60 岁</strong>。日韩台远期曲线趋稳是因为其官方模型分别假定远期 TFR 回升至 ~1.30 / ~1.08 / ~0.85；V2 中国主航道保持 TFR≈0.82 且预期寿命升至 ~90.5 岁，因此 2075–2100 年继续上行。
    </div>
    <div class="canvas-wrap" style="height: 390px;">
      <canvas id="chartMedAge"></canvas>
      <div class="tooltip" id="ttMedAge"></div>
    </div>
  </section>

  <!-- CHART 5: POPULATION PYRAMIDS (2025-2100 EVERY 15 YEARS) -->
  <section class="section-card">
    <div class="section-head">
      <div>
        <h2>图五：中国人口年龄金字塔演变（2025–2100，每 15 年一帧）</h2>
        <p>共 6 帧（2025 / 2040 / 2055 / 2070 / 2085 / 2100），支持切换情景与「占比 / 绝对人数」双视图，直观见证“纺锤型 → 倒锥子型”演变。</p>
      </div>
      <div class="toolbar">
        <div class="seg-group" id="pyrScenGroup">
          <button class="seg-btn active" data-scen="CHN_baseline">主航道 (0.82)</button>
          <button class="seg-btn" data-scen="CHN_high">政策托底 (1.05)</button>
          <button class="seg-btn" data-scen="CHN_low">深度压力 (0.65)</button>
          <button class="seg-btn" data-scen="CHN_custom" style="color:var(--custom);">🟣 结构沙盘</button>
        </div>
        <div class="seg-group" id="pyrScaleGroup">
          <button class="seg-btn active" data-scale="pct">占比 (%)</button>
          <button class="seg-btn" data-scale="abs">绝对人数 (万人)</button>
        </div>
        <button class="dl-btn" onclick="downloadCanvas('chartPyramid', '中国人口金字塔演变_2025_2100.png')">导出 PNG</button>
      </div>
    </div>

    <div class="coord-callout">
      <strong>读图提示：</strong>左侧蓝条为男性、右侧红条为女性，水平灰虚线为 <strong>15 岁 / 65 岁</strong>劳动年龄边界，<strong>紫横线为当期中位数年龄</strong>。切到「占比 (%)」可统一尺度看清底部萎缩与顶部膨胀（倒锥子型）；切到「绝对人数 (万人)」可同时感受总人口规模收缩。
    </div>
    <div class="canvas-wrap" style="height: 690px;">
      <canvas id="chartPyramid"></canvas>
      <div class="tooltip" id="ttPyramid"></div>
    </div>
  </section>

  <!-- PEER SIMILARITY RANKING -->
  <section class="section-card">
    <div class="section-head">
      <div>
        <h2>东亚参照系相似度评估：台湾 / 韩国 / 日本，谁更像中国大陆？</h2>
        <p>结合达峰后相位对齐（<code>t − t_peak</code>）、2000–2025 下行斜率与婚育制度结构综合评估：<strong>中国台湾 &gt; 韩国 &gt; 日本</strong>。</p>
      </div>
    </div>

    <div class="factor-grid" style="grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));">
      <div class="factor-item" style="border-left:4px solid #D97706;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
          <h4 style="margin:0;color:#B45309;">#1 中国台湾 · 综合相似度最高</h4>
          <span style="font-size:12px;font-weight:800;color:#B45309;background:#FEF3C7;padding:2px 8px;border-radius:999px;">短期形态镜像</span>
        </div>
        <div style="height:6px;background:#F1F5F9;border-radius:999px;overflow:hidden;margin-bottom:10px;">
          <div style="width:92%;height:100%;background:#D97706;"></div>
        </div>
        <p style="font-size:12.6px;line-height:1.58;">
          • <strong>达峰年 CBR 几乎重合</strong>：大陆 7.52‰（2021） vs 台湾 7.53‰（2019）；达峰后 4 年：5.63‰ / 99.5% vs 5.82‰ / 99.2%。<br>
          • <strong>2000–2025 下行</strong>：CBR −9.14‰（大陆 −8.40‰），中位年龄 +13.5 岁（大陆 +12.1 岁）。<br>
          • <strong>定位</strong>：华人婚育文化与低非婚生（&lt;5%）最接近，2025 TFR 已探至 0.70，提前演绎压力边界。
        </p>
      </div>

      <div class="factor-item" style="border-left:4px solid #008B74;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
          <h4 style="margin:0;color:#0F766E;">#2 韩国 · 结构成因高度相似</h4>
          <span style="font-size:12px;font-weight:800;color:#0F766E;background:#CCFBF1;padding:2px 8px;border-radius:999px;">驱动机制镜像</span>
        </div>
        <div style="height:6px;background:#F1F5F9;border-radius:999px;overflow:hidden;margin-bottom:10px;">
          <div style="width:82%;height:100%;background:#008B74;"></div>
        </div>
        <p style="font-size:12.6px;line-height:1.58;">
          • <strong>下行斜率几乎一致</strong>：2000–2025 CBR −8.60‰（大陆 −8.40‰）、TFR −0.68（大陆 −0.57）、中位年龄 +14.8 岁。<br>
          • <strong>驱动结构</strong>：高房价收入比 + 教育内卷（抚养成本占人均 GDP：韩 7.79x / 陆 ~6.3x）+ 大城市虹吸导致高不婚率。<br>
          • <strong>差异</strong>：韩国官方模型假定远期 TFR 缓步回升至 1.08 且保留净移民。
        </p>
      </div>

      <div class="factor-item" style="border-left:4px solid #1D5B9B;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
          <h4 style="margin:0;color:#1D4ED8;">#3 日本 · 下跌路径最不像</h4>
          <span style="font-size:12px;font-weight:800;color:#1D4ED8;background:#DBEAFE;padding:2px 8px;border-radius:999px;">托底参考上限</span>
        </div>
        <div style="height:6px;background:#F1F5F9;border-radius:999px;overflow:hidden;margin-bottom:10px;">
          <div style="width:48%;height:100%;background:#1D5B9B;"></div>
        </div>
        <p style="font-size:12.6px;line-height:1.58;">
          • <strong>转型阶段错位</strong>：日本 2000 年前已完成低生育转型（2000 年中位年龄已 41.3 岁、CBR 仅 9.50‰）。<br>
          • <strong>2000–2025 下行仅一半</strong>：CBR −4.00‰（TFR −0.22），长期稳在 1.14–1.45。<br>
          • <strong>定位</strong>：直接用日本外推中国跌幅会明显偏乐观，仅适合作为“强财政托底后的上限参照”。
        </p>
      </div>
    </div>
  </section>

  <!-- CHILDCARE SUBSIDY POLICY COMPARISON -->
  <section class="section-card">
    <div class="section-head">
      <div>
        <h2>东亚四地育儿补贴政策横向对比（截至 2026，不含地方额外加码）</h2>
        <p>统一按参考汇率折算为人民币（约 100 日元 ≈ 4.8 元、1,000 韩元 ≈ 5.1 元、1 新台币 ≈ 0.22 元），对照各国现行补贴力度与实际 TFR 表现。</p>
      </div>
    </div>

    <div class="table-scroll">
      <table class="data-table">
        <thead>
          <tr>
            <th>地区</th>
            <th>覆盖年龄 / 门槛</th>
            <th>一次性生育补贴</th>
            <th>常规现金补贴</th>
            <th>多孩加码</th>
            <th>单孩累计（国家线，约）</th>
            <th>2025 实测 TFR</th>
          </tr>
        </thead>
        <tbody>
          <tr class="curr-row">
            <td>中国大陆</td>
            <td>0–3 周岁（2025.1.1 起全国统一）</td>
            <td>无全国统一标准</td>
            <td>3,600 元/年（300 元/月，免个税）</td>
            <td>国家线不分孩次</td>
            <td><strong>1.08 万元</strong></td>
            <td>0.98</td>
          </tr>
          <tr>
            <td>中国台湾</td>
            <td>0–未满 6 岁（全面不排富）</td>
            <td>各县市地方津贴为主</td>
            <td>育儿津贴 5,000–7,000 台币/月<br><span style="font-size:11px;color:var(--muted);">或准公托 13,000 台币/月（二选一）</span></td>
            <td>二孩 +1,000 / 三孩 +2,000 台币/月</td>
            <td><strong>7.9–11.1 万元</strong></td>
            <td>0.70</td>
          </tr>
          <tr>
            <td>日本</td>
            <td><strong>0–18 岁</strong>（全面取消收入限制）</td>
            <td>50 万日元（~2.4 万元）</td>
            <td>0–2 岁 1.5 万日元/月；3–18 岁 1 万/月</td>
            <td>三孩+ <strong>3 万日元/月</strong></td>
            <td><strong>~12.4 万元</strong>（三孩 <strong>~33.5 万</strong>）</td>
            <td>1.14</td>
          </tr>
          <tr>
            <td>韩国</td>
            <td>0–1 岁父母津贴 + 扩面儿童津贴</td>
            <td>200/300 万韩元券<br><span style="font-size:11px;color:var(--muted);">（整合升级 1,000–1,500 万韩元）</span></td>
            <td>0 岁 100 万/月、1 岁 50 万/月<br><span style="font-size:11px;color:var(--muted);">+ 儿童津贴 10 万/月（扩面中）</span></td>
            <td>多孩与人口减少区大幅加码</td>
            <td><strong>~15 万元+</strong></td>
            <td>0.80</td>
          </tr>
        </tbody>
      </table>
    </div>
    <div class="coord-callout" style="margin-top:14px;">
      <strong>政策启示：</strong><strong>韩国和台湾的国家直接现金补贴已是大陆的 7–14 倍，但 2025 年 TFR 仍徘徊在 0.70–0.80</strong>；仅有日本在“0–18 岁全周期保障 + 相对更低房价与教育内卷倍数（4.26x）”下稳在 1.14。这印证了本模型 V2 的核心判断——单纯小额现金补贴很难扭转超低生育率，决定性变量仍是婚嫁/居住成本、教育内卷与职场生育惩罚。
    </div>
  </section>

  <!-- PUBLIC CHILDCARE (0-12) COST & SOCIAL VALUE -->
  __CHILDCARE_SECTION__

  <!-- STRUCTURAL DRIVERS & MILESTONE TABLE -->
  <section class="section-card">
    <div class="section-head">
      <div>
        <h2>V2 底层结构性影响因素拆解与关键年份预估对照表（1980–2100）</h2>
        <p>覆盖双侧婚恋市场摩擦（女性独立 + 男性前置成本/离婚财产风险）、宏观经济与育龄队列惯性。</p>
      </div>
    </div>

    <div class="factor-grid">
      <div class="factor-item">
        <h4>① 双侧婚恋退出：男性风险溢价与女性经济独立</h4>
        <p>女性高学历与经济独立使婚姻变为可选项；同时<strong>男性侧正面临“高额前置成本(婚房/彩礼) + 经济下行收入承压 + 离婚财产分割与抚养权不对称预期”</strong>（2025 离结比已达 ~58%：393.7万离婚 vs 676.5万结婚），婚恋市场呈现罕见的<strong>双向供给收缩</strong>。</p>
      </div>
      <div class="factor-item">
        <h4>② 东亚低非婚生制度与初育推迟（Tempo 折扣）</h4>
        <p>中日韩台非婚生占比均 &lt;5%（欧美 40%+），终身不婚率 U 一旦升至 30%，便直接锁死 TFR 天花板。同时平均生育年龄由 29.6 岁向 32.2 岁持续后移，在 2026–2040 年间触发 Bongaarts-Feeney Tempo 折扣，额外压低时期出生率。</p>
      </div>
      <div class="factor-item">
        <h4>③ 育龄妇女双轮断崖与“2040 无反弹”真相</h4>
        <p>2011–2017 年二孩高峰出生女婴将在 2038–2045 年进入主育龄，在剔除人为 TFR 反弹后，这批队列<strong>仅能使出生数短暂减速/走平（~540 万），绝非新一轮增长波</strong>；2048 年后 2018 少子队列接棒，将立刻跌入二次母体断崖。</p>
      </div>
      <div class="factor-item">
        <h4>④ 房价、教育内卷与直接养育成本约束</h4>
        <p>抚养至 18 岁人均 GDP 倍数：韩国 7.79x、中国大陆 ~6.3x、台湾 ~5.8x、日本 4.26x。经济预期偏弱与高固定居住/教育支出，将已婚家庭平均孩次 M 压缩至 1.00–1.15（独生为主、二孩大幅萎缩）。</p>
      </div>
      <div class="factor-item">
        <h4>⑤ 1962–1973 婴儿潮老龄死亡洪峰</h4>
        <p>1962–1973 年累计出生的近 3 亿人口将在 2045–2065 年集中进入 80–95 岁高龄段。即便预期寿命稳步延长，粗死亡率仍将从 2025 年 8.04‰ 升至 16‰–19‰，驱动主航道于 <strong>2067 年跌破 10 亿人口</strong>。</p>
      </div>
      <div class="factor-item">
        <h4>⑥ 为什么 V1 基准与联合国 WPP 偏乐观？</h4>
        <p>联合国 WPP 2024 假设中国 TFR 将回升至 ~1.38（需 U≤15% 且已婚平均生 1.55 胎），在当前东亚婚恋与经济结构下概率极低。V2 主航道（U→30%, M→1.13, TFR→0.82）与韩国 2025(0.80) 及台湾国发会 2026 中推估(0.80) 高度对齐。</p>
      </div>
    </div>

    <div class="table-scroll" style="margin-top:18px;">
      <table class="data-table" id="milestoneTable">
        <thead>
          <tr>
            <th>年份</th>
            <th>中国主航道总人口</th>
            <th>中国出生率 / 死亡率</th>
            <th>中国出生人数</th>
            <th>政策托底 / 深度压力人口</th>
            <th>日本人口 / 出生率</th>
            <th>韩国人口 / 出生率</th>
            <th>台湾人口 / 出生率</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </section>

  <footer>
    数据口径与来源：中国国家统计局（1970–2025，含七普修订与2025统计公报）、中国民政部（2025结婚676.5万对、离婚393.7万对）、日本厚劳省与 IPSS（2023推计）、韩国国家数据处 KOSTAT（2025终值及2022–2072推计）、台湾内政部户政司及国发会（2026年8月《2026–2075人口推估》）、联合国 DESA《World Population Prospects 2024》。
  </footer>
</div>

<script>
const RAW = __JSON_BLOB__;
const S = RAW.series;
const PEAKS = RAW.meta.peaks;
const PYR = RAW.pyramid_2025;

// Index series by year for O(1) lookup
const BY_YEAR = {};
for (const k of Object.keys(S)) {
  BY_YEAR[k] = {};
  for (const r of S[k]) BY_YEAR[k][r.year] = r;
}

// Visibility toggles
const VIS = {
  CHN_baseline: true,
  CHN_high: true,
  CHN_low: true,
  CHN_un_wpp: true,
  CHN_custom: true,
  JPN: true,
  KOR: true,
  TWN: true,
  CHN_cdr: true,
};

let cbrMode = 'cbr_full';
let popMode = 'peak_idx';
let facMode = 'never_married_pct';
let customSeries = [];
let customByYear = {};

// ============================================================================
// JS Live Single-Year Cohort-Component Engine (exact match to Python model)
// ============================================================================
function getHistSrb(byear) {
  if (byear <= 1982) return 106.5;
  if (byear <= 1990) return 106.5 + (byear - 1982) * 5.0 / 8.0;
  if (byear <= 2004) return 111.5 + (byear - 1990) * 9.0 / 14.0;
  if (byear <= 2009) return 120.5;
  if (byear <= 2025) return 120.5 - (byear - 2009) * 16.0 / 16.0;
  return Math.max(104.5, 105.0 - 0.02 * (byear - 2025));
}

function gompertzQx(age, sex, mortMult) {
  if (age === 0) return Math.min(0.99, (sex === 'M' ? 0.0045 : 0.0038) * mortMult);
  if (age < 15) return Math.min(0.99, (sex === 'M' ? 0.00024 : 0.00018) * mortMult);
  const A = sex === 'M' ? 0.00045 : 0.00025;
  const B = sex === 'M' ? 0.000068 : 0.000031;
  const c = sex === 'M' ? 0.0995 : 0.1035;
  const mx = (A + B * Math.exp(c * (age - 15))) * mortMult;
  return 1.0 - Math.exp(-mx);
}

function fertilitySchedule(meanAge) {
  const w = new Float64Array(101);
  let tot = 0;
  for (let a = 15; a < 50; a++) {
    const z = (a - (meanAge - 0.6)) / 5.1;
    let v = Math.exp(-0.5 * z * z) * (1.0 + 0.15 * Math.tanh(z));
    if (a < 19 || a > 44) v *= 0.25;
    w[a] = Math.max(0, v);
    tot += w[a];
  }
  for (let a = 15; a < 50; a++) w[a] /= tot;
  return w;
}

function runCustomSimulation(uPct, mTarget, bNonTarget, macShift) {
  let male = Float64Array.from(PYR.male);
  let female = Float64Array.from(PYR.female);
  const baseMult = PYR.base_mult;
  const fertCal = PYR.fert_cal;
  const uTarget = uPct / 100.0;

  const out = [];
  const customPyrs = {};
  const pyrYears = new Set([2025, 2040, 2055, 2070, 2085, 2100]);
  function pack5yr(mArr, fArr) {
    const mb = [], fb = [];
    for (let a = 0; a < 100; a += 5) {
      let ms = 0, fs = 0;
      for (let k = 0; k < 5; k++) { ms += mArr[a + k]; fs += fArr[a + k]; }
      mb.push(ms); fb.push(fs);
    }
    mb.push(mArr[100]); fb.push(fArr[100]);
    return { male: mb, female: fb };
  }
  customPyrs['2025'] = pack5yr(male, female);
  for (let y = 1970; y <= 2025; y++) {
    out.push({...BY_YEAR.CHN_baseline[y]});
  }

  for (let y = 2026; y <= 2100; y++) {
    const t = y - 2025;
    const mortMult = baseMult * Math.exp(-0.0135 * t + 0.000045 * t * t);

    const U = 0.18 + (uTarget - 0.18) * (1.0 - Math.exp(-0.105 * t));
    const M = 1.28 + (mTarget - 1.28) * (1.0 - Math.exp(-0.120 * t));
    const Bnon = 0.03 + (bNonTarget - 0.03) * (1.0 - Math.exp(-0.06 * t));
    const meanMac = 29.6 + macShift * (1.0 - Math.exp(-0.090 * t));
    const rMac = macShift * 0.090 * Math.exp(-0.090 * t);
    const tempo = Math.max(0.78, 1.0 - 0.55 * rMac);
    const pulse2026 = 0.045 * Math.exp(-Math.pow((y - 2026.1) / 0.85, 2));
    const tfr = Math.max(0.45, ((1.0 - U) * M + Bnon) * tempo + pulse2026);

    const wSched = fertilitySchedule(meanMac);
    const srb = getHistSrb(y);
    const fShare = 100.0 / (100.0 + srb);
    const mShare = srb / (100.0 + srb);

    const newMale = new Float64Array(101);
    const newFemale = new Float64Array(101);
    let deaths = 0;
    for (let a = 0; a < 100; a++) {
      const dm = male[a] * gompertzQx(a, 'M', mortMult);
      const df = female[a] * gompertzQx(a, 'F', mortMult);
      deaths += dm + df;
      newMale[a + 1] = male[a] - dm;
      newFemale[a + 1] = female[a] - df;
    }
    const qm100 = gompertzQx(100, 'M', mortMult);
    const qf100 = gompertzQx(100, 'F', mortMult);
    deaths += male[100] * qm100 + female[100] * qf100;
    newMale[100] += male[100] * (1.0 - qm100);
    newFemale[100] += female[100] * (1.0 - qf100);

    let births = 0;
    for (let a = 15; a < 50; a++) {
      births += fertCal * tfr * wSched[a] * 0.5 * (female[a] + newFemale[a]);
    }
    const q0m = 0.5 * gompertzQx(0, 'M', mortMult);
    const q0f = 0.5 * gompertzQx(0, 'F', mortMult);
    const bm = births * mShare, bf = births * fShare;
    deaths += bm * q0m + bf * q0f;
    newMale[0] = bm * (1.0 - q0m);
    newFemale[0] = bf * (1.0 - q0f);

    const rampMig = -0.25 * Math.exp(-0.012 * t);
    for (let a = 20; a < 40; a++) {
      newMale[a] = Math.max(0, newMale[a] + rampMig * 0.5 / 20.0);
      newFemale[a] = Math.max(0, newFemale[a] + rampMig * 0.5 / 20.0);
    }

    let prevPop = 0, curPop = 0, pop65 = 0;
    for (let a = 0; a <= 100; a++) {
      prevPop += male[a] + female[a];
      curPop += newMale[a] + newFemale[a];
      if (a >= 65) pop65 += newMale[a] + newFemale[a];
    }
    const halfPop = 0.5 * curPop;
    let cumPop = 0, medAge = 100.0;
    for (let a = 0; a <= 100; a++) {
      const cnt = newMale[a] + newFemale[a];
      if (cumPop + cnt >= halfPop && cnt > 0) {
        medAge = a + (halfPop - cumPop) / cnt;
        break;
      }
      cumPop += cnt;
    }
    male = newMale;
    female = newFemale;
    const midPop = 0.5 * (prevPop + curPop);
    out.push({
      year: y,
      pop_m: curPop,
      cbr: (births / midPop) * 1000.0,
      cdr: (deaths / midPop) * 1000.0,
      tfr: tfr,
      births_m: births,
      deaths_m: deaths,
      share_65: (pop65 / curPop) * 100.0,
      median_age: medAge,
      never_married_pct: U * 100.0,
      marital_fert: M,
      non_marital: Bnon,
      mac: meanMac,
      tempo_factor: tempo,
      quantum_tfr: (1.0 - U) * M + Bnon
    });
    if (pyrYears.has(y)) customPyrs[String(y)] = pack5yr(male, female);
  }
  window.customPyramids = customPyrs;
  return out;
}

// ============================================================================
// High-DPI Canvas Plotting Engine
// ============================================================================
const SERIES_META = [
  { key: 'CHN_baseline', label: '中国主航道 (U30%→0.82)',  color: '#C81D25', width: 2.8, style: 'solid' },
  { key: 'CHN_high',     label: '政策托底 (U22%→1.05)',    color: '#E06D53', width: 1.8, style: 'dash' },
  { key: 'CHN_low',      label: '深度压力 (U38%→0.65)',    color: '#7A1C24', width: 1.8, style: 'dot' },
  { key: 'CHN_un_wpp',   label: '联合国 WPP 2024',         color: '#8B6B3E', width: 1.6, style: 'dash' },
  { key: 'CHN_custom',   label: '结构沙盘推演',            color: '#7C3AED', width: 2.6, style: 'solid' },
  { key: 'JPN',          label: '日本 (MHLW/IPSS)',        color: '#1D5B9B', width: 2.2, style: 'peer' },
  { key: 'KOR',          label: '韩国 (KOSTAT)',           color: '#008B74', width: 2.2, style: 'peer' },
  { key: 'TWN',          label: '中国台湾 (MOI/国发会)',   color: '#D97706', width: 2.2, style: 'peer' },
];

function buildLegends() {
  for (const [barId, includeCdr] of [['legendBar1', true], ['legendBar2', false]]) {
    const el = document.getElementById(barId);
    el.innerHTML = '';
    const list = includeCdr
      ? [...SERIES_META, { key: 'CHN_cdr', label: '中国粗死亡率 CDR', color: '#64748B', style: 'dot' }]
      : SERIES_META;
    for (const item of list) {
      if (item.key === 'CHN_custom' && !document.getElementById('toggleCustom').checked) continue;
      const div = document.createElement('div');
      div.className = 'leg-item' + (VIS[item.key] ? '' : ' off');
      const swCls = item.style === 'dash' ? 'swatch dash' : (item.style === 'dot' ? 'swatch dot' : 'swatch');
      div.innerHTML = `<span class="${swCls}" style="color:${item.color};background-color:${item.style==='solid'||item.style==='peer'?item.color:'transparent'}"></span><span>${item.label}</span>`;
      div.onclick = () => {
        VIS[item.key] = !VIS[item.key];
        buildLegends();
        drawCBR();
        drawPop();
      };
      el.appendChild(div);
    }
  }
}

function setupCanvas(canvas) {
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.parentElement.getBoundingClientRect();
  canvas.width = rect.width * dpr;
  canvas.height = rect.height * dpr;
  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { ctx, w: rect.width, h: rect.height };
}

function setDash(ctx, style, isProjected) {
  if (style === 'dash') ctx.setLineDash([7, 4]);
  else if (style === 'dot') ctx.setLineDash([2.5, 3.5]);
  else if (style === 'peer' && isProjected) ctx.setLineDash([6, 4]);
  else ctx.setLineDash([]);
}

// Chart 1 State for hover
let cbrState = null;
function drawCBR(hoverYear = null) {
  const canvas = document.getElementById('chartCBR');
  const { ctx, w, h } = setupCanvas(canvas);
  const pad = { l: 64, r: 128, t: 26, b: 44 };
  const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;

  let x0 = 1970, x1 = 2100, y0 = 0, y1 = 36, field = 'cbr', unit = '‰';
  let yStep = 5;
  if (cbrMode === 'cbr_zoom') {
    x0 = 2005; x1 = 2100; y0 = 0; y1 = 15; yStep = 3;
  } else if (cbrMode === 'tfr_comp') {
    x0 = 1980; x1 = 2100; y0 = 0; y1 = 2.8; field = 'tfr'; unit = ''; yStep = 0.5;
  } else if (cbrMode === 'chn_scissors') {
    x0 = 1990; x1 = 2100; y0 = 0; y1 = 26; field = 'cbr'; unit = '‰'; yStep = 5;
  }

  const px = xv => pad.l + (xv - x0) / (x1 - x0) * pw;
  const py = yv => pad.t + ph - (yv - y0) / (y1 - y0) * ph;

  ctx.fillStyle = '#FFFFFF';
  ctx.fillRect(0, 0, w, h);

  // Shaded forecast zone
  if (2025 > x0 && 2025 < x1) {
    const fx = px(2025);
    ctx.fillStyle = '#F1F5F9';
    ctx.fillRect(fx, pad.t, pad.l + pw - fx, ph);
  }

  // Gridlines & ticks
  ctx.font = '12px PingFang SC, sans-serif';
  ctx.textAlign = 'right';
  ctx.textBaseline = 'middle';
  for (let v = y0; v <= y1 + 1e-6; v += yStep) {
    const yy = py(v);
    ctx.strokeStyle = '#E2E8F0';
    ctx.lineWidth = 1;
    ctx.setLineDash([]);
    ctx.beginPath(); ctx.moveTo(pad.l, yy); ctx.lineTo(pad.l + pw, yy); ctx.stroke();
    ctx.fillStyle = '#475569';
    ctx.fillText(field === 'tfr' ? v.toFixed(1) : `${Math.round(v)}‰`, pad.l - 8, yy);
  }

  const xTickStep = (x1 - x0) > 100 ? 15 : 10;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'top';
  for (let yr = x0; yr <= x1; yr += xTickStep) {
    const xx = px(yr);
    ctx.strokeStyle = '#EDF2F7';
    ctx.setLineDash([2, 3]);
    ctx.beginPath(); ctx.moveTo(xx, pad.t); ctx.lineTo(xx, pad.t + ph); ctx.stroke();
    ctx.fillStyle = '#475569';
    ctx.fillText(String(yr), xx, pad.t + ph + 8);
  }
  if ((x1 - x0) % xTickStep !== 0) {
    ctx.fillText('2100', px(2100), pad.t + ph + 8);
  }

  // Reference bands
  ctx.setLineDash([]);
  if (field === 'cbr' && y1 >= 13) {
    const ry1 = py(12.6), ry2 = py(11.8);
    ctx.fillStyle = 'rgba(34, 197, 94, 0.14)';
    ctx.fillRect(pad.l, ry1, pw, ry2 - ry1);
    ctx.fillStyle = '#15803D';
    ctx.textAlign = 'left';
    ctx.font = '600 11.5px PingFang SC, sans-serif';
    ctx.fillText('稳态人口更替隐含出生率平衡带 (~12.2‰)', pad.l + 8, ry1 - 8);
  } else if (field === 'tfr') {
    const ry = py(2.1);
    ctx.strokeStyle = '#16A34A'; ctx.lineWidth = 1.3; ctx.setLineDash([6, 4]);
    ctx.beginPath(); ctx.moveTo(pad.l, ry); ctx.lineTo(pad.l + pw, ry); ctx.stroke();
    ctx.fillStyle = '#15803D'; ctx.textAlign = 'left'; ctx.font = '600 11.5px PingFang SC, sans-serif';
    ctx.fillText('世代更替水平 TFR = 2.10', pad.l + 8, ry - 10);
  }

  // Forecast divider
  if (2025 > x0) {
    const fx = px(2025);
    ctx.strokeStyle = '#64748B'; ctx.lineWidth = 1.2; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(fx, pad.t); ctx.lineTo(fx, pad.t + ph); ctx.stroke();
    ctx.fillStyle = '#475569'; ctx.textAlign = 'left'; ctx.font = '600 11.5px PingFang SC, sans-serif';
    ctx.fillText('2025 实测截止 → 预估', fx + 6, pad.t + 10);
  }

  // China fan (Low..High)
  if (VIS.CHN_low && VIS.CHN_high) {
    ctx.fillStyle = 'rgba(200, 29, 37, 0.11)';
    ctx.beginPath();
    for (let y = Math.max(2025, x0); y <= x1; y++) {
      const xx = px(y), yy = py(BY_YEAR.CHN_high[y][field]);
      if (y === Math.max(2025, x0)) ctx.moveTo(xx, yy); else ctx.lineTo(xx, yy);
    }
    for (let y = x1; y >= Math.max(2025, x0); y--) {
      ctx.lineTo(px(y), py(BY_YEAR.CHN_low[y][field]));
    }
    ctx.closePath();
    ctx.fill();
  }

  // Scissors shading if chn_scissors mode
  if (cbrMode === 'chn_scissors') {
    ctx.fillStyle = 'rgba(100, 116, 139, 0.13)';
    ctx.beginPath();
    for (let y = 2022; y <= x1; y++) {
      const xx = px(y), yy = py(BY_YEAR.CHN_baseline[y].cdr);
      if (y === 2022) ctx.moveTo(xx, yy); else ctx.lineTo(xx, yy);
    }
    for (let y = x1; y >= 2022; y--) {
      ctx.lineTo(px(y), py(BY_YEAR.CHN_baseline[y].cbr));
    }
    ctx.closePath();
    ctx.fill();
  }

  // CDR line
  if (field === 'cbr' && (VIS.CHN_cdr || cbrMode === 'chn_scissors')) {
    ctx.strokeStyle = '#64748B';
    ctx.lineWidth = cbrMode === 'chn_scissors' ? 2.5 : 1.5;
    ctx.setLineDash([3, 3]);
    ctx.beginPath();
    let started = false;
    for (let y = Math.max(x0, 2000); y <= x1; y++) {
      const v = BY_YEAR.CHN_baseline[y].cdr;
      if (v == null) continue;
      const xx = px(y), yy = py(v);
      if (!started) { ctx.moveTo(xx, yy); started = true; } else ctx.lineTo(xx, yy);
    }
    ctx.stroke();
  }

  const showCustom = document.getElementById('toggleCustom').checked && VIS.CHN_custom;
  const endLabels = [];

  for (const m of SERIES_META) {
    if (m.key === 'CHN_custom' && !showCustom) continue;
    if (m.key !== 'CHN_custom' && !VIS[m.key]) continue;
    if (cbrMode === 'chn_scissors' && ['JPN','KOR','TWN'].includes(m.key)) continue;

    const map = m.key === 'CHN_custom' ? customByYear : BY_YEAR[m.key];

    // Historical segment (<=2025)
    if (['CHN_baseline', 'JPN', 'KOR', 'TWN'].includes(m.key) && x0 <= 2025) {
      ctx.strokeStyle = m.color;
      ctx.lineWidth = m.width;
      setDash(ctx, m.style, false);
      ctx.beginPath();
      for (let y = x0; y <= Math.min(2025, x1); y++) {
        const xx = px(y), yy = py(map[y][field]);
        if (y === x0) ctx.moveTo(xx, yy); else ctx.lineTo(xx, yy);
      }
      ctx.stroke();
    }

    // Projected segment (>=2025)
    ctx.strokeStyle = m.color;
    ctx.lineWidth = m.width;
    setDash(ctx, m.style, true);
    ctx.beginPath();
    const ys = Math.max(2025, x0);
    for (let y = ys; y <= x1; y++) {
      const xx = px(y), yy = py(map[y][field]);
      if (y === ys) ctx.moveTo(xx, yy); else ctx.lineTo(xx, yy);
    }
    ctx.stroke();

    const endVal = map[x1][field];
    endLabels.push({ yPx: py(endVal), color: m.color, text: `${m.label.split(' ')[0]} ${endVal.toFixed(field==='tfr'?2:1)}${unit}` });
  }

  // Anti-collision right margin labels
  ctx.setLineDash([]);
  endLabels.sort((a, b) => a.yPx - b.yPx);
  for (let i = 1; i < endLabels.length; i++) {
    if (endLabels[i].yPx - endLabels[i - 1].yPx < 14) {
      endLabels[i].yPx = endLabels[i - 1].yPx + 14;
    }
  }
  ctx.font = '700 11px PingFang SC, sans-serif';
  ctx.textAlign = 'left';
  ctx.textBaseline = 'middle';
  for (const lb of endLabels) {
    ctx.fillStyle = lb.color;
    ctx.fillText(lb.text, pad.l + pw + 6, Math.min(pad.t + ph, Math.max(pad.t, lb.yPx)));
  }

  // Axes border
  ctx.strokeStyle = '#94A3B8'; ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.moveTo(pad.l, pad.t); ctx.lineTo(pad.l, pad.t + ph); ctx.lineTo(pad.l + pw, pad.t + ph);
  ctx.stroke();

  // Hover crosshair
  if (hoverYear !== null && hoverYear >= x0 && hoverYear <= x1) {
    const hx = px(hoverYear);
    ctx.strokeStyle = '#0F172A'; ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(hx, pad.t); ctx.lineTo(hx, pad.t + ph); ctx.stroke();
    ctx.setLineDash([]);
  }

  cbrState = { pad, pw, ph, x0, x1, field, unit };
}

// Coordinate notes for Chart 2
const POP_NOTES = {
  peak_idx: {
    warn: false,
    html: '<strong>当前坐标：【峰值人口 = 100 归一化零基线坐标】</strong> —— 将中国(2021峰值14.13亿)、日本(2010峰值1.28亿)、韩国(2020峰值5,184万)、台湾(2019峰值2,360万)统一映射为 <code>Index = P(t) / P_peak × 100</code>，且<strong>纵轴严格从 0 起步</strong>（刻度 50 即代表真实人口腰斩）。这是跨 60 倍体量同图比较“相对存量留存率”最直观、无失真的科学坐标。'
  },
  peak_align: {
    warn: false,
    html: '<strong>当前坐标：【人口达峰年相位对齐坐标 (t - t_peak)】</strong> —— 横轴不再按日历年排列，而是以各自总人口达峰年为原点 <code>t = 0</code>（图中实心圆点代表 2025 年各经济体所处位置：日本已走到 +15 年，台湾 +6 年，韩国 +5 年，中国 +4 年）。消除人口转型早晚的时间差后，日本已发生的轨迹直接成为中韩台未来十余年的实证路标。'
  },
  log_abs: {
    warn: false,
    html: '<strong>当前坐标：【Log10 对数绝对规模同图坐标（500万 – 20亿）】</strong> —— 若既想在一张图上读取真实人数（亿/万），又想比较衰减快慢，对数纵轴是唯一严谨解法：由微积分性质 <code>d(ln P)/dt = r(t)</code>，<strong>对数图上任意两点的曲线斜率严格等于年复合人口增长/萎缩率</strong>，台湾与韩国最陡的尾部斜率直观对应其最剧烈的年化人口收缩。'
  },
  chn_abs: {
    warn: false,
    html: '<strong>当前坐标：【中国大陆总人口独立绝对坐标（0–16 亿零基线）】</strong> —— 聚焦本国绝对体量规划时，采用 0–16 亿等距线性纵轴，完整呈现 UN中方案(2100: 6.06亿)、政策托底(5.69亿)、V2主航道(4.87亿)、深度压力(4.35亿)与紫色结构沙盘曲线的整数关口跨越时点。'
  },
  naive_linear: {
    warn: true,
    html: '<strong>⚠️ 坐标误区反例：【未经归一化的线性绝对人数直接共轴（0–15 亿）】</strong> —— 请看下方效果：由于中国大陆体量（14.1亿）是日本的 11 倍、韩国的 27 倍、台湾的 60 倍，直接线性共轴会导致日本被压缩在底部 8.5% 高度，韩国（3.5%）与台湾（1.6%）退化成紧贴 X 轴的水平死线，完全丧失趋势可读性！这正是为什么跨国总人口同图必须使用 ①峰值归一化 或 ③对数坐标。'
  }
};

let popState = null;
function drawPop(hoverX = null) {
  const noteObj = POP_NOTES[popMode];
  const noteEl = document.getElementById('popCoordNote');
  noteEl.className = 'coord-callout' + (noteObj.warn ? ' warn' : '');
  noteEl.innerHTML = noteObj.html;

  const canvas = document.getElementById('chartPop');
  const { ctx, w, h } = setupCanvas(canvas);
  const pad = { l: 72, r: 138, t: 26, b: 44 };
  const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;

  let x0 = 1970, x1 = 2100, y0 = 0, y1 = 112, isLog = false;
  if (popMode === 'peak_align') { x0 = -35; x1 = 80; y0 = 0; y1 = 112; }
  else if (popMode === 'log_abs') { y0 = 5.0; y1 = 2000.0; isLog = true; }
  else if (popMode === 'chn_abs') { y0 = 0; y1 = 16.0; }
  else if (popMode === 'naive_linear') { y0 = 0; y1 = 15.5; }

  const px = xv => pad.l + (xv - x0) / (x1 - x0) * pw;
  const py = yv => {
    if (isLog) {
      const lv = Math.log10(Math.max(yv, 0.1));
      return pad.t + ph - (lv - Math.log10(y0)) / (Math.log10(y1) - Math.log10(y0)) * ph;
    }
    return pad.t + ph - (yv - y0) / (y1 - y0) * ph;
  };

  ctx.fillStyle = '#FFFFFF';
  ctx.fillRect(0, 0, w, h);

  if (popMode !== 'peak_align') {
    const fx = px(2025);
    ctx.fillStyle = '#F1F5F9';
    ctx.fillRect(fx, pad.t, pad.l + pw - fx, ph);
  }

  // Y grid & labels
  ctx.font = '12px PingFang SC, sans-serif';
  ctx.textAlign = 'right';
  ctx.textBaseline = 'middle';
  let yTicks = [];
  if (popMode === 'peak_idx' || popMode === 'peak_align') {
    yTicks = [0, 25, 50, 75, 100].map(v => [v, String(v)]);
  } else if (popMode === 'log_abs') {
    yTicks = [[5,'500万'],[10,'1,000万'],[25,'2,500万'],[50,'5,000万'],[100,'1亿'],[250,'2.5亿'],[500,'5亿'],[1000,'10亿'],[1500,'15亿']];
  } else {
    yTicks = [0, 3, 6, 9, 12, 15].map(v => [v, `${v}亿`]);
  }
  for (const [yv, lbl] of yTicks) {
    const yy = py(yv);
    ctx.strokeStyle = '#E2E8F0'; ctx.lineWidth = 1; ctx.setLineDash([]);
    ctx.beginPath(); ctx.moveTo(pad.l, yy); ctx.lineTo(pad.l + pw, yy); ctx.stroke();
    ctx.fillStyle = '#475569';
    ctx.fillText(lbl, pad.l - 8, yy);
  }

  // X grid & labels
  ctx.textAlign = 'center'; ctx.textBaseline = 'top';
  if (popMode === 'peak_align') {
    for (let t = -30; t <= 75; t += 15) {
      const xx = px(t);
      ctx.strokeStyle = '#EDF2F7'; ctx.setLineDash([2, 3]);
      ctx.beginPath(); ctx.moveTo(xx, pad.t); ctx.lineTo(xx, pad.t + ph); ctx.stroke();
      ctx.fillStyle = '#475569';
      ctx.fillText(t === 0 ? '达峰年(0)' : (t > 0 ? `+${t}年` : `${t}年`), xx, pad.t + ph + 8);
    }
    const z0 = px(0);
    ctx.strokeStyle = '#64748B'; ctx.lineWidth = 1.2; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(z0, pad.t); ctx.lineTo(z0, pad.t + ph); ctx.stroke();
  } else {
    for (let yr = 1970; yr <= 2100; yr += 15) {
      const xx = px(yr);
      ctx.strokeStyle = '#EDF2F7'; ctx.setLineDash([2, 3]);
      ctx.beginPath(); ctx.moveTo(xx, pad.t); ctx.lineTo(xx, pad.t + ph); ctx.stroke();
      ctx.fillStyle = '#475569';
      ctx.fillText(String(yr), xx, pad.t + ph + 8);
    }
    ctx.fillText('2100', px(2100), pad.t + ph + 8);
    const fx = px(2025);
    ctx.strokeStyle = '#64748B'; ctx.lineWidth = 1.2; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(fx, pad.t); ctx.lineTo(fx, pad.t + ph); ctx.stroke();
  }

  // Half-population line on index views
  if (popMode === 'peak_idx' || popMode === 'peak_align') {
    const y50 = py(50);
    ctx.strokeStyle = '#EF4444'; ctx.lineWidth = 1.1; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(pad.l, y50); ctx.lineTo(pad.l + pw, y50); ctx.stroke();
    ctx.fillStyle = '#B91C1C'; ctx.textAlign = 'left'; ctx.font = '600 11.5px PingFang SC, sans-serif';
    ctx.fillText('50 = 历史峰值规模腰斩线', pad.l + 8, y50 - 14);
  }

  const getPeak = key => {
    if (key.startsWith('CHN')) return PEAKS.CHN;
    return PEAKS[key];
  };

  const transformVal = (key, popM) => {
    if (popMode === 'peak_idx' || popMode === 'peak_align') {
      return popM / getPeak(key)[1] * 100.0;
    } else if (popMode === 'log_abs') {
      return popM;
    } else {
      return popM / 100.0; // 亿人
    }
  };

  // Uncertainty fan for China
  if (VIS.CHN_low && VIS.CHN_high) {
    ctx.fillStyle = 'rgba(200, 29, 37, 0.11)';
    ctx.beginPath();
    for (let y = 2025; y <= 2100; y++) {
      const xv = popMode === 'peak_align' ? (y - 2021) : y;
      const yy = py(transformVal('CHN_high', BY_YEAR.CHN_high[y].pop_m));
      if (y === 2025) ctx.moveTo(px(xv), yy); else ctx.lineTo(px(xv), yy);
    }
    for (let y = 2100; y >= 2025; y--) {
      const xv = popMode === 'peak_align' ? (y - 2021) : y;
      ctx.lineTo(px(xv), py(transformVal('CHN_low', BY_YEAR.CHN_low[y].pop_m)));
    }
    ctx.closePath();
    ctx.fill();
  }

  const showCustom = document.getElementById('toggleCustom').checked && VIS.CHN_custom;
  const endLabels = [];

  for (const m of SERIES_META) {
    if (m.key === 'CHN_custom' && !showCustom) continue;
    if (m.key !== 'CHN_custom' && !VIS[m.key]) continue;
    if (popMode === 'chn_abs' && ['JPN', 'KOR', 'TWN'].includes(m.key)) continue;

    const map = m.key === 'CHN_custom' ? customByYear : BY_YEAR[m.key];
    const [pkYr] = getPeak(m.key);

    // Historical
    if (['CHN_baseline', 'JPN', 'KOR', 'TWN'].includes(m.key)) {
      ctx.strokeStyle = m.color; ctx.lineWidth = m.width;
      setDash(ctx, m.style, false);
      ctx.beginPath();
      let started = false;
      for (let y = 1970; y <= 2025; y++) {
        const xv = popMode === 'peak_align' ? (y - pkYr) : y;
        if (xv < x0 || xv > x1) continue;
        const yy = py(transformVal(m.key, map[y].pop_m));
        if (!started) { ctx.moveTo(px(xv), yy); started = true; } else ctx.lineTo(px(xv), yy);
      }
      ctx.stroke();

      // Current 2025 dot on peak_align
      if (popMode === 'peak_align') {
        const cx = px(2025 - pkYr), cy = py(transformVal(m.key, map[2025].pop_m));
        ctx.fillStyle = m.color;
        ctx.beginPath(); ctx.arc(cx, cy, 4.5, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = '#FFF'; ctx.lineWidth = 1.4; ctx.setLineDash([]); ctx.stroke();
      }
    }

    // Projected
    ctx.strokeStyle = m.color; ctx.lineWidth = m.width;
    setDash(ctx, m.style, true);
    ctx.beginPath();
    let startedP = false, lastX = 0, lastVal = 0, lastRaw = 0;
    for (let y = 2025; y <= 2100; y++) {
      const xv = popMode === 'peak_align' ? (y - pkYr) : y;
      if (xv < x0 || xv > x1) continue;
      const tv = transformVal(m.key, map[y].pop_m);
      const yy = py(tv);
      if (!startedP) { ctx.moveTo(px(xv), yy); startedP = true; } else ctx.lineTo(px(xv), yy);
      lastX = xv; lastVal = tv; lastRaw = map[y].pop_m;
    }
    ctx.stroke();

    let fmtVal = '';
    if (popMode === 'peak_idx' || popMode === 'peak_align') fmtVal = `${lastVal.toFixed(1)}`;
    else fmtVal = lastRaw >= 100 ? `${(lastRaw/100).toFixed(2)}亿` : `${Math.round(lastRaw*100)}万`;
    endLabels.push({ yPx: py(lastVal), color: m.color, text: `${m.label.split(' ')[0]} ${fmtVal}` });
  }

  // Right margin labels
  ctx.setLineDash([]);
  endLabels.sort((a, b) => a.yPx - b.yPx);
  for (let i = 1; i < endLabels.length; i++) {
    if (endLabels[i].yPx - endLabels[i - 1].yPx < 14) endLabels[i].yPx = endLabels[i - 1].yPx + 14;
  }
  ctx.font = '700 11px PingFang SC, sans-serif';
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  for (const lb of endLabels) {
    ctx.fillStyle = lb.color;
    ctx.fillText(lb.text, pad.l + pw + 6, Math.min(pad.t + ph, Math.max(pad.t, lb.yPx)));
  }

  // Border
  ctx.strokeStyle = '#94A3B8'; ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.moveTo(pad.l, pad.t); ctx.lineTo(pad.l, pad.t + ph); ctx.lineTo(pad.l + pw, pad.t + ph);
  ctx.stroke();

  if (hoverX !== null && hoverX >= x0 && hoverX <= x1) {
    const hx = px(hoverX);
    ctx.strokeStyle = '#0F172A'; ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(hx, pad.t); ctx.lineTo(hx, pad.t + ph); ctx.stroke();
    ctx.setLineDash([]);
  }

  popState = { pad, pw, ph, x0, x1 };
}

// ============================================================================
// Hover Tooltips
// ============================================================================
function attachHover(canvasId, ttId, isPop) {
  const canvas = document.getElementById(canvasId);
  const tt = document.getElementById(ttId);

  canvas.addEventListener('mousemove', e => {
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    const st = isPop ? popState : cbrState;
    if (!st || mx < st.pad.l || mx > st.pad.l + st.pw || my < st.pad.t || my > st.pad.t + st.ph) {
      tt.style.display = 'none';
      isPop ? drawPop(null) : drawCBR(null);
      return;
    }
    const xVal = Math.round(st.x0 + (mx - st.pad.l) / st.pw * (st.x1 - st.x0));
    if (isPop) drawPop(xVal); else drawCBR(xVal);

    const showCustom = document.getElementById('toggleCustom').checked && VIS.CHN_custom;
    let rowsHtml = '';

    if (!isPop) {
      const f = st.field;
      for (const m of SERIES_META) {
        if (m.key === 'CHN_custom' && !showCustom) continue;
        if (m.key !== 'CHN_custom' && !VIS[m.key]) continue;
        if (xVal < 2025 && ['CHN_high','CHN_low','CHN_un_wpp','CHN_custom'].includes(m.key)) continue;
        const map = m.key === 'CHN_custom' ? customByYear : BY_YEAR[m.key];
        const r = map[xVal];
        if (!r) continue;
        const vStr = f === 'tfr' ? r.tfr.toFixed(2) : `${r.cbr.toFixed(2)}‰` + (r.births_m ? ` (${r.births_m.toFixed(2)}M)` : '');
        rowsHtml += `<div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:${m.color}"></i>${m.label.split(' ')[0]}</span><span class="tt-val">${vStr}</span></div>`;
      }
      if (f === 'cbr' && BY_YEAR.CHN_baseline[xVal] && BY_YEAR.CHN_baseline[xVal].cdr) {
        rowsHtml += `<div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#64748B"></i>中国粗死亡率</span><span class="tt-val">${BY_YEAR.CHN_baseline[xVal].cdr.toFixed(2)}‰</span></div>`;
      }
      tt.innerHTML = `<div class="tt-head"><span>${xVal} 年 ${xVal <= 2025 ? '(实测)' : '(预估)'}</span><span>${f==='tfr'?'TFR':'出生率(出生数)'}</span></div>${rowsHtml}`;
    } else {
      for (const m of SERIES_META) {
        if (m.key === 'CHN_custom' && !showCustom) continue;
        if (m.key !== 'CHN_custom' && !VIS[m.key]) continue;
        if (popMode === 'chn_abs' && ['JPN','KOR','TWN'].includes(m.key)) continue;
        const map = m.key === 'CHN_custom' ? customByYear : BY_YEAR[m.key];
        const pk = m.key.startsWith('CHN') ? PEAKS.CHN : PEAKS[m.key];
        const yr = popMode === 'peak_align' ? (pk[0] + xVal) : xVal;
        if (yr < 2025 && ['CHN_high','CHN_low','CHN_un_wpp','CHN_custom'].includes(m.key) && popMode !== 'peak_align') continue;
        const r = map[yr];
        if (!r) continue;
        const absStr = r.pop_m >= 100 ? `${(r.pop_m/100).toFixed(2)}亿` : `${(r.pop_m*100).toFixed(0)}万`;
        const idxStr = (r.pop_m / pk[1] * 100).toFixed(1);
        rowsHtml += `<div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:${m.color}"></i>${m.label.split(' ')[0]}${popMode==='peak_align'?`(${yr})`:''}</span><span class="tt-val">${absStr} (${idxStr}%)</span></div>`;
      }
      const headLeft = popMode === 'peak_align' ? `达峰年 ${xVal>=0?'+'+xVal:xVal} 年` : `${xVal} 年 ${xVal <= 2025 ? '(实测)' : '(预估)'}`;
      tt.innerHTML = `<div class="tt-head"><span>${headLeft}</span><span>总人口 (占峰值%)</span></div>${rowsHtml}`;
    }

    tt.style.display = 'block';
    const leftPos = (mx + 260 < rect.width) ? (mx + 16) : (mx - 252);
    tt.style.left = Math.max(8, leftPos) + 'px';
    tt.style.top = Math.max(12, Math.min(rect.height - tt.offsetHeight - 12, my - 20)) + 'px';
  });

  canvas.addEventListener('mouseleave', () => {
    tt.style.display = 'none';
    isPop ? drawPop(null) : drawCBR(null);
  });
}

// ============================================================================
// Sandbox & Milestone Table Updates
// ============================================================================
function onSandboxChange() {
  const uPct = parseFloat(document.getElementById('slU').value);
  const mVal = parseFloat(document.getElementById('slM').value);
  const bNon = parseFloat(document.getElementById('slBnon').value);
  const mac = parseFloat(document.getElementById('slMac').value);

  document.getElementById('valU').textContent = `${uPct.toFixed(0)}% (曾婚率 ${(100 - uPct).toFixed(0)}%)`;
  document.getElementById('valM').textContent = `${mVal.toFixed(2)} 子/已婚妇女`;
  document.getElementById('valBnon').textContent = `${bNon.toFixed(2)} 子/妇女`;
  document.getElementById('valMac').textContent = `+${mac.toFixed(1)} 岁 (至${(29.6 + mac).toFixed(1)}岁)`;

  const steadyTfr = (1.0 - uPct / 100.0) * mVal + bNon;
  document.getElementById('simDesc').textContent = `由底层参数实时推导 → 远期稳态 TFR = ${steadyTfr.toFixed(2)} 子/妇女`;

  customSeries = runCustomSimulation(uPct, mVal, bNon, mac);
  customByYear = {};
  for (const r of customSeries) customByYear[r.year] = r;

  const r35 = customByYear[2035], r50 = customByYear[2050], r100 = customByYear[2100];
  document.getElementById('sim2035Pop').textContent = `${(r35.pop_m/100).toFixed(2)} 亿`;
  document.getElementById('sim2035Sub').textContent = `出生 ${Math.round(r35.births_m*100)}万 | CBR ${r35.cbr.toFixed(2)}‰`;
  document.getElementById('sim2050Pop').textContent = `${(r50.pop_m/100).toFixed(2)} 亿`;
  document.getElementById('sim2050Sub').textContent = `出生 ${Math.round(r50.births_m*100)}万 | CBR ${r50.cbr.toFixed(2)}‰`;
  document.getElementById('sim2100Pop').textContent = `${(r100.pop_m/100).toFixed(2)} 亿`;
  document.getElementById('sim2100Sub').textContent = `峰值留存率 ${(r100.pop_m/1412.6*100).toFixed(1)}% | CBR ${r100.cbr.toFixed(2)}‰`;

  let sub1B = '本世纪未跌破';
  for (let y = 2026; y <= 2100; y++) {
    if (customByYear[y].pop_m < 1000.0) { sub1B = `${y} 年`; break; }
  }
  document.getElementById('simSub1B').textContent = sub1B;
  document.getElementById('sim65Pct').textContent = `2100 年 65岁+ 老龄化率 ${r100.share_65.toFixed(1)}%`;

  const base2100 = BY_YEAR.CHN_baseline[2100].pop_m;
  const diffBase = ((r100.pop_m - base2100) / 100).toFixed(2);
  let msg = `相较 V2 主航道（2100年 ${(base2100/100).toFixed(2)}亿），当前结构参数在 2100 年差值为 ${diffBase >= 0 ? '+'+diffBase : diffBase} 亿人。`;
  if (uPct >= 35) {
    msg += ' 当终身不婚率突破 35% 且非婚生受限时，即便已婚夫妇勉强生育 1 孩，整体 TFR 也会被结构性锁死在 0.65–0.70 以下。';
  } else if (bNon >= 0.25) {
    msg += ' 提高非婚生育保障（解除“结婚→生育”强绑定）是欧美在同等高不婚率下维持更高 TFR 的核心制度变量。';
  }
  document.getElementById('simInsight').textContent = msg;

  buildLegends();
  drawCBR();
  drawPop();
  drawFactor();
  drawMedAge();
  drawPyramid();
}

function applyPreset(uPct, mVal, bNon, mac) {
  document.getElementById('slU').value = uPct;
  document.getElementById('slM').value = mVal;
  document.getElementById('slBnon').value = bNon;
  document.getElementById('slMac').value = mac;
  document.getElementById('toggleCustom').checked = true;
  onSandboxChange();
}

function populateTable() {
  const tbody = document.querySelector('#milestoneTable tbody');
  const yrs = [1980, 1990, 2000, 2010, 2020, 2025, 2030, 2035, 2040, 2050, 2060, 2075, 2100];
  tbody.innerHTML = yrs.map(y => {
    const b = BY_YEAR.CHN_baseline[y];
    const hi = BY_YEAR.CHN_high[y], lo = BY_YEAR.CHN_low[y];
    const jp = BY_YEAR.JPN[y], kr = BY_YEAR.KOR[y], tw = BY_YEAR.TWN[y];
    const hiLo = y <= 2025 ? '历史实测值' : `${(hi.pop_m/100).toFixed(2)}亿 / ${(lo.pop_m/100).toFixed(2)}亿`;
    return `<tr class="${y===2025?'curr-row':''}">
      <td>${y}${y===2025?' (最新实测)':(y>2025?' (预估)':'')}</td>
      <td>${(b.pop_m/100).toFixed(2)} 亿</td>
      <td>${b.cbr.toFixed(2)}‰ / ${b.cdr.toFixed(2)}‰</td>
      <td>${Math.round(b.births_m*100).toLocaleString()} 万</td>
      <td>${hiLo}</td>
      <td>${(jp.pop_m/100).toFixed(3)}亿 (${jp.cbr.toFixed(1)}‰)</td>
      <td>${Math.round(kr.pop_m*100).toLocaleString()}万 (${kr.cbr.toFixed(1)}‰)</td>
      <td>${Math.round(tw.pop_m*100).toLocaleString()}万 (${tw.cbr.toFixed(2)}‰)</td>
    </tr>`;
  }).join('');
}

function downloadCanvas(id, filename) {
  const c = document.getElementById(id);
  const a = document.createElement('a');
  a.download = filename;
  a.href = c.toDataURL('image/png');
  a.click();
}

// Mode switchers
document.getElementById('cbrModeGroup').addEventListener('click', e => {
  const btn = e.target.closest('.seg-btn');
  if (!btn) return;
  document.querySelectorAll('#cbrModeGroup .seg-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  cbrMode = btn.dataset.mode;
  drawCBR();
});

document.getElementById('popModeGroup').addEventListener('click', e => {
  const btn = e.target.closest('.seg-btn');
  if (!btn) return;
  document.querySelectorAll('#popModeGroup .seg-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  popMode = btn.dataset.mode;
  drawPop();
});

// ============================================================================
// Chart 3: V2 TFR Sub-Factor Decomposition (2025 - 2075)
// ============================================================================
const FAC_META = {
  never_married_pct: {
    title: '终身不婚率 U(t)（%）', y0: 0, y1: 48, step: 10, field: 'never_married_pct',
    fmt: v => `${v.toFixed(1)}%`, tickFmt: v => `${v}%`,
    note: '<strong>① 终身不婚率 U(t)（双侧婚恋收缩核心变量）：</strong>2025 起点 18.0%；基准(主航道) → <strong>30.0%</strong>，乐观(政策托底) → <strong>22.0%</strong>，悲观(深度压力) → <strong>38.0%</strong>。零基线直观反映不同婚恋与离婚风险预期下的终生单身占比。'
  },
  marital_fert: {
    title: '已婚平均生育数 M(t)（子/已婚妇女）', y0: 0.8, y1: 1.9, step: 0.2, field: 'marital_fert',
    fmt: v => v.toFixed(2), tickFmt: v => v.toFixed(1), refY: 1.0, refTxt: '独生子女参考线 M = 1.00',
    note: '<strong>② 已婚平均生育数 M(t)（成本与有效婚期约束）：</strong>2025 起点 1.28；基准 → <strong>1.13</strong>（高房价/养育成本与离结比压缩二孩），乐观 → <strong>1.28</strong>（强补贴稳住二孩），悲观 → <strong>1.00</strong>（独生为主）。'
  },
  tempo_factor: {
    title: 'Bongaarts–Feeney 推迟折扣 Tempo(t)', y0: 0.80, y1: 1.04, step: 0.05, field: 'tempo_factor',
    fmt: v => v.toFixed(3), tickFmt: v => v.toFixed(2), refY: 1.0, refTxt: '1.00（MAC 停止后移，扭曲消退）',
    note: '<strong>③ 推迟折扣因子 Tempo(t) = 1 − 0.55·dMAC/dt：</strong>只要平均生育年龄还在后移，时期 TFR 就会被额外折减 5%–15%（2026–2040 年最显著）；2055 年后 MAC 逼近天花板，折扣系数收敛回 <strong>1.00</strong>。'
  },
  mac: {
    title: '平均生育年龄 MAC(t)（岁）', y0: 29.0, y1: 34.0, step: 1.0, field: 'mac',
    fmt: v => `${v.toFixed(2)} 岁`, tickFmt: v => `${v.toFixed(0)}岁`,
    note: '<strong>④ 平均生育年龄 MAC(t)：</strong>2025 起点 29.6 岁；基准 → <strong>32.2 岁</strong>，乐观 → <strong>31.4 岁</strong>，悲观 → <strong>32.8 岁</strong>（其年度斜率 dMAC/dt 直接驱动 ③ 中的 Tempo 折扣）。'
  },
  tfr_quantum: {
    title: '合成 TFR(t) 与 Quantum TFR 对照', y0: 0.4, y1: 1.5, step: 0.2, field: 'tfr',
    fmt: v => v.toFixed(3), tickFmt: v => v.toFixed(1), refY: 1.0, refTxt: '超低生育陷阱线 TFR = 1.00',
    note: '<strong>⑤ 合成结果 TFR(t) vs 无推迟折扣的终身生育率 Quantum TFR（灰虚线为基准 Quantum）：</strong>清晰对比 2025–2045 年间 Tempo 推迟效应如何把时期 TFR 压在终身水平之下，以及 2026 结婚反弹(+10.8%)带来的短期缓冲。'
  }
};

let facState = null;
function drawFactor(hoverYear = null) {
  const meta = FAC_META[facMode];
  document.getElementById('facCoordNote').innerHTML = meta.note;
  const canvas = document.getElementById('chartFactor');
  const { ctx, w, h } = setupCanvas(canvas);
  const pad = { l: 64, r: 128, t: 22, b: 38 };
  const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
  const x0 = 2025, x1 = 2075;
  const y0 = meta.y0, y1 = meta.y1;
  const px = xv => pad.l + (xv - x0) / (x1 - x0) * pw;
  const py = yv => pad.t + ph - (yv - y0) / (y1 - y0) * ph;

  ctx.fillStyle = '#FFFFFF';
  ctx.fillRect(0, 0, w, h);

  // Horizontal grid
  ctx.font = '12px PingFang SC, sans-serif';
  ctx.textAlign = 'right';
  ctx.textBaseline = 'middle';
  for (let v = y0; v <= y1 + 1e-6; v += meta.step) {
    const yy = py(v);
    ctx.strokeStyle = '#E2E8F0'; ctx.lineWidth = 1; ctx.setLineDash([]);
    ctx.beginPath(); ctx.moveTo(pad.l, yy); ctx.lineTo(pad.l + pw, yy); ctx.stroke();
    ctx.fillStyle = '#475569';
    ctx.fillText(meta.tickFmt(v), pad.l - 8, yy);
  }
  // Vertical grid
  ctx.textAlign = 'center'; ctx.textBaseline = 'top';
  for (let yr = 2025; yr <= 2075; yr += 10) {
    const xx = px(yr);
    ctx.strokeStyle = '#EDF2F7'; ctx.setLineDash([2, 3]);
    ctx.beginPath(); ctx.moveTo(xx, pad.t); ctx.lineTo(xx, pad.t + ph); ctx.stroke();
    ctx.fillStyle = '#475569';
    ctx.fillText(String(yr), xx, pad.t + ph + 8);
  }

  // Reference line
  if (meta.refY !== undefined) {
    const ry = py(meta.refY);
    ctx.strokeStyle = meta.refY === 1.0 && facMode === 'tempo_factor' ? '#16A34A' : '#94A3B8';
    ctx.lineWidth = 1.2; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(pad.l, ry); ctx.lineTo(pad.l + pw, ry); ctx.stroke();
    ctx.fillStyle = meta.refY === 1.0 && facMode === 'tempo_factor' ? '#15803D' : '#475569';
    ctx.textAlign = 'left'; ctx.textBaseline = 'bottom'; ctx.font = '600 11px PingFang SC, sans-serif';
    ctx.fillText(meta.refTxt, pad.l + 8, ry - 4);
  }

  const f = meta.field;
  // Shaded envelope between high and low
  ctx.fillStyle = 'rgba(200, 29, 37, 0.11)';
  ctx.beginPath();
  for (let y = x0; y <= x1; y++) {
    const v = Math.max(BY_YEAR.CHN_high[y][f], BY_YEAR.CHN_low[y][f]);
    if (y === x0) ctx.moveTo(px(y), py(v)); else ctx.lineTo(px(y), py(v));
  }
  for (let y = x1; y >= x0; y--) {
    const v = Math.min(BY_YEAR.CHN_high[y][f], BY_YEAR.CHN_low[y][f]);
    ctx.lineTo(px(y), py(v));
  }
  ctx.closePath(); ctx.fill();

  // Baseline Quantum TFR reference on tfr_quantum tab
  if (facMode === 'tfr_quantum') {
    ctx.strokeStyle = '#64748B'; ctx.lineWidth = 1.8; ctx.setLineDash([5, 4]);
    ctx.beginPath();
    for (let y = x0; y <= x1; y++) {
      const yy = py(BY_YEAR.CHN_baseline[y].quantum_tfr);
      if (y === x0) ctx.moveTo(px(y), yy); else ctx.lineTo(px(y), yy);
    }
    ctx.stroke();
  }

  const showCustom = document.getElementById('toggleCustom').checked;
  const fSeries = [
    { label: '基准(主航道)', map: BY_YEAR.CHN_baseline, color: '#C81D25', w: 2.8, dash: [] },
    { label: '乐观(政策托底)', map: BY_YEAR.CHN_high, color: '#E06D53', w: 2.0, dash: [6, 4] },
    { label: '悲观(深度压力)', map: BY_YEAR.CHN_low, color: '#7A1C24', w: 2.0, dash: [2.5, 3.5] },
  ];
  if (showCustom && customByYear[2075]) {
    fSeries.push({ label: '结构沙盘', map: customByYear, color: '#7C3AED', w: 2.4, dash: [] });
  }

  const labels = [];
  for (const s of fSeries) {
    ctx.strokeStyle = s.color; ctx.lineWidth = s.w; ctx.setLineDash(s.dash);
    ctx.beginPath();
    for (let y = x0; y <= x1; y++) {
      const val = s.map[y][f];
      if (val == null) continue;
      const yy = py(Math.min(y1, Math.max(y0, val)));
      if (y === x0) ctx.moveTo(px(y), yy); else ctx.lineTo(px(y), yy);
    }
    ctx.stroke();
    const endV = s.map[x1][f];
    labels.push({ yPx: py(Math.min(y1, Math.max(y0, endV))), color: s.color, text: `${s.label} ${meta.fmt(endV)}` });
  }

  // Right-margin anti-collision labels
  ctx.setLineDash([]);
  labels.sort((a, b) => a.yPx - b.yPx);
  for (let i = 1; i < labels.length; i++) {
    if (labels[i].yPx - labels[i - 1].yPx < 15) labels[i].yPx = labels[i - 1].yPx + 15;
  }
  ctx.font = '700 11px PingFang SC, sans-serif';
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  for (const lb of labels) {
    ctx.fillStyle = lb.color;
    ctx.fillText(lb.text, pad.l + pw + 7, Math.min(pad.t + ph, Math.max(pad.t, lb.yPx)));
  }

  // Axes
  ctx.strokeStyle = '#94A3B8'; ctx.lineWidth = 1.2;
  ctx.beginPath(); ctx.moveTo(pad.l, pad.t); ctx.lineTo(pad.l, pad.t + ph); ctx.lineTo(pad.l + pw, pad.t + ph); ctx.stroke();

  if (hoverYear !== null && hoverYear >= x0 && hoverYear <= x1) {
    const hx = px(hoverYear);
    ctx.strokeStyle = '#0F172A'; ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(hx, pad.t); ctx.lineTo(hx, pad.t + ph); ctx.stroke();
    ctx.setLineDash([]);
  }
  facState = { pad, pw, ph, x0, x1, meta };
}

function attachFactorHover() {
  const canvas = document.getElementById('chartFactor');
  const tt = document.getElementById('ttFactor');
  canvas.addEventListener('mousemove', e => {
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    if (!facState || mx < facState.pad.l || mx > facState.pad.l + facState.pw || my < facState.pad.t || my > facState.pad.t + facState.ph) {
      tt.style.display = 'none';
      drawFactor(null);
      return;
    }
    const yr = Math.round(facState.x0 + (mx - facState.pad.l) / facState.pw * (facState.x1 - facState.x0));
    drawFactor(yr);
    const { meta } = facState;
    const f = meta.field;
    const showCustom = document.getElementById('toggleCustom').checked && customByYear[yr];
    let rows = `
      <div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#E06D53"></i>乐观(政策托底)</span><span class="tt-val">${meta.fmt(BY_YEAR.CHN_high[yr][f])}</span></div>
      <div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#C81D25"></i>基准(主航道)</span><span class="tt-val">${meta.fmt(BY_YEAR.CHN_baseline[yr][f])}</span></div>
      <div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#7A1C24"></i>悲观(深度压力)</span><span class="tt-val">${meta.fmt(BY_YEAR.CHN_low[yr][f])}</span></div>
    `;
    if (showCustom) {
      rows += `<div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#7C3AED"></i>结构沙盘</span><span class="tt-val">${meta.fmt(customByYear[yr][f])}</span></div>`;
    }
    if (facMode === 'tfr_quantum') {
      rows += `<div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#64748B"></i>基准 Quantum TFR</span><span class="tt-val">${BY_YEAR.CHN_baseline[yr].quantum_tfr.toFixed(3)}</span></div>`;
    }
    tt.innerHTML = `<div class="tt-head"><span>${yr} 年</span><span>${meta.title.split('（')[0]}</span></div>${rows}`;
    tt.style.display = 'block';
    tt.style.left = Math.max(8, (mx + 250 < rect.width ? mx + 16 : mx - 246)) + 'px';
    tt.style.top = Math.max(12, Math.min(rect.height - tt.offsetHeight - 12, my - 20)) + 'px';
  });
  canvas.addEventListener('mouseleave', () => {
    tt.style.display = 'none';
    drawFactor(null);
  });
}

document.getElementById('facModeGroup').addEventListener('click', e => {
  const btn = e.target.closest('.seg-btn');
  if (!btn) return;
  document.querySelectorAll('#facModeGroup .seg-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  facMode = btn.dataset.mode;
  drawFactor();
});

// ============================================================================
// Chart 4: Median Age Projection (1970-2100)
// ============================================================================
let medMode = 'med_full';
let medState = null;

function drawMedAge(hoverYear = null) {
  const canvas = document.getElementById('chartMedAge');
  if (!canvas) return;
  const { ctx, w, h } = setupCanvas(canvas);
  const pad = { l: 64, r: 140, t: 28, b: 44 };
  const pw = w - pad.l - pad.r;
  const ph = h - pad.t - pad.b;

  const isZoom = medMode === 'med_zoom';
  const x0 = isZoom ? 2020 : 1970;
  const x1 = isZoom ? 2075 : 2100;
  const y0 = isZoom ? 35 : 15;
  const y1 = isZoom ? 70 : 85;
  const yStep = isZoom ? 5 : 10;
  const xStep = isZoom ? 10 : 15;

  const px = y => pad.l + (y - x0) / (x1 - x0) * pw;
  const py = v => pad.t + ph - (v - y0) / (y1 - y0) * ph;

  ctx.fillStyle = '#FFFFFF';
  ctx.fillRect(0, 0, w, h);

  // Shaded forecast zone
  if (x0 < 2025 && x1 > 2025) {
    const fx = px(2025);
    ctx.fillStyle = 'rgba(241, 245, 249, 0.78)';
    ctx.fillRect(fx, pad.t, pad.l + pw - fx, ph);
    ctx.strokeStyle = '#64748B';
    ctx.lineWidth = 1.2;
    ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(fx, pad.t); ctx.lineTo(fx, pad.t + ph); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = '#475569';
    ctx.font = '700 11px PingFang SC, sans-serif';
    ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    ctx.fillText('2025 基准 → 推演区间', fx + 6, pad.t + 6);
  }

  // Horizontal grid + Y labels
  ctx.font = '500 11px PingFang SC, sans-serif';
  ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
  for (let v = y0; v <= y1; v += yStep) {
    const yy = py(v);
    ctx.strokeStyle = '#E2E8F0'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(pad.l, yy); ctx.lineTo(pad.l + pw, yy); ctx.stroke();
    ctx.fillStyle = '#475569';
    ctx.fillText(`${v}岁`, pad.l - 8, yy);
  }

  // Vertical grid + X labels
  ctx.textAlign = 'center'; ctx.textBaseline = 'top';
  for (let y = x0; y <= x1; y += xStep) {
    const xx = px(y);
    ctx.strokeStyle = '#E2E8F0'; ctx.lineWidth = 0.8; ctx.setLineDash([2, 3]);
    ctx.beginPath(); ctx.moveTo(xx, pad.t); ctx.lineTo(xx, pad.t + ph); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = '#475569';
    ctx.fillText(String(y), xx, pad.t + ph + 8);
  }
  if ((x1 - x0) % xStep !== 0) {
    ctx.fillText(String(x1), px(x1), pad.t + ph + 8);
  }

  // Reference thresholds (40, 50, 60)
  for (const [val, txt, col] of [[40, '40岁', '#94A3B8'], [50, '50岁 (超老龄平台)', '#64748B'], [60, '60岁 (半数花甲)', '#B91C1C']]) {
    if (val > y0 && val < y1) {
      const yy = py(val);
      ctx.strokeStyle = col; ctx.lineWidth = 1; ctx.setLineDash([4, 4]);
      ctx.beginPath(); ctx.moveTo(pad.l, yy); ctx.lineTo(pad.l + pw, yy); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = col; ctx.font = '600 10px PingFang SC, sans-serif';
      ctx.textAlign = 'left'; ctx.textBaseline = 'bottom';
      ctx.fillText(txt, pad.l + 6, yy - 3);
    }
  }

  // Uncertainty fan (China low fertility = higher median age, high fertility = lower median age)
  const fxStart = Math.max(x0, 2025);
  ctx.fillStyle = 'rgba(200, 29, 37, 0.13)';
  ctx.beginPath();
  for (let y = fxStart; y <= x1; y++) {
    const yy = py(Math.min(y1, Math.max(y0, BY_YEAR.CHN_low[y].median_age)));
    if (y === fxStart) ctx.moveTo(px(y), yy); else ctx.lineTo(px(y), yy);
  }
  for (let y = x1; y >= fxStart; y--) {
    ctx.lineTo(px(y), py(Math.min(y1, Math.max(y0, BY_YEAR.CHN_high[y].median_age))));
  }
  ctx.closePath();
  ctx.fill();

  const showCustom = document.getElementById('toggleCustom').checked && customByYear[x1];
  const mSeries = [
    { key: 'JPN', label: '日本', map: BY_YEAR.JPN, color: '#1D5B9B', w: 2.1, peer: true },
    { key: 'KOR', label: '韩国', map: BY_YEAR.KOR, color: '#008B74', w: 2.1, peer: true },
    { key: 'TWN', label: '台湾', map: BY_YEAR.TWN, color: '#D97706', w: 2.1, peer: true },
    { key: 'CHN_un_wpp', label: 'UN对照', map: BY_YEAR.CHN_un_wpp, color: '#8B6B3E', w: 1.6, dash: [5, 4] },
    { key: 'CHN_high', label: '政策托底', map: BY_YEAR.CHN_high, color: '#E06D53', w: 1.8, dash: [6, 4] },
    { key: 'CHN_low', label: '深度压力', map: BY_YEAR.CHN_low, color: '#7A1C24', w: 1.8, dash: [2.5, 3.5] },
    { key: 'CHN_baseline', label: '中国主航道', map: BY_YEAR.CHN_baseline, color: '#C81D25', w: 3.0 },
  ];
  if (showCustom) {
    mSeries.push({ key: 'CHN_custom', label: '结构沙盘', map: customByYear, color: '#7C3AED', w: 2.6 });
  }

  const labels = [];
  for (const s of mSeries) {
    if (s.key !== 'CHN_custom' && !VIS[s.key]) continue;
    ctx.strokeStyle = s.color; ctx.lineWidth = s.w;
    if (s.peer) {
      // Historical solid
      ctx.setLineDash([]);
      ctx.beginPath();
      let started = false;
      for (let y = x0; y <= Math.min(2025, x1); y++) {
        const yy = py(Math.min(y1, Math.max(y0, s.map[y].median_age)));
        if (!started) { ctx.moveTo(px(y), yy); started = true; } else ctx.lineTo(px(y), yy);
      }
      ctx.stroke();
      // Projected dashed
      if (x1 > 2025) {
        ctx.setLineDash([6, 4]);
        ctx.beginPath();
        for (let y = Math.max(2025, x0); y <= x1; y++) {
          const yy = py(Math.min(y1, Math.max(y0, s.map[y].median_age)));
          if (y === Math.max(2025, x0)) ctx.moveTo(px(y), yy); else ctx.lineTo(px(y), yy);
        }
        ctx.stroke();
      }
    } else {
      ctx.setLineDash(s.dash || []);
      ctx.beginPath();
      for (let y = x0; y <= x1; y++) {
        const yy = py(Math.min(y1, Math.max(y0, s.map[y].median_age)));
        if (y === x0) ctx.moveTo(px(y), yy); else ctx.lineTo(px(y), yy);
      }
      ctx.stroke();
    }
    const endV = s.map[x1].median_age;
    labels.push({ yPx: py(Math.min(y1, Math.max(y0, endV))), color: s.color, text: `${s.label} ${endV.toFixed(1)}岁` });
  }

  // Right-margin anti-collision labels
  ctx.setLineDash([]);
  labels.sort((a, b) => a.yPx - b.yPx);
  for (let i = 1; i < labels.length; i++) {
    if (labels[i].yPx - labels[i - 1].yPx < 14) labels[i].yPx = labels[i - 1].yPx + 14;
  }
  ctx.font = '700 11px PingFang SC, sans-serif';
  ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
  for (const lb of labels) {
    ctx.fillStyle = lb.color;
    ctx.fillText(lb.text, pad.l + pw + 8, Math.min(pad.t + ph, Math.max(pad.t, lb.yPx)));
  }

  // Axes
  ctx.strokeStyle = '#94A3B8'; ctx.lineWidth = 1.2;
  ctx.beginPath(); ctx.moveTo(pad.l, pad.t); ctx.lineTo(pad.l, pad.t + ph); ctx.lineTo(pad.l + pw, pad.t + ph); ctx.stroke();

  if (hoverYear !== null && hoverYear >= x0 && hoverYear <= x1) {
    const hx = px(hoverYear);
    ctx.strokeStyle = '#0F172A'; ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(hx, pad.t); ctx.lineTo(hx, pad.t + ph); ctx.stroke();
    ctx.setLineDash([]);
  }
  medState = { pad, pw, ph, x0, x1 };
}

function attachMedAgeHover() {
  const canvas = document.getElementById('chartMedAge');
  const tt = document.getElementById('ttMedAge');
  if (!canvas) return;
  canvas.addEventListener('mousemove', e => {
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    if (!medState || mx < medState.pad.l || mx > medState.pad.l + medState.pw || my < medState.pad.t || my > medState.pad.t + medState.ph) {
      tt.style.display = 'none';
      drawMedAge(null);
      return;
    }
    const yr = Math.round(medState.x0 + (mx - medState.pad.l) / medState.pw * (medState.x1 - medState.x0));
    drawMedAge(yr);
    const showCustom = document.getElementById('toggleCustom').checked && customByYear[yr];
    let rows = `
      <div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#7A1C24"></i>深度压力</span><span class="tt-val">${BY_YEAR.CHN_low[yr].median_age.toFixed(1)} 岁</span></div>
      <div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#C81D25"></i>中国主航道</span><span class="tt-val">${BY_YEAR.CHN_baseline[yr].median_age.toFixed(1)} 岁</span></div>
      <div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#E06D53"></i>政策托底</span><span class="tt-val">${BY_YEAR.CHN_high[yr].median_age.toFixed(1)} 岁</span></div>
      <div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#8B6B3E"></i>UN WPP 2024</span><span class="tt-val">${BY_YEAR.CHN_un_wpp[yr].median_age.toFixed(1)} 岁</span></div>
    `;
    if (showCustom) {
      rows += `<div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#7C3AED"></i>结构沙盘</span><span class="tt-val">${customByYear[yr].median_age.toFixed(1)} 岁</span></div>`;
    }
    rows += `
      <div class="tt-row" style="margin-top:4px;padding-top:4px;border-top:1px solid #E2E8F0;"><span class="tt-lbl"><i class="tt-dot" style="background:#1D5B9B"></i>日本</span><span class="tt-val">${BY_YEAR.JPN[yr].median_age.toFixed(1)} 岁</span></div>
      <div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#008B74"></i>韩国</span><span class="tt-val">${BY_YEAR.KOR[yr].median_age.toFixed(1)} 岁</span></div>
      <div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#D97706"></i>中国台湾</span><span class="tt-val">${BY_YEAR.TWN[yr].median_age.toFixed(1)} 岁</span></div>
    `;
    tt.innerHTML = `<div class="tt-head"><span>${yr} 年</span><span>中位数年龄</span></div>${rows}`;
    tt.style.display = 'block';
    tt.style.left = Math.max(8, (mx + 250 < rect.width ? mx + 16 : mx - 246)) + 'px';
    tt.style.top = Math.max(12, Math.min(rect.height - tt.offsetHeight - 12, my - 20)) + 'px';
  });
  canvas.addEventListener('mouseleave', () => {
    tt.style.display = 'none';
    drawMedAge(null);
  });
}

document.getElementById('medModeGroup').addEventListener('click', e => {
  const btn = e.target.closest('.seg-btn');
  if (!btn) return;
  document.querySelectorAll('#medModeGroup .seg-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  medMode = btn.dataset.mode;
  drawMedAge();
});

// ============================================================================
// Chart 5: Population Pyramids (2025-2100 every 15 years)
// ============================================================================
let pyrScen = 'CHN_baseline';
let pyrScale = 'pct';
let pyrBoxes = [];

function drawPyramid() {
  const canvas = document.getElementById('chartPyramid');
  if (!canvas || !RAW.pyramids) return;
  const { ctx, w, h } = setupCanvas(canvas);
  ctx.fillStyle = '#F8FAFC';
  ctx.fillRect(0, 0, w, h);

  const years = RAW.pyramids.years;
  const ageLabels = RAW.pyramids.age_labels;
  const nBins = ageLabels.length;
  const cols = w < 720 ? 2 : 3;
  const rows = Math.ceil(years.length / cols);
  const gap = 14;
  const cardW = (w - gap * (cols + 1)) / cols;
  const cardH = (h - gap * (rows + 1)) / rows;

  const isCustom = pyrScen === 'CHN_custom';
  const dataMap = isCustom ? (window.customPyramids || RAW.pyramids.CHN_baseline) : RAW.pyramids[pyrScen];
  const statMap = isCustom ? customByYear : BY_YEAR[pyrScen];

  const isPct = pyrScale === 'pct';
  let maxVal = isPct ? 7.0 : 0;
  if (!isPct) {
    for (const yr of years) {
      const p = dataMap[String(yr)];
      for (let b = 0; b < nBins; b++) {
        maxVal = Math.max(maxVal, p.male[b], p.female[b]);
      }
    }
    maxVal = Math.ceil(maxVal / 10) * 10 || 60;
  }

  pyrBoxes = [];
  for (let i = 0; i < years.length; i++) {
    const yr = years[i];
    const r = Math.floor(i / cols);
    const c = i % cols;
    const cx = gap + c * (cardW + gap);
    const cy = gap + r * (cardH + gap);

    const p = dataMap[String(yr)];
    let tot = 0;
    for (let b = 0; b < nBins; b++) tot += p.male[b] + p.female[b];
    const rec = statMap[yr] || BY_YEAR.CHN_baseline[yr];
    const med = rec.median_age;
    const s65 = rec.share_65;

    // Card frame
    ctx.fillStyle = '#FFFFFF';
    ctx.strokeStyle = isCustom ? '#DDD6FE' : '#E2E8F0';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect ? ctx.roundRect(cx, cy, cardW, cardH, 8) : ctx.rect(cx, cy, cardW, cardH);
    ctx.fill();
    ctx.stroke();

    // Header
    ctx.fillStyle = yr === 2025 ? '#C81D25' : (isCustom ? '#6D28D9' : '#0F172A');
    ctx.font = '800 13.5px PingFang SC, sans-serif';
    ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    ctx.fillText(String(yr), cx + 12, cy + 10);

    ctx.fillStyle = '#475569';
    ctx.font = '600 10.8px PingFang SC, sans-serif';
    ctx.fillText(`${(tot / 100).toFixed(2)}亿 · 中位${med.toFixed(1)}岁 · 65+占${s65.toFixed(1)}%`, cx + 56, cy + 12);

    const px0 = cx + 40;
    const pw = cardW - 54;
    const midX = px0 + pw / 2;
    const py0 = cy + 36;
    const ph = cardH - 60;
    const bandH = ph / nBins;

    // Gridlines
    const ticks = isPct ? [-6, -3, 0, 3, 6] : [-Math.round(maxVal), -Math.round(maxVal / 2), 0, Math.round(maxVal / 2), Math.round(maxVal)];
    ctx.font = '500 9.5px PingFang SC, sans-serif';
    ctx.textAlign = 'center'; ctx.textBaseline = 'top';
    for (const tk of ticks) {
      const gx = midX + (tk / maxVal) * (pw / 2);
      ctx.strokeStyle = tk === 0 ? '#94A3B8' : '#E2E8F0';
      ctx.lineWidth = tk === 0 ? 1.1 : 0.8;
      ctx.setLineDash(tk === 0 ? [] : [2, 3]);
      ctx.beginPath(); ctx.moveTo(gx, py0); ctx.lineTo(gx, py0 + ph); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = '#64748B';
      ctx.fillText(isPct ? `${Math.abs(tk)}%` : `${Math.round(Math.abs(tk) * 100)}万`, gx, py0 + ph + 4);
    }

    // Bars
    const fCol = isCustom ? '#7C3AED' : '#C81D25';
    const mCol = isCustom ? '#4F46E5' : '#1D5B9B';
    for (let b = 0; b < nBins; b++) {
      const by = py0 + ph - (b + 1) * bandH + 0.6;
      const bh = Math.max(1.0, bandH - 1.2);
      const mv = isPct ? (p.male[b] / tot * 100) : p.male[b];
      const fv = isPct ? (p.female[b] / tot * 100) : p.female[b];
      const mw = Math.min(pw / 2, (mv / maxVal) * (pw / 2));
      const fw = Math.min(pw / 2, (fv / maxVal) * (pw / 2));
      ctx.fillStyle = mCol; ctx.fillRect(midX - mw, by, mw, bh);
      ctx.fillStyle = fCol; ctx.fillRect(midX, by, fw, bh);
      if (b % 4 === 0 || b === nBins - 1) {
        ctx.fillStyle = '#475569';
        ctx.font = '500 9px PingFang SC, sans-serif';
        ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
        ctx.fillText(b === nBins - 1 ? '100+' : String(b * 5), px0 - 4, by + bh / 2);
      }
    }

    // Age 15 & 65 dashed lines
    for (const am of [15, 65]) {
      const ly = py0 + ph - (am / 5.0) * bandH;
      ctx.strokeStyle = 'rgba(71,85,105,0.68)';
      ctx.lineWidth = 1; ctx.setLineDash([3, 3]);
      ctx.beginPath(); ctx.moveTo(px0, ly); ctx.lineTo(px0 + pw, ly); ctx.stroke();
      ctx.setLineDash([]);
    }

    // Median age horizontal purple line
    const my = py0 + ph - (Math.min(100, med) / 5.0) * bandH;
    ctx.strokeStyle = '#7C3AED'; ctx.lineWidth = 1.8;
    ctx.beginPath(); ctx.moveTo(px0, my); ctx.lineTo(px0 + pw, my); ctx.stroke();

    pyrBoxes.push({ yr, p, tot, px0, pw, py0, ph, bandH, nBins });
  }
}

function attachPyramidHover() {
  const canvas = document.getElementById('chartPyramid');
  const tt = document.getElementById('ttPyramid');
  if (!canvas) return;
  canvas.addEventListener('mousemove', e => {
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    const hit = pyrBoxes.find(b => mx >= b.px0 && mx <= b.px0 + b.pw && my >= b.py0 && my <= b.py0 + b.ph);
    if (!hit) { tt.style.display = 'none'; return; }
    const idx = Math.min(hit.nBins - 1, Math.max(0, Math.floor((hit.py0 + hit.ph - my) / hit.bandH)));
    const lbl = RAW.pyramids.age_labels[idx];
    const mM = hit.p.male[idx], fM = hit.p.female[idx];
    tt.innerHTML = `
      <div class="tt-head"><span>${hit.yr} 年</span><span>${lbl} 岁组</span></div>
      <div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#1D5B9B"></i>男性</span><span class="tt-val">${(mM * 100).toFixed(0)} 万 (${(mM / hit.tot * 100).toFixed(2)}%)</span></div>
      <div class="tt-row"><span class="tt-lbl"><i class="tt-dot" style="background:#C81D25"></i>女性</span><span class="tt-val">${(fM * 100).toFixed(0)} 万 (${(fM / hit.tot * 100).toFixed(2)}%)</span></div>
      <div class="tt-row" style="margin-top:3px;padding-top:3px;border-top:1px solid #E2E8F0;"><span class="tt-lbl">合计</span><span class="tt-val">${((mM + fM) * 100).toFixed(0)} 万 (${((mM + fM) / hit.tot * 100).toFixed(2)}%)</span></div>
    `;
    tt.style.display = 'block';
    tt.style.left = Math.max(8, (mx + 230 < rect.width ? mx + 14 : mx - 226)) + 'px';
    tt.style.top = Math.max(10, Math.min(rect.height - tt.offsetHeight - 10, my - 18)) + 'px';
  });
  canvas.addEventListener('mouseleave', () => { tt.style.display = 'none'; });
}

document.getElementById('pyrScenGroup').addEventListener('click', e => {
  const btn = e.target.closest('.seg-btn');
  if (!btn) return;
  document.querySelectorAll('#pyrScenGroup .seg-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  pyrScen = btn.dataset.scen;
  drawPyramid();
});

document.getElementById('pyrScaleGroup').addEventListener('click', e => {
  const btn = e.target.closest('.seg-btn');
  if (!btn) return;
  document.querySelectorAll('#pyrScaleGroup .seg-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  pyrScale = btn.dataset.scale;
  drawPyramid();
});

window.addEventListener('resize', () => { drawCBR(); drawPop(); drawFactor(); drawMedAge(); drawPyramid(); });

// Init
populateTable();
attachHover('chartCBR', 'ttCBR', false);
attachHover('chartPop', 'ttPop', true);
attachFactorHover();
attachMedAgeHover();
attachPyramidHover();
onSandboxChange();
</script>
</body>
</html>
"""

def build_childcare_section(cc):
    chart6_html = ""
    chart6_path = ROOT_DIR / "charts" / "chart6_childcare_cost_2026_2050.svg"
    if chart6_path.exists():
        svg = chart6_path.read_text(encoding="utf-8").strip()
        if svg.startswith("<?xml"):
            svg = svg.split("?>", 1)[1].strip()
        chart6_html = (
            '<div style="margin:14px 0 18px;padding:10px;border:1px solid var(--border);'
            'border-radius:10px;background:#FFFFFF;overflow-x:auto;">'
            + svg + "</div>"
        )
    meta = cc["meta"]
    y26 = cc["y2026"]
    lt = cc["lifetime"]
    sc26 = cc["scenarios_2026"]
    seg_rows = "".join(
        f"<tr><td>{s['name']}</td><td>{s['share']*100:.0f}%</td>"
        f"<td>{s['neutral_takeup']*100:.0f}%</td>"
        f"<td>{s['share']*s['neutral_takeup']*100:.1f}%</td></tr>"
        for s in meta["u3_segments"]
    )
    key_rows = ""
    for r in cc["key_years"]:
        cls = ' class="curr-row"' if r["year"] == 2030 else ""
        key_rows += (
            f"<tr{cls}><td>{r['year']}</td>"
            f"<td>{r['stock_m']*100:,.0f}</td>"
            f"<td>{r['cost_target_yi']:,.0f}</td>"
            f"<td>{r['ramp']*100:.0f}%</td>"
            f"<td><strong>{r['cost_budget_yi']:,.0f}</strong></td>"
            f"<td>{r['pct_gdp_budget']*100:.2f}%</td>"
            f"<td>{r['jobs_budget_wan']:,.0f}</td>"
            f"<td>{r['female_new_workers_budget_wan']:,.0f}</td>"
            f"<td>{r['tax_offset_budget_yi']:,.0f}</td>"
            f"<td>{r['net_cost_budget_yi']:,.0f}</td></tr>"
        )
    scen_labels = {
        "conservative": ("保守托底", "21.4%", "86% / 42%", "38.3% / 26.7%"),
        "neutral": ("中性普惠（正向循环基准包）", "30.6%", "90% / 55%", "51.1% / 35.6%"),
        "high": ("高覆盖对标", "41.3%", "94% / 70%", "65.4% / 45.5%"),
    }
    scen_rows = ""
    for k in ("conservative", "neutral", "high"):
        r = sc26[k]
        lab, u3r, pr, sr = scen_labels[k]
        cls = ' class="curr-row"' if k == "neutral" else ""
        scen_rows += (
            f"<tr{cls}><td>{lab}</td><td>{u3r}</td><td>{pr}</td><td>{sr}</td>"
            f"<td>{r['participants_u3_m']*100:,.0f} / {r['participants_pre_ext_m']*100:,.0f} / {r['participants_term_m']*100:,.0f}</td>"
            f"<td><strong>{r['cost_target_yi']:,.0f}</strong></td>"
            f"<td>{r['pct_gdp_target']*100:.2f}%</td>"
            f"<td>{r['jobs_wan']:,.0f}</td>"
            f"<td>{r['net_cost_target_yi']:,.0f}</td></tr>"
        )
    benefit_rows = ""
    for i, b in enumerate(cc.get("benefit_scenarios", [])):
        cls = ' class="curr-row"' if i == len(cc["benefit_scenarios"]) - 1 else ""
        rng = b["total_gdp_uplift_range_yi"]
        trng = b["tax_offset_range_yi"]
        nrng = b["net_cost_range_yi"]
        benefit_rows += (
            f"<tr{cls}><td>{b['label']}</td>"
            f"<td><strong>{b['cost_yi']:,.0f}</strong></td>"
            f"<td>{b['pct_gdp']*100:.2f}%</td>"
            f"<td>{b['pct_fiscal']*100:.2f}%</td>"
            f"<td>{b['jobs_wan']:,.0f}</td>"
            f"<td>{b['female_workers_wan']:,.0f}</td>"
            f"<td>{b['total_gdp_uplift_mid_yi']:,.0f}<br><span style='font-size:10.5px;color:var(--muted);'>({rng[0]:,.0f}–{rng[1]:,.0f})</span></td>"
            f"<td>{b['tax_offset_mid_yi']:,.0f}<br><span style='font-size:10.5px;color:var(--muted);'>({trng[0]:,.0f}–{trng[1]:,.0f})</span></td>"
            f"<td>{b['net_cost_mid_yi']:,.0f}<br><span style='font-size:10.5px;color:var(--muted);'>({nrng[0]:,.0f}–{nrng[1]:,.0f})</span></td>"
            f"<td><strong>{b['pct_fiscal_net_mid']*100:.2f}%</strong></td></tr>"
        )
    return f"""
  <section class="section-card" id="childcare">
    <div class="section-head">
      <div>
        <h2>普惠公托（0–12 岁）精细化队列成本测算：花多少钱能形成“正向循环”？</h2>
        <p>不再用“792 万新生儿 × 单孩成本”粗算：直接调用本项目 2026–2050 年 <strong>0–12 岁分单岁队列</strong>，乘以<strong>分龄 / 分家庭类型真实使用率</strong>与<strong>分项单位成本</strong>，扣除既有公办投入，得到纯新增财政成本，并分解出就业、女性劳动供给与人口回报。</p>
      </div>
    </div>

    <div class="coord-callout">
      <strong>为什么之前的口径不对：</strong>① 792 万只是<strong>一年出生</strong>，公托服务的是 0–12 岁<strong>存量人群</strong>（2026 年 1.66 亿）；② 并不是每个家庭、每个年龄段都需要公托：0–2 岁由家庭照护结构决定真实入托率约 30%，3–5 岁主要是免费化与<strong>部分家庭</strong>延时托管，6–12 岁课后/寒暑假需求随年龄递减；③ 3–5 岁已有约 0.8 万元/年公办投入，不能重复计算。<br>按此精细化口径，<strong>中性满覆盖年化成本 6,565 亿元（0.47% GDP）</strong>，较此前 7,540 亿元粗算下修约 13%——主要因为 0–2 入托率从 45% 修正为 30.2%，6–12 岁按年龄梯度而非统一 60%。
    </div>

    <div class="factor-grid" style="grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));">
      <div class="factor-item" style="border-left:4px solid #C81D25;">
        <h4>① 中性满覆盖年化：6,565 亿元</h4>
        <p><strong>占 GDP 0.47%</strong>；面向 0–12 岁 1.66 亿存量，人均仅 <strong>3,960 元/年</strong>；0–2 / 3–5 / 6–12 分别 2,121 / 2,239 / 2,206 亿元。</p>
      </div>
      <div class="factor-item" style="border-left:4px solid #D97706;">
        <h4>② 分年达产峰值：2030 年 4,994 亿</h4>
        <p>2026 起步预算 <strong>1,970 亿元</strong>（0.14% GDP）→ 2030 达产峰值 <strong>4,994 亿元</strong>（0.30% GDP）→ 2050 随少子队列自然降至 <strong>3,236 亿元</strong>（0.11%）。</p>
      </div>
      <div class="factor-item" style="border-left:4px solid #1D5B9B;">
        <h4>③ 扣静态税收回收后：0.21% GDP</h4>
        <p>2030 年直接托育/课后岗位 <strong>350 万</strong>、带动女性新增就业 <strong>192 万</strong>、新增 GDP <strong>3,461 亿元</strong>；静态税收回收 1,593 亿元，净财政成本 <strong>3,402 亿元</strong>（0.21% GDP）。</p>
      </div>
      <div class="factor-item" style="border-left:4px solid #0F766E;">
        <h4>④ 单孩补贴 6.27 万 vs 终身税现 24.6 万</h4>
        <p>中性方案单孩 0–12 累计补贴 <strong>6.27 万元</strong>；按 3% 贴现的终身税收现值 <strong>24.6 万元</strong>，毛覆盖约 <strong>3.9×</strong>；政策托底情景 2026–2050 可多出生 <strong>2,792 万人</strong>。</p>
      </div>
    </div>

    {chart6_html}

    <h3 style="font-size:15px;margin:20px 0 4px;color:var(--text);">2026 年 0–12 岁分龄存量、真实使用率与财政成本（中性方案）</h3>
    <div class="table-scroll">
      <table class="data-table">
        <thead>
          <tr>
            <th>年龄段</th>
            <th>存量（万人）</th>
            <th>真实使用 / 参与率（中性）</th>
            <th>参与人数（万人）</th>
            <th>年财政成本（亿元）</th>
            <th>成本构成</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>0–2 岁（全日制公托）</td>
            <td>2,494</td>
            <td>30.6%（家庭结构基准 30.2%；0 岁 24.2% / 1 岁 30.2% / 2 岁 36.2%）</td>
            <td>763</td>
            <td><strong>2,121</strong></td>
            <td>2.78 万元/人/年 × 763 万</td>
          </tr>
          <tr>
            <td>3–5 岁（免费公幼 + 延时）</td>
            <td>2,875</td>
            <td>在园 90%；延时占在园 55%（占同龄 49.5%）</td>
            <td>在园 2,588 / 延时 1,423</td>
            <td><strong>2,239</strong></td>
            <td>免费化 0.70 万 × 2,588 万 + 延时 0.30 万 × 1,423 万</td>
          </tr>
          <tr>
            <td>6–12 岁（课后 + 寒暑假）</td>
            <td>11,208</td>
            <td>课后 51.1% / 寒暑假 35.6%（随年龄递减）</td>
            <td>课后 5,723 / 假期 3,987</td>
            <td><strong>2,206</strong></td>
            <td>0.26 万 × 5,723 万 + 0.18 万 × 3,987 万</td>
          </tr>
          <tr class="curr-row">
            <td>0–12 岁合计</td>
            <td>16,577</td>
            <td>按真实需求，不是全员全覆盖</td>
            <td>—</td>
            <td><strong>6,565</strong></td>
            <td>折合全部 0–12 岁人均 <strong>3,960 元/年</strong></td>
          </tr>
        </tbody>
      </table>
    </div>

    <h3 style="font-size:15px;margin:20px 0 4px;color:var(--text);">0–2 岁家庭照护结构分段：为什么中性入托率只有 30.2%</h3>
    <div class="table-scroll">
      <table class="data-table">
        <thead>
          <tr><th>家庭类型</th><th>占 0–2 岁家庭</th><th>中性入托率</th><th>对总入托率贡献</th></tr>
        </thead>
        <tbody>
          {seg_rows}
          <tr class="curr-row"><td>合计</td><td>100%</td><td><strong>30.2%</strong></td><td><strong>30.2%</strong></td></tr>
        </tbody>
      </table>
    </div>
    <p style="font-size:11.8px;color:var(--muted);margin-top:6px;">“双职工·有祖辈部分帮带”只按补充/半日托计入 28%，“单职工/全职父母”仅 8%，“农村留守及其他”仅 10%；只有无祖辈全天照护的双职工才达到 75%。三档情景对该结构分别乘 0.70 / 1.00 / 1.35 的意愿系数。<br><strong>6–12 岁单岁参与率（课后 / 寒暑假）：</strong>6 岁 65% / 50%、7 岁 63% / 48%、8 岁 60% / 45%、9 岁 54% / 38%、10 岁 48% / 32%、11 岁 42% / 27%、12 岁 34% / 18%——高龄儿童可自主居家，参与率随年龄递减。</p>

    <h3 style="font-size:15px;margin:20px 0 4px;color:var(--text);">单位成本自下而上构建（2025 年不变价，万元/人/年）</h3>
    <div class="table-scroll">
      <table class="data-table">
        <thead>
          <tr><th>阶段</th><th>全口径成本构建</th><th>既有投入 / 沉没成本</th><th>财政新增口径</th></tr>
        </thead>
        <tbody>
          <tr>
            <td>0–2 岁全日制公托</td>
            <td><strong>2.78</strong>：人员 2.04（师生比 1:4.5，全口径 9.2 万）+ 餐食 0.30 + 耗材 0.10 + 场地 0.20 + 管理 0.14</td>
            <td>现有公办供给 &lt;2%，忽略</td>
            <td><strong>2.78 万/参与儿童</strong></td>
          </tr>
          <tr>
            <td>3–5 岁免费公幼 + 延时</td>
            <td><strong>1.50</strong>：人员 1.09（师生比 1:9）+ 餐食 0.18 + 耗材 0.10 + 场地 0.10 + 管理 0.03</td>
            <td>既有财政 0.80 + 家长缴费 0.60 + 运行缺口 0.10</td>
            <td><strong>0.70 万免费化 + 0.30 万延时</strong>（延时仅 55% 在园儿童参与，均在园儿童平均 0.865 万）</td>
          </tr>
          <tr>
            <td>6–12 岁课后 + 寒暑假</td>
            <td><strong>0.26 + 0.18</strong>：课后 3 小时/天（1:18）+ 寒暑假 10 周（1:15），仅增量运营</td>
            <td>校舍、在编教师已沉没，无新增专项投入</td>
            <td><strong>0.26 万 × 课后参与 + 0.18 万 × 假期参与</strong></td>
          </tr>
        </tbody>
      </table>
    </div>
    <p style="font-size:11.8px;color:var(--muted);margin-top:6px;">全国均值已按城乡加权；一二线城市约 ×1.5–1.8，县域/农村约 ×0.7–0.8。师资成本含五险一金，0–2 岁师生比按托育机构标准 1:4.5（含保育员、育婴师与后勤支持）。</p>

    <h3 style="font-size:15px;margin:20px 0 4px;color:var(--text);">2026 年满覆盖年化成本：三档情景对照</h3>
    <div class="table-scroll">
      <table class="data-table">
        <thead>
          <tr>
            <th>情景</th>
            <th>0–2 入托率</th>
            <th>3–5 在园 / 延时</th>
            <th>6–12 课后 / 假期</th>
            <th>参与人数（0–2 / 延时 / 课后，万）</th>
            <th>年化成本（亿元）</th>
            <th>% GDP</th>
            <th>对应岗位（万）</th>
            <th>扣税收回收净成本（亿元）</th>
          </tr>
        </thead>
        <tbody>
          {scen_rows}
        </tbody>
      </table>
    </div>
    <p style="font-size:11.8px;color:var(--muted);margin-top:6px;">旧口径 7,540 亿元位于中性（6,565）与高覆盖（8,146）之间；若按 0–12 岁全员满负荷、不计使用率粗算，毛成本约 1.6 万亿元/年，约是精细化中性口径的 2.5 倍。</p>

    <h3 style="font-size:15px;margin:20px 0 4px;color:var(--text);">中性方案分年预算（2026–2030 达产，随后随队列收缩自动下降）</h3>
    <div class="table-scroll">
      <table class="data-table">
        <thead>
          <tr>
            <th>年份</th>
            <th>0–12 存量（万）</th>
            <th>目标年化（亿元）</th>
            <th>达产率</th>
            <th>当年预算（亿元）</th>
            <th>预算 % GDP</th>
            <th>托育岗位（万）</th>
            <th>女性新增就业（万）</th>
            <th>静态税收回收（亿元）</th>
            <th>净财政成本（亿元）</th>
          </tr>
        </thead>
        <tbody>
          {key_rows}
        </tbody>
      </table>
    </div>
    <p style="font-size:11.8px;color:var(--muted);margin-top:6px;">达产节奏假设：2026 年 30% → 2027 年 50% → 2028 年 70% → 2029 年 85% → 2030 年 100%。2026–2050 累计预算 <strong>9.28 万亿元</strong>，扣除静态税收回收后 <strong>6.34 万亿元</strong>；预算占 GDP 比重在 2030 年见顶 0.30%，2050 年降至 0.11%。</p>

    <div class="factor-grid" style="margin-top:16px;">
      <div class="factor-item" style="border-left:4px solid #0F766E;">
        <h4 style="color:#0F766E;">① 就业与女性劳动供给（“以工代赈”式乘数）</h4>
        <p>2030 年托育/课后直接岗位 <strong>350 万</strong>（2026 满覆盖 464 万），可吸纳少子化冗余幼师；带动 <strong>192 万</strong>母亲新增就业，新增 GDP <strong>3,461 亿元</strong>，静态税收回收 1,593 亿元。</p>
      </div>
      <div class="factor-item" style="border-left:4px solid #1D5B9B;">
        <h4 style="color:#1D5B9B;">② 财政可持续：先升后降，不滚雪球</h4>
        <p>年度预算 2026 年 1,970 亿 → 2030 峰值 <strong>4,994 亿（0.30% GDP）</strong> → 2050 年 <strong>3,236 亿（0.11% GDP）</strong>。峰值仍远低于北欧/法国 2.5%–3.5% GDP 的家庭公共支出，且 2030 年后队列收缩会自动减负。</p>
      </div>
      <div class="factor-item" style="border-left:4px solid #7C3AED;">
        <h4 style="color:#6D28D9;">③ 人口与资产回报：多留住 2,792 万新生儿</h4>
        <p>若同步推进婚嫁/居住/职场改革，使 TFR 从主航道 0.82 回到政策托底 1.05，2026–2050 累计多出生 <strong>2,792 万</strong>，边际公托成本仅 <strong>5.1 万元/人</strong>；对应 2100 年多留住约 8,200 万人、中位年龄低约 5 岁、破 10 亿推迟 3 年。</p>
      </div>
    </div>

    <h3 style="font-size:15px;margin:20px 0 4px;color:var(--text);">收益怎么测算：乘数法 + 女性劳动供给 + 终身财政账，以及占财政支出的比例</h3>
    <p style="font-size:12.2px;color:var(--sub);margin-bottom:6px;">按 2025 年全国一般公共预算支出约 <strong>30 万亿元</strong>（四本账全口径约 50 万亿元）静态口径：中性满覆盖 6,565 亿元占一般公共预算支出 <strong>2.19%</strong>；2030 年达产峰值 4,994 亿占 <strong>1.67%</strong>；即使按“小一万亿”上限 1 万亿元，也仅占 <strong>3.33%</strong>（占 GDP 0.74%），远低于北欧/法国 2.5%–3.5% GDP 的家庭公共支出。现有 3,600 元/年现金育儿补贴约 900–1,000 亿元（占财政约 0.3%），公托中性方案约为其 6–7 倍，但仍在财政可承受区间。</p>
    <div class="table-scroll">
      <table class="data-table">
        <thead>
          <tr>
            <th>投入情景</th>
            <th>年投入<br>（亿元）</th>
            <th>占当年 GDP</th>
            <th>占一般公共<br>预算支出</th>
            <th>托育/课后<br>岗位（万）</th>
            <th>女性新增<br>就业（万）</th>
            <th>年度 GDP 带动（亿元）<br><span style="font-size:10px;font-weight:500;">基准 / 乘数 1.1–1.5 区间</span></th>
            <th>静态税收回收（亿元）<br><span style="font-size:10px;font-weight:500;">基准 / 区间</span></th>
            <th>净财政成本（亿元）<br><span style="font-size:10px;font-weight:500;">基准 / 区间</span></th>
            <th>净成本占<br>财政支出</th>
          </tr>
        </thead>
        <tbody>
          {benefit_rows}
        </tbody>
      </table>
    </div>
    <p style="font-size:11.8px;color:var(--muted);margin-top:8px;"><strong>测算公式：</strong>① 短期需求侧乘数：ΔGDP = k × ΔG（k 取 1.1–1.5，基准 1.3），税收回收 = ΔGDP × 16%；② 中期供给侧：新增母亲就业 × 18 万元/人 GDP，再 × 16% 税负；③ 年度 GDP 带动为需求侧+供给侧合计，两口径存在部分重叠，仅用于量级参照，不等同于长期净福利；④ 长期终身账：单孩 0–12 累计补贴 6.27 万元，vs 终身税收现值 24.6 万元（3% 贴现、75% 就业率、16% 税负），毛覆盖 <strong>3.9×</strong>；政策托底多出生 2,792 万人，边际公托成本 5.1 万元/人，边际覆盖约 <strong>4.8×</strong>。</p>

    <div class="coord-callout warn" style="margin-top:14px;">
      <strong>现实边界与口径提示：</strong>① 公托是“正向循环”的<strong>必要财政底座，但不是充分条件</strong>——台湾（准公托约 2,860 元/月）与韩国的高覆盖托育表明，仅解决“有人看”不足以单独把 TFR 拉回 1.05，必须同步缓解超长工时、教育内卷、婚嫁/住房成本与职场生育惩罚；② 本模型为<strong>2025 年不变价、全国均值、静态税收回收</strong>，未计二次乘数，也未扣除未来教育/医疗/养老等其他公共服务成本；③ 单孩终身税收覆盖为毛口径，用于判断量级而非精算财政净收益；④ 乘数法测的是短期需求侧，若产能过剩、地方财政紧张或仅替代家庭原有私人托育支出，实际乘数可能低于 1.1–1.5 区间。参数与逐年代码见 <code>scripts/model_childcare.py</code>，可自行调整重算。
    </div>
  </section>
"""


CC = mc.build_payload()
CC_HTML = build_childcare_section(CC)

html_out = HTML_TEMPLATE.replace("__JSON_BLOB__", json_blob).replace("__CHILDCARE_SECTION__", CC_HTML)
html_path = os.path.join(DOCS_DIR, "index.html")
with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_out)

print("Built interactive HTML:", html_path, "size:", len(html_out), "bytes")
