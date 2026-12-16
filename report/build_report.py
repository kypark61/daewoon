#!/usr/bin/env python3
"""15P 유료 리포트 샘플 생성기 — 사주 웹앱 엔진(SAJU) 결과로 HTML을 만들고 A4 PDF로 인쇄한다.

실행:
    python3 report/build_report.py

- 원국·오행·십신·월운·길일은 모두 src/engine.js 계산 결과를 그대로 쓴다.
- 해석 문장은 샘플 인물(1990-06-24 정오, 경금 일간) 기준으로 작성되어 있다.
- 결과물: sample-15p-report.pdf, report/report.html
"""
import datetime
import json
import math
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent          # 저장소 루트
# 원래 작업 환경(/workspace/challenge-30days/saju-webapp)이면 WORK=/workspace,
# 다른 곳에 클론한 저장소면 WORK=ROOT 로 동작한다.
WORK = pathlib.Path(os.environ.get("SAJU_WORK", str(ROOT.parent.parent)))
if not (WORK / ".apt").exists() and not (WORK / ".pw").exists():
    WORK = ROOT
BUILD = pathlib.Path(os.environ.get("SAJU_BUILD", str(WORK / ".apt")))
PDF_OUT = ROOT / "sample-15p-report.pdf"
HTML_OUT = ROOT / "report" / "report.html"
PREVIEW = ROOT / "preview"


def _chrome_exe():
    """작업 환경의 크로미움(있으면). 없으면 Playwright 기본 브라우저를 쓴다."""
    p = WORK / ".pw/chromium_headless_shell-1259/chrome-headless-shell-linux64/chrome-headless-shell"
    return str(p) if p.exists() else None


def _launch(p):
    exe = _chrome_exe()
    return p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()


def _setup_env():
    sysroot = WORK / ".sysroot"
    if (sysroot / "usr/lib/x86_64-linux-gnu").exists():
        os.environ.setdefault("LD_LIBRARY_PATH",
                              f"{sysroot}/usr/lib/x86_64-linux-gnu:{sysroot}/lib/x86_64-linux-gnu")
    if (BUILD / "fonts.conf").exists():
        os.environ.setdefault("FONTCONFIG_FILE", str(BUILD / "fonts.conf"))
    if (WORK / ".pw").exists():
        os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(WORK / ".pw"))

INPUT = {"year": 1990, "month": 6, "day": 24, "hour": 12, "minute": 0,
         "unknownTime": False, "gender": "m", "name": "벤"}

EL = ["목", "화", "토", "금", "수"]
EL_H = {"목": "木", "화": "火", "토": "土", "금": "金", "수": "水"}
EL_C = {"목": "#5F7F6A", "화": "#A8544A", "토": "#B08A4F", "금": "#9A9C97", "수": "#4C6472"}
STEM_KR = {"甲": "갑목", "乙": "을목", "丙": "병화", "丁": "정화", "戊": "무토",
           "己": "기토", "庚": "경금", "辛": "신금", "壬": "임수", "癸": "계수"}
BR_KR = {"子": "자수", "丑": "축토", "寅": "인목", "卯": "묘목", "辰": "진토", "巳": "사화",
         "午": "오화", "未": "미토", "申": "신금", "酉": "유금", "戌": "술토", "亥": "해수"}
JIJANGAN = {"子": ["癸"], "丑": ["癸", "辛", "己"], "寅": ["戊", "丙", "甲"], "卯": ["甲", "乙"],
            "辰": ["乙", "癸", "戊"], "巳": ["戊", "庚", "丙"], "午": ["丙", "己", "丁"],
            "未": ["丁", "乙", "己"], "申": ["戊", "壬", "庚"], "酉": ["庚", "辛"],
            "戌": ["辛", "丁", "戊"], "亥": ["戊", "甲", "壬"]}
UNSEONG = {"子": "사", "丑": "묘", "寅": "절", "卯": "태", "辰": "양", "巳": "장생",
           "午": "목욕", "未": "관대", "申": "건록", "酉": "제왕", "戌": "쇠", "亥": "병"}
WD = ["월", "화", "수", "목", "금", "토", "일"]
GRP = {"비견": "비겁", "겁재": "비겁", "식신": "식상", "상관": "식상", "편재": "재성", "정재": "재성",
       "편관": "관성", "정관": "관성", "편인": "인성", "정인": "인성"}
GRP_C = {"비겁": "#8C7440", "식상": "#5F7F6A", "재성": "#B08A4F", "관성": "#A8544A", "인성": "#4C6472"}


# ────────────────────────────── 엔진 호출 ──────────────────────────────
def engine_data():
    BUILD.mkdir(parents=True, exist_ok=True)
    harness = BUILD / "harness.html"
    src = ROOT / "src"
    harness.write_text(
        '<!doctype html><meta charset="utf-8">'
        f'<script src="file://{src}/jeolgi.js"></script>'
        f'<script src="file://{src}/data.js"></script>'
        f'<script src="file://{src}/engine.js"></script>', encoding="utf-8")
    _setup_env()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = _launch(p)
        pg = b.new_page()
        pg.goto("file://" + str(harness))
        pg.wait_for_timeout(200)
        data = pg.evaluate("""(input) => {
            const r = SAJU.compute(input), i = SAJU.interpret(r);
            const days = [];
            for (let m = 1; m <= 12; m++) {
              const last = new Date(Date.UTC(2027, m, 0)).getUTCDate();
              for (let d = 1; d <= last; d++) {
                const dd = SAJU.compute({year:2027, month:m, day:d, hour:12, minute:0, unknownTime:false, gender:'m', name:''});
                const s = dd.pillars.day.stem, br = dd.pillars.day.branch;
                days.push({m, d, sIdx: dd.idx.day.s, bIdx: dd.idx.day.b,
                  sHan: s.h, bHan: br.h, sK: s.k, bK: br.k, sEl: s.el, bEl: br.el,
                  sTG: SAJU.tenGod(r.dayStemIdx, dd.idx.day.s),
                  bTG: SAJU.tenGod(r.dayStemIdx, SAJU.STEMS.findIndex(x => x.h === br.hidden))});
              }
            }
            return {result: r, interp: i, days: days, selfTest: SAJU.selfTest()};
        }""", INPUT)
        b.close()
    return data


# ────────────────────────────── 길일 계산 ──────────────────────────────
def score_days(data):
    months = data["result"]["months"]
    TG_GAN = {"재성": 12, "식상": 8, "관성": 4, "인성": -2, "비겁": -9}
    KI = {c: i for i, c in enumerate("자축인묘진사오미신유술해")}
    CLASH = {0: 6, 6: 0, 1: 7, 7: 1, 2: 8, 8: 2, 3: 9, 9: 3, 4: 10, 10: 4, 5: 11, 11: 5}
    HAP = {0: 1, 1: 0, 2: 11, 11: 2, 3: 10, 10: 3, 4: 9, 9: 4, 5: 8, 8: 5, 6: 7, 7: 6}
    HAP_SHIN = {"사": 7, "자": 5, "진": 5}
    CLASH_SHIN = {"인": -12}
    HAE_SHIN = {"해": -4}
    O_CLASH = {"자": -6}
    O_HAP = {"미": 4, "인": 3, "술": 3}
    YEAR_CLASH = {"축": -6}

    bym = {}
    for d in data["days"]:
        mth = months[d["m"] - 1]
        mb = mth["branchIdx"]
        s = 44 + (mth["score"] - 58) * 0.9 + TG_GAN[GRP[d["sTG"]]] + TG_GAN[GRP[d["bTG"]]] * 0.6
        s += HAP_SHIN.get(d["bK"], 0) + CLASH_SHIN.get(d["bK"], 0) + HAE_SHIN.get(d["bK"], 0)
        s += O_CLASH.get(d["bK"], 0) + O_HAP.get(d["bK"], 0) + YEAR_CLASH.get(d["bK"], 0)
        db = KI[d["bK"]]
        if CLASH[mb] == db:
            s -= 7
        elif HAP[mb] == db:
            s += 5
        elif mb == db:
            s += 2
        d["score"] = round(s)
        bym.setdefault(d["m"], []).append(d)

    out = {}
    for m in range(1, 13):
        rows = sorted(bym[m], key=lambda x: (-x["score"], x["d"]))
        out[m] = {"good": rows[:3], "bad": sorted(bym[m], key=lambda x: (x["score"], x["d"]))[:3]}
    return out


# ────────────────────────────── SVG ──────────────────────────────
def radar_svg(result):
    pct = result["elementPercent"]
    cx, cy, R = 118, 110, 78
    out = ['<svg viewBox="0 0 236 220" class="radar">']
    for r in (0.25, 0.5, 0.75, 1.0):
        pts = []
        for i in range(5):
            a = math.radians(-90 + i * 72)
            pts.append(f"{cx + R * r * math.cos(a):.1f},{cy + R * r * math.sin(a):.1f}")
        op = 0.20 if r == 1.0 else 0.10
        out.append(f'<polygon points="{" ".join(pts)}" fill="none" stroke="rgba(20,22,26,{op})" stroke-width="0.6"/>')
    for i in range(5):
        a = math.radians(-90 + i * 72)
        out.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + R * math.cos(a):.1f}" y2="{cy + R * math.sin(a):.1f}" '
                   f'stroke="rgba(20,22,26,0.10)" stroke-width="0.6"/>')
    pts = []
    for i, e in enumerate(EL):
        a = math.radians(-90 + i * 72)
        v = max(pct[e], 1.2) / 100 * R
        pts.append(f"{cx + v * math.cos(a):.2f},{cy + v * math.sin(a):.2f}")
    out.append(f'<polygon points="{" ".join(pts)}" fill="rgba(200,169,106,0.22)" stroke="#8C7440" '
               f'stroke-width="1.2" stroke-linejoin="round"/>')
    for i, e in enumerate(EL):
        a = math.radians(-90 + i * 72)
        v = max(pct[e], 1.2) / 100 * R
        x, y = cx + v * math.cos(a), cy + v * math.sin(a)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{EL_C[e]}"/>')
    for i, e in enumerate(EL):
        a = math.radians(-90 + i * 72)
        lx, ly = cx + (R + 26) * math.cos(a), cy + (R + 26) * math.sin(a)
        out.append(f'<text x="{lx:.1f}" y="{ly + 2:.1f}" text-anchor="middle" class="rd-l">{EL_H[e]}</text>')
        out.append(f'<text x="{lx:.1f}" y="{ly + 15:.1f}" text-anchor="middle" class="rd-v">{pct[e]:.1f}%</text>')
    out.append("</svg>")
    return "".join(out)


def gauge_svg(score):
    cx, cy, R = 62, 62, 48
    circ = 2 * math.pi * R
    dash = circ * min(score, 100) / 100
    return ('<svg viewBox="0 0 124 124" class="gauge">'
            '<defs><linearGradient id="gg" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0" stop-color="#8C7440"/><stop offset="1" stop-color="#E0C99B"/></linearGradient></defs>'
            f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="rgba(255,255,255,.10)" stroke-width="2"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="url(#gg)" stroke-width="3.6" stroke-linecap="round" '
            f'stroke-dasharray="{dash:.1f} {circ:.1f}" transform="rotate(-90 {cx} {cy})"/></svg>')


# ────────────────────────────── HTML ──────────────────────────────
def ph(no, part, title):
    return (f'<header class="ph"><div class="ph-l"><span class="ph-part">{part}</span>'
            f'<span class="ph-title">{title}</span></div><div class="ph-r"><span class="ph-no">{no:02d}</span></div></header>')


def pf(no):
    return (f'<footer class="pf"><span class="pf-l">2027 정미년 재물운 리포트 · 私人 財物運 報告書</span>'
            f'<span class="pf-r">벤 · 1990.06.24 · {no:02d} / 15</span></footer>')


COMMENTS = {
    1: "상관과 정인의 달. 팔 것을 정리하고 문서로 남기는 데 시간을 쓸 때 성과가 납니다. 조급한 출시는 금물.",
    2: "재성이 처음 열리는 달 — 첫 입금이 나오는 자리. 인(寅)이 일지 신(申)과 충하니 계약 조건을 세 번 읽으세요.",
    3: "정재가 드는 달. 크지 않지만 꾸준한 현금이 들어옵니다. 이 달의 단가를 4월까지 끌고 가세요.",
    4: "편재와 편인의 달. 큰돈의 그림자가 보이지만 검증이 비어 있습니다. 벌리기 전에 계산서부터.",
    5: "사(巳)가 일지 신(申)과 합해 금을 이룹니다. 협상·계약이 성사되기 좋은 달. 상반기의 정점.",
    6: "편관과 정관이 겹칩니다. 압박이 세고 일이 몰립니다. 확장 대신 마무리, 새 일보다 기존 일의 완성.",
    7: "세운과 같은 정미(丁未)가 다시 오는 달. 세운의 성격이 농축되어 문서·계약이 몰립니다. 무리한 서명은 피하세요.",
    8: "편인과 비견. 머리가 복잡해지고 손이 분산됩니다. 혼자 다 하지 말고 하나만 남기세요.",
    9: "정인과 겁재. 지인과의 거래에서 몫이 흐려지기 쉬운 달. 정산을 문서로 남기세요.",
    10: "올해 가장 낮은 달. 비견과 편인이 겹쳐 지출과 소모가 큽니다. 결제를 미루고 몸을 먼저 챙기세요.",
    11: "겁재와 식신. 회복이 시작됩니다. 만들어 둔 결과물을 다시 꺼내 다듬기 좋습니다.",
    12: "식신과 상관이 함께 오는 달. 판매·홍보가 가장 잘 붙습니다. 내년 계약을 이 달에 준비하세요.",
}
CELL_STRAT = {
    1: "정리·문서", 2: "첫 입금", 3: "고정 수입", 4: "검증", 5: "계약 성사", 6: "마무리",
    7: "문서·서명", 8: "하나만", 9: "정산", 10: "동결·휴식", 11: "재정비", 12: "판매 총력",
}


def build_html(data):
    r, itp = data["result"], data["interp"]
    days = score_days(data)
    P, counts, pct = r["pillars"], r["counts"], r["elementPercent"]
    groups, tg, y27 = r["groups"], r["tenGods"], r["year2027"]
    score, months, tot = r["score"], r["months"], r["total"]
    day_stem = P["day"]["stem"]["h"]

    # ── 원국 카드
    def pillar_card(key, label, sub):
        p, g = P[key], tg[key]
        s, b = p["stem"], p["branch"]
        sTG = (g["gan"] or "일간") if g else "일간"
        return f"""<div class="pc{' is-day' if key == 'day' else ''}">
  <div class="pc-pos">{label}<em>{sub}</em></div>
  <div class="pc-tg">{sTG}</div>
  <div class="pc-glyph" style="color:{EL_C[s['el']]}">{s['h']}</div>
  <div class="pc-kr">{STEM_KR[s['h']]}<em>{EL_H[s['el']]}</em></div>
  <div class="pc-rule"></div>
  <div class="pc-glyph" style="color:{EL_C[b['el']]}">{b['h']}</div>
  <div class="pc-kr">{BR_KR[b['h']]}<em>{EL_H[b['el']]}</em></div>
  <div class="pc-tg2">{g['zhi']}</div>
  <div class="pc-meta"><span>{UNSEONG[b['h']]} · {b['animal']}</span><span>지장간 {'·'.join(JIJANGAN[b['h']])}</span></div>
</div>"""
    pillars_html = "".join(pillar_card(k, l, s) for k, l, s in
                           [("hour", "시주", "時柱"), ("day", "일주", "日柱"),
                            ("month", "월주", "月柱"), ("year", "년주", "年柱")])

    el_bars = "".join(f"""<div class="elb">
  <div class="elb-n"><i style="background:{EL_C[e]}"></i><b>{EL_H[e]}</b>{e}</div>
  <div class="elb-track"><i style="width:{max(pct[e], 1)}%;background:{EL_C[e]}"></i></div>
  <div class="elb-v">{counts[e]}자 · {pct[e]:.1f}%</div>
</div>""" for e in EL)

    # ── 월별
    def row(m, i):
        lvl = "상승" if m["score"] >= 72 else ("균형" if m["score"] >= 62 else "조정")
        return f"""<div class="mrow big">
  <div class="mrow-m"><b>{m['name']}</b><span>{m['stem']['h']}{m['branch']['h']}</span></div>
  <div class="mrow-tg"><span>{m['ganTG']}</span><span class="dim">/</span><span>{m['zhiTG']}</span></div>
  <div class="mrow-bar"><i style="width:{m['score']}%"></i></div>
  <div class="mrow-s">{m['score']}</div>
  <p class="mc">{COMMENTS[i]}</p>
</div>"""

    half1 = "".join(row(m, i + 1) for i, m in enumerate(months[:6]))
    half2 = "".join(row(m, i + 7) for i, m in enumerate(months[6:]))

    cells = "".join(f"""<div class="cell {'hi' if m['score'] >= 72 else ('lo' if m['score'] < 62 else '')}">
  <div class="cell-top"><b>{m['name']}</b><span>{m['stem']['h']}{m['branch']['h']}</span></div>
  <div class="cell-score">{m['score']}</div>
  <div class="cell-bar"><i style="width:{m['score']}%"></i></div>
  <div class="cell-tg">{m['ganTG']} · {m['zhiTG']}</div>
  <div class="cell-s">{CELL_STRAT[i + 1]}</div>
</div>""" for i, m in enumerate(months))

    # ── 길일 표
    rows_days = ""
    for m in range(1, 13):
        g = "".join(f'<span class="d good"><b>{x["d"]}</b><em>{WD[datetime.date(2027, m, x["d"]).weekday()]}</em>'
                    f'<i>{x["sK"]}{x["bK"]}</i></span>' for x in days[m]["good"])
        b = "".join(f'<span class="d bad"><b>{x["d"]}</b><em>{WD[datetime.date(2027, m, x["d"]).weekday()]}</em>'
                    f'<i>{x["sK"]}{x["bK"]}</i></span>' for x in days[m]["bad"])
        rows_days += f'<tr><th>{m}월</th><td><div class="dcell">{g}</div></td><td><div class="dcell">{b}</div></td></tr>'

    # ── 12개월 스파크라인
    lo, hi = min(m["score"] for m in months), max(m["score"] for m in months)
    spark = ""
    for m in months:
        h = 30 + (m["score"] - lo) / max(hi - lo, 1) * 70
        cls = "hi" if m["score"] >= 72 else ("lo" if m["score"] < 62 else "")
        spark += f'<div class="sb {cls}"><i style="height:{h:.0f}%"></i></div>'
    spark_lab = "".join(f'<span>{i + 1}</span>' for i in range(12))

    notes = "".join(f"""<div class="note" style="border-left-color:{EL_C[e]}">
  <div class="note-t">{t}</div><p>{b}</p></div>""" for e, t, b in [
        ("화", "火 37.5% — 열정이 지출을 앞선다",
         "추진력이 좋지만 결제가 먼저 나갑니다. 벌기 전에 쓰는 구조라 큰 지출은 하루를 두고 결정해야 합니다."),
        ("토", "土 0% — 남기는 그릇이 비어 있다",
         "토는 번 것을 쌓고 다지는 자리입니다. 자동이체·고정 저축처럼 <b>의지 없이도 남는 장치</b>가 필요합니다."),
        ("목", "木 0% · 水 25% — 계획 없이 흐르는 물",
         "시작(木)이 없어 벌이는 사람이 아니라 흐름을 타는 사람입니다. 정보는 충분하니 첫 단추만 남이 채워 주면 됩니다."),
    ])

    el_table = "".join(f"""<tr>
  <td>{EL_H[e]} {e}</td><td>{counts[e]}자</td><td>{role}</td><td>{state}</td><td class="pill">{fix}</td></tr>""" for e, role, state, fix in [
        ("목", "시작 · 기획", "비어 있음", "새 일은 하루 안에 착수해 첫 단추를 대신 채운다"),
        ("화", "추진 · 표현", "강함", "지출은 하루 두고, 말은 한 번 더 다듬는다"),
        ("토", "축적 · 유지", "비어 있음", "자동이체·기록·도자기 — 매일 채우는 장치"),
        ("금", "결단 · 기준", "강함", "기준은 세우되 사람은 살린다"),
        ("수", "정보 · 흐름", "보통", "아는 것을 팔 수 있는 형태로 만든다"),
    ])

    CSS = (ROOT / "report" / "report.css").read_text(encoding="utf-8")
    keywords = "".join(f'<span class="chip">{k}</span>' for k in itp["keywords"])

    html = f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><title>2027 정미년 재물운 리포트 · 벤</title>
<style>{CSS}</style></head>
<body>

<!-- 01 표지 -->
<section class="page dark cover">
  <div class="cover-frame"></div>
  <div class="cover-wm">未</div>
  <div class="cover-top">
    <div class="brand"><span class="seal">丁未</span><span class="brand-t">財物運 報告書</span></div>
    <div class="cover-top-r">2027 FORTUNE REPORT</div>
  </div>
  <div class="cover-mid">
    <div class="kicker light">2027 정미년 · 재물운 정밀 리포트</div>
    <h1 class="cover-title">규칙 안에서<br><span class="gold">크게 버는 해</span></h1>
    <div class="cover-rule"></div>
    <p class="cover-sub">경금(庚金) 일간 · 정관격(正官格) · 정미년 丁未<br>사주 여덟 자와 2027년의 기운으로 읽은 재물의 흐름</p>
    <div class="cover-pillars">
      {"".join(f'<div class="cp"><span>{lbl}</span><b>{P[k]["stem"]["h"]}</b><b>{P[k]["branch"]["h"]}</b><em>{STEM_KR[P[k]["stem"]["h"]][0]}·{BR_KR[P[k]["branch"]["h"]][0]}</em></div>' for k, lbl in [("hour", "시"), ("day", "일"), ("month", "월"), ("year", "년")])}
    </div>
  </div>
  <div class="cover-q">
    <div><span>QUESTION 01</span><p>돈은 어디서<br>들어오는가</p></div>
    <div><span>QUESTION 02</span><p>언제 밀고<br>언제 접는가</p></div>
    <div><span>QUESTION 03</span><p>무엇을 채워야<br>남는가</p></div>
  </div>
  <div class="cover-bot">
    <div class="cb-l">
      <div class="cb-name">벤 <span>1990. 06. 24 (양력)</span></div>
      <div class="cb-line">음력 1990 윤5. 2 · 말띠 · 남 · 출생시간 미상(정오 12:00 오시 기준)</div>
    </div>
    <div class="cb-r">
      <div class="cb-score"><b>{score}</b><span>/ 100</span></div>
      <div class="cb-score-l">{itp['scoreLabel']} · 전 15페이지</div>
    </div>
  </div>
</section>

<!-- 02 목차 -->
<section class="page">
  {ph(2, "READING GUIDE", "이 리포트를 읽는 법")}
  <div class="body">
    <p class="lede">사주는 미래를 맞히는 표가 아니라 <b>지금 놓인 구조를 읽는 지도</b>입니다.
    2027 정미년에 이 사람의 여덟 자가 어떻게 반응하는지, 그 반응을 돈의 언어로 옮겼습니다.</p>

    <div class="grid2 guide">
      <div>
        <div class="sec-k">CONTENTS</div>
        <div class="chap"><span class="ch-n">Ⅰ</span><div class="ch-b"><b>원국과 구조</b>
          <p>사주 여덟 자 · 오행의 균형 · 일간 경금 · 정관격</p></div><span class="ch-p">03 — 06</span></div>
        <div class="chap"><span class="ch-n">Ⅱ</span><div class="ch-b"><b>2027년 총운</b>
          <p>정미년이 들어오는 자리 · 재물 지수 77의 구성</p></div><span class="ch-p">07</span></div>
        <div class="chap"><span class="ch-n">Ⅲ</span><div class="ch-b"><b>재물과 사업</b>
          <p>재성이 없는 사람이 돈을 남기는 법 · 직함으로 버는 부업 설계</p></div><span class="ch-p">08 — 09</span></div>
        <div class="chap"><span class="ch-n">Ⅳ</span><div class="ch-b"><b>월별 흐름</b>
          <p>상반기 · 하반기 · 12개월 한눈에 · 길일과 주의일</p></div><span class="ch-p">10 — 13</span></div>
        <div class="chap"><span class="ch-n">Ⅴ</span><div class="ch-b"><b>개운과 실행</b>
          <p>희용신 토(土) 활용법 · 30일 실행 체크리스트</p></div><span class="ch-p">14 — 15</span></div>
      </div>
      <div>
        <div class="sec-k">세 줄 결론</div>
        <div class="verdict">
          <div class="v-item"><span>01</span><p><b>2027년은 정관과 정인이 들어오는 해.</b>
            벌기보다 <b>자격과 계약</b>으로 단가를 올리는 쪽이 맞습니다.</p></div>
          <div class="v-item"><span>02</span><p><b>원국에 재성이 없습니다.</b> 돈은 손을 통과하지만 남는 자리가 비어 있습니다.
            통장 3분할과 자동이체가 성과를 만듭니다.</p></div>
          <div class="v-item"><span>03</span><p><b>2·3·5·12월 상승, 7~10월 조정.</b>
            조정 구간에는 확장을 멈추고 지출을 묶어야 합니다.</p></div>
        </div>
        <div class="sec-k mt">읽는 방법</div>
        <ul class="howto">
          <li><b>십신</b> — 일간 기준 관계. 재성=돈, 관성=규칙·직함, 식상=생산, 인성=공부, 비겁=경쟁.</li>
          <li><b>오행 색</b> — 木<i class="dot" style="background:#5F7F6A"></i> 火<i class="dot" style="background:#A8544A"></i> 土<i class="dot" style="background:#B08A4F"></i> 金<i class="dot" style="background:#9A9C97"></i> 水<i class="dot" style="background:#4C6472"></i></li>
          <li><b>점수</b> — 같은 기준의 상대 지표(48~95). 높낮이보다 <b>달 사이의 변화</b>를 보세요.</li>
        </ul>
      </div>
    </div>

    <div class="basis-row">
      <div><span>년주</span><p>입춘 절입 시각 기준<br>(설날 아님)</p></div>
      <div><span>월주</span><p>12절(節) 절입 시각<br>소한·입춘·경칩…대설</p></div>
      <div><span>일주</span><p>율리우스일 60갑자<br>조자시(23시 이후 다음 날)</p></div>
      <div><span>시주</span><p>12시진 · 오서둔(五鼠遁)<br>으로 시간 산출</p></div>
      <div><span>시간대</span><p>KST 고정<br>절입 시각은 천문 계산</p></div>
    </div>
    <div class="map">
      <div><span>01</span><b>돈은 어디서 들어오는가</b><p>재성이 없는 구조에서 돈이 지나가는 세 통로와, 새는 다섯 구멍을 찾습니다.</p><em>Ⅲ 재물과 사업 · P.08</em></div>
      <div><span>02</span><b>언제 밀고 언제 접는가</b><p>12개월의 점수와 길일·주의일로, 밀 구간과 접을 구간을 나눕니다.</p><em>Ⅳ 월별 흐름 · P.10</em></div>
      <div><span>03</span><b>무엇을 채워야 남는가</b><p>비어 있는 토(土)를 생활에서 채우는 처방과 30일 실행표입니다.</p><em>Ⅴ 개운과 실행 · P.14</em></div>
    </div>
    <div class="quote-band">명리(命理)는 바꿀 수 없는 것과 바꿀 수 있는 것을 나누는 일입니다.<br>
    태어난 여덟 자는 바꿀 수 없지만, 통장을 나누고 서명을 미루는 일은 오늘 바꿀 수 있습니다.</div>
    <p class="fine mt">명리 해석은 재미와 참고용 콘텐츠입니다. 투자·금전 결정의 근거로 쓰지 마세요.
    길일·주의일은 일진의 십신과 합충 관계로 산출한 참고일이며 택일(擇日)을 대신하지 않습니다.</p>
  </div>
  {pf(2)}
</section>

<!-- 03 원국 -->
<section class="page">
  {ph(3, "Ⅰ · 원국과 구조", "사주 원국")}
  <div class="body">
    <p class="lede">1990년 6월 24일 정오. 여덟 글자가 만든 구조를 먼저 폅니다.
    시간을 모르는 분은 정오(오시) 기준으로 세우고, 시주는 참고값으로 읽습니다.</p>
    <div class="pillar-wrap"><div class="pillars">{pillars_html}</div></div>

    <div class="grid2 infowrap">
      <div>
        <div class="sec-k">기본 정보</div>
        <table class="infot">
          <tr><th>이름 · 성별</th><td>벤 · 남 (1990. 6. 24 일요일)</td></tr>
          <tr><th>음력</th><td>1990년 윤5월 2일 · 말띠(경오년)</td></tr>
          <tr><th>출생시간</th><td>미상 → 정오 12:00(오시) 기준 산출</td></tr>
          <tr><th>일간</th><td><b>경금(庚金)</b> · 양금 · 벼려낸 칼</td></tr>
          <tr><th>월지 본기</th><td>오(午)의 정화(丁) → <b>정관격(正官格)</b></td></tr>
          <tr><th>희용신</th><td><b>토(土)</b> — 화를 설하고 금을 생하는 완충재</td></tr>
          <tr><th>2027 세운</th><td>정미(丁未) · 정관 / 정인</td></tr>
        </table>
      </div>
      <div>
        <div class="sec-k">한 줄 진단</div>
        <p class="diag">금(金)과 화(火)가 반씩, 물(水)이 나머지를 채웠습니다. <b>나무(木)와 흙(土)은 비어 있습니다.</b>
        벼려지는 힘은 강한데, 벼린 것을 담아 둘 그릇이 없습니다.</p>
        <div class="sec-k mt">신살 참고</div>
        <ul class="sinsal">
          <li><b>역마</b> 일지 신(申) — 제자리보다 움직이며 버는 자리. 이동·배송·외근·플랫폼.</li>
          <li><b>장성</b> 지지 오(午) 세 개 — 조직을 장악하는 힘. 직함과 책임이 값이 됩니다.</li>
          <li><b>천을귀인</b> 2027 미(未) — 경금의 귀인. 사람과 문서가 도와주는 해.</li>
        </ul>
        <div class="elmini">
          {"".join(f'<span><i style="background:{EL_C[e]}"></i>{EL_H[e]}<b>{counts[e]}</b></span>' for e in EL)}
        </div>
      </div>
    </div>

    <div class="layers">
      <div class="layer"><span>년주 · 환경</span><b>경오</b><p>비견과 정관. 규율 있는 환경에서 자랐고, 남에게 보이는 기준이 높습니다.</p></div>
      <div class="layer"><span>월주 · 일</span><b>임오</b><p>식신과 정관. 말과 결과물로 인정받는 자리. 직장·거래처가 곧 재산입니다.</p></div>
      <div class="layer"><span>일주 · 나</span><b>경신</b><p>건록. 남에게 기대지 않고 스스로 서는 힘. 혼자 끝내는 능력이 무기입니다.</p></div>
      <div class="layer"><span>시주 · 결과</span><b>임오</b><p>식신과 정관. 만든 것이 오래 남는 구조. 후반으로 갈수록 결과가 쌓입니다.</p></div>
    </div>
    <div class="callout"><div class="co-k">지지의 쏠림</div>
      <p>오(午)·오(午)·신(申)·오(午) — 네 지지 중 셋이 같은 방향. 몰아 쓰는 힘은 크지만 다른 신호를 놓치기 쉽습니다.
      2027 미(未)토가 처음으로 다른 방향을 열어 줍니다.</p></div>
  </div>
  {pf(3)}
</section>

<!-- 04 오행 -->
<section class="page">
  {ph(4, "Ⅰ · 원국과 구조", "오행의 균형")}
  <div class="body">
    <p class="lede">여덟 자를 오행으로 세면 <b>火 3 · 金 3 · 水 2 · 木 0 · 土 0</b>.
    두 축이 비어 있다는 사실이 이 사람의 재물 구조를 가장 크게 설명합니다.</p>
    <div class="grid2 radarwrap">
      <div class="radar-card">{radar_svg(r)}<div class="radar-note">천간 4자 + 지지 본기 4자 = {tot}자 기준</div></div>
      <div class="elbars">{el_bars}</div>
    </div>
    <div class="notes">{notes}</div>
    <table class="elt">
      <thead><tr><th>오행</th><th>자수</th><th>맡은 역할</th><th>상태</th><th>이 사람의 보완</th></tr></thead>
      <tbody>{el_table}</tbody>
    </table>
    <div class="callout">
      <div class="co-k">비어 있는 두 축</div>
      <p><b>木(시작)과 土(축적)가 0.</b> 이 사람이 돈을 못 버는 게 아니라, <b>시작을 미루고 남기지 못해</b> 성과가 사라집니다.
      2027 정미년의 미(未)토가 이 빈 자리를 채워 주는 해입니다 — 그래서 올해가 완만한 상승입니다.</p>
    </div>
  </div>
  {pf(4)}
</section>

<!-- 05 일간 -->
<section class="page">
  {ph(5, "Ⅰ · 원국과 구조", "일간 경금(庚金)")}
  <div class="body">
    <div class="stem-hero">
      <div class="stem-glyph" style="color:#8E9089">庚</div>
      <div class="stem-txt">
        <div class="sec-k">DAY MASTER</div>
        <h2>경금 <span>陽金 · 벼려낸 칼</span></h2>
        <p>{itp['stem']['desc']}</p>
        <p class="mt">일지가 <b>신(申)</b> — 경금이 제자리에서 힘을 쓰는 자리(건록)입니다.
        남에게 기대지 않고 <b>자기 손으로 기준을 세우는</b> 구조라, 일을 맡기면 끝까지 갑니다.
        대신 이 자리는 <b>혼자 서는 힘</b>이지 <b>함께 키우는 힘</b>은 아닙니다.</p>
      </div>
    </div>

    <div class="strength">
      <div class="sg"><span>일간을 돕는 힘</span><b>3</b><p>금 3 · 토 0<br>뿌리는 있으나 완충재가 없다</p></div>
      <div class="sg"><span>일간을 빼는 힘</span><b>5</b><p>화 3 · 수 2 · 목 0<br>벼리는 힘이 더 세다</p></div>
      <div class="sg"><span>판정</span><b>신약(身弱)</b><p>토로 금을 생하고 화를 설해야 균형이 잡힌다</p></div>
    </div>

    <div class="grid3 stem-cols">
      <div class="sc"><div class="sc-k">강점</div>
        <ul class="bul"><li>결단이 빠르고 결말을 냅니다</li><li>한번 정한 기준을 지킵니다 — 신용이 곧 자산</li><li>맡은 일을 조용히 끝내며 마감을 지킵니다</li></ul></div>
      <div class="sc"><div class="sc-k">주의</div>
        <ul class="bul"><li>말이 칼이 되어 사람을 베기 쉽습니다</li><li>완벽하지 않으면 꺼내지 못해 기회를 놓칩니다</li><li>끊는 데는 강하고, 키우는 데는 약합니다</li></ul></div>
      <div class="sc"><div class="sc-k">돈을 다루는 방식</div>
        <ul class="bul"><li>숫자·마감·정산에 강해 회계가 맞는 일에 유리합니다</li><li>감정적 설득보다 조건과 문서로 움직입니다</li><li>단가를 깎기보다 <b>일의 범위를 줄여</b> 맞추는 편이 남습니다</li></ul></div>
    </div>

    <div class="faces">
      <div class="face"><span>칼 · 決斷</span><b>끊는 사람</b><p>미루지 않고 결말을 냅니다. 정리·구조조정·손절에서 남보다 빠릅니다.</p></div>
      <div class="face"><span>거울 · 基準</span><b>재는 사람</b><p>품질과 마감의 기준이 분명합니다. 그 기준이 곧 단가가 됩니다.</p></div>
      <div class="face"><span>저울 · 公正</span><b>맞추는 사람</b><p>조건이 맞지 않으면 서명하지 않습니다. 계약·검수·감리에 강합니다.</p></div>
    </div>

    <table class="apt">
      <thead><tr><th>맞는 일</th><th>왜 맞는가</th><th>주의할 점</th></tr></thead>
      <tbody>
        <tr><td>계약·검수·품질관리</td><td>기준을 세우고 끝까지 지킵니다</td><td>기준이 앞서 사람을 잃기 쉬움</td></tr>
        <tr><td>회계·정산·세무</td><td>숫자와 마감에 강합니다</td><td>설득과 영업은 약한 편</td></tr>
        <tr><td>편집·교정·문서</td><td>디테일과 정확성이 무기입니다</td><td>완성도에 묶여 출시가 늦어짐</td></tr>
        <tr><td>외주·발주 관리</td><td>조건 협상과 관리에 강합니다</td><td>직접 만들려는 욕심을 줄일 것</td></tr>
        <tr><td>플랫폼 판매 운영</td><td>반복 판매 구조와 잘 맞습니다</td><td>재고형 상품은 피할 것</td></tr>
      </tbody>
    </table>

  </div>
  {pf(5)}
</section>

<!-- 06 격국 -->
<section class="page">
  {ph(6, "Ⅰ · 원국과 구조", "격국과 십신 구조")}
  <div class="body">
    <div class="grid2 geuk">
      <div class="geuk-card">
        <div class="sec-k">格局</div>
        <h2>정관격 <span>正官格</span></h2>
        <p>월지 오(午)의 본기 <b>정화(丁)</b>가 정관입니다. 정관이 <b>세 개</b>(년지·월지·시지) 병립하는
        강한 관성 구조입니다.</p>
        <p class="mt">정관격은 <b>자리</b>를 얻으면 강해지고, 자리를 잃으면 힘을 못 쓰는 사람입니다.
        직함·자격·계약이 곧 실력의 증거가 되고, 그 증거가 단가가 됩니다.</p>
      </div>
      <div>
        <div class="sec-k">십신 분포</div>
        <div class="grpbars">
          {"".join(f'<div class="gb"><span>{g}</span><div class="gb-t"><i style="width:{groups[g] / 6 * 100:.0f}%;background:{GRP_C[g]}"></i></div><b>{groups[g]}</b></div>' for g in ["관성", "식상", "비겁", "재성", "인성"])}
        </div>
        <table class="tgt">
          <tr><th>년간</th><td>{tg['year']['gan']}</td><th>년지</th><td>{tg['year']['zhi']}</td></tr>
          <tr><th>월간</th><td>{tg['month']['gan']}</td><th>월지</th><td>{tg['month']['zhi']}</td></tr>
          <tr><th>일간</th><td class="me">경금(일간)</td><th>일지</th><td>{tg['day']['zhi']}</td></tr>
          <tr><th>시간</th><td>{tg['hour']['gan']}</td><th>시지</th><td>{tg['hour']['zhi']}</td></tr>
        </table>
      </div>
    </div>

    <div class="three">
      <div class="th"><b>관성 3 — 규칙이 재산</b><p>계약서·자격증·직함·평판이 담보입니다. 조건을 정확히 읽고 서명하는 사람이 이기고, 서류를 미루는 사람이 손해를 봅니다.</p></div>
      <div class="th"><b>재성 0 — 돈은 통과한다</b><p>돈을 직접 쥐는 힘이 아니라 일을 통해 들어오는 구조입니다. 잡아 두는 장치가 없으면 아무리 벌어도 남지 않습니다.</p></div>
      <div class="th"><b>식상 2 — 결과물로 증명</b><p>임수(壬) 식신 두 개. 말과 결과물을 밖으로 꺼내는 힘이 있어, 만든 것을 반복 판매하는 방식과 잘 맞습니다.</p></div>
    </div>

    <div class="cond">
      <div class="cond-c win"><div class="ck">정관격이 이기는 조건</div>
        <ul>
          <li>단가·범위·마감을 문서로 먼저 정한다</li>
          <li>직함과 자격을 한 해에 하나씩 늘린다</li>
          <li>정산일을 계약서에 못 박는다</li>
        </ul></div>
      <div class="cond-c lose"><div class="ck">정관격이 지는 조건</div>
        <ul>
          <li>“이번만” 하고 조건 없이 일한다</li>
          <li>세금·서류를 미뤄 한꺼번에 낸다</li>
          <li>체면 때문에 값을 낮추거나 선물을 산다</li>
        </ul></div>
    </div>

    <table class="post">
      <thead><tr><th>자리</th><th>십신</th><th>뜻</th><th>이 사람에게</th></tr></thead>
      <tbody>
        <tr><td>년지 오(午)</td><td>정관</td><td>명예·평판</td><td>밖에서 보이는 나. 직함이 곧 신용입니다.</td></tr>
        <tr><td>월지 오(午)</td><td>정관</td><td>직장·계약</td><td>일의 자리. 계약서가 재산이 됩니다.</td></tr>
        <tr><td>시지 오(午)</td><td>정관</td><td>결과·후배</td><td>만든 것이 남는 자리. 고객·후배 관리.</td></tr>
      </tbody>
    </table>

    <div class="gmap">
      <div><span>비겁 2</span><b>혼자 서는 힘</b><p>동업보다 단독. 지분은 문서로.</p></div>
      <div><span>식상 2</span><b>만들고 파는 힘</b><p>결과물을 반복 판매.</p></div>
      <div><span>관성 3</span><b>규칙과 신용</b><p>자격·계약·직함이 담보.</p></div>
      <div><span>재성 0</span><b>머무는 자리 없음</b><p>통장 3분할이 대신.</p></div>
      <div><span>인성 0</span><b>배움은 스스로</b><p>자격증으로 증명할 것.</p></div>
    </div>

    <div class="callout"><div class="co-k">2027년의 한 줄 전략</div>
      <p>정관격에게 2027년은 <b>“자리를 하나 더 만드는 해”</b>입니다. 자격·직함·계약 중 하나를 골라
      올해 안에 증명 가능한 형태로 남기면, 그 하나가 내년 단가의 기준이 됩니다.</p></div>
  </div>
  {pf(6)}
</section>

<!-- 07 총운 -->
<section class="page dark">
  {ph(7, "Ⅱ · 2027년 총운", "정미년(丁未)이 들어오는 자리")}
  <div class="body">
    <div class="year-hero">
      <div class="year-gan">
        <div class="yg"><b>丁</b><span>정화 · 火</span></div>
        <div class="yg"><b>未</b><span>미토 · 土</span></div>
      </div>
      <div class="year-rel">
        <div class="rel-c"><span>세운 천간</span><b>{y27['gan']}</b><i>규칙 · 계약 · 직함</i></div>
        <div class="rel-c"><span>세운 지지</span><b>{y27['zhi']}</b><i>문서 · 자격 · 보호</i></div>
        <div class="rel-c"><span>원국 관성</span><b>{groups['관성']}</b><i>관성 중첩 · 압박과 신용</i></div>
      </div>
      <div class="year-score">{gauge_svg(score)}
        <div class="ys-num"><b>{score}</b><span>/ 100</span></div>
        <div class="ys-l">{itp['scoreLabel']}</div>
      </div>
    </div>

    <div class="year-body">
      <div class="kicker light">丁未 · 2027</div>
      <h2 class="year-h">{itp['year']['head']}</h2>
      <p>{itp['year']['summary']}</p>
      <div class="kw">{keywords}</div>
    </div>

    <div class="year-grid">
      <div class="yg-box"><div class="yg-k">들어오는 것</div><p>정관 + 정인. <b>자격·계약·문서</b>가 사람을 키우는 해입니다. 증명할 수 있는 형태(자격증, 계약서, 포트폴리오)를 하나 더 얹으세요.</p></div>
      <div class="yg-box"><div class="yg-k">빠져나가는 것</div><p>화(火)가 강해 <b>지출이 결정보다 앞섭니다.</b> 결제 전 하루, 큰 지출은 일주일. 관성이 압박으로 바뀌는 6~7월이 위험 구간입니다.</p></div>
      <div class="yg-box"><div class="yg-k">올해의 문장</div><p>“조건을 정확히 읽고 서명하는 사람이 이기고, 세금과 서류를 미루는 사람이 손해를 본다.”</p></div>    </div>

    <div class="spark">
      <div class="spark-h"><span>월별 온도 — 1월부터 12월</span><em>{min(m['score'] for m in months)} ~ {max(m['score'] for m in months)}</em></div>
      <div class="spark-bars">{spark}</div>
      <div class="spark-lab">{spark_lab}</div>
    </div>

    <div class="doors">
      <div class="door"><span>계약의 문 · 2 – 3월</span><b>첫 입금</b><p>재성이 처음 들어오는 달. 견적서와 계약서를 이때 꺼내세요.</p></div>
      <div class="door"><span>문서의 문 · 7월</span><b>서명과 정리</b><p>세운이 겹치는 달. 세금·서류·계약서를 정리해 두면 8월이 가벼워집니다.</p></div>
      <div class="door"><span>판매의 문 · 12월</span><b>회수와 판매</b><p>식신·상관이 함께 오는 달. 만들어 둔 것을 한 번에 파는 구간입니다.</p></div>
    </div>

    <div class="stat4">
      <div><span>원국 관성</span><b>3</b><p>규칙·계약·직함이 재산</p></div>
      <div><span>재물 지수</span><b>{score}</b><p>완만한 상승 · 3년 안 최고</p></div>
      <div><span>상승 달</span><b>{sum(1 for m in months if m['score'] >= 72)}</b><p>2·3·5·12월에 밀어붙임</p></div>
      <div><span>조정 달</span><b>{sum(1 for m in months if m['score'] < 62)}</b><p>6~10월은 지키는 구간</p></div>
    </div>
  </div>
  {pf(7)}
</section>

<!-- 08 재물운 -->
<section class="page">
  {ph(8, "Ⅲ · 재물과 사업", "재물운 — 재성이 없는 사람의 돈")}
  <div class="body">
    <p class="lede">원국에 <b>재성(財星)이 하나도 없습니다.</b> 이는 돈이 없다는 뜻이 아니라
    <b>돈이 머무는 자리가 없다</b>는 뜻입니다. 버는 힘보다 <b>남기는 장치</b>가 먼저입니다.</p>

    <div class="money-top">
      <div>
        <div class="sec-k">돈이 들어오는 세 통로</div>
        <ul class="chan">
          <li><b>① 계약과 직함</b><span>정관 3 · 세운 정관</span><p>자격·직함·계약서로 단가를 올리는 길. 가장 안정적이고 이 사람의 주력입니다.</p></li>
          <li><b>② 결과물 반복 판매</b><span>식신 2 · 세운 정인</span><p>한 번 만든 것을 여러 번 파는 구조. 템플릿·PDF·강의·콘텐츠가 여기에 붙습니다.</p></li>
          <li><b>③ 정보와 중개</b><span>임수 25%</span><p>남보다 빨리 아는 것을 값으로 바꾸는 길. 단, 혼자 다 하면 새어 나갑니다.</p></li>
        </ul>
      </div>
      <div>
        <div class="sec-k">새는 다섯 구멍</div>
        <ol class="leak">
          <li>{itp['leak'][0]}</li>
          <li>{itp['leak'][1]}</li>
          <li>{itp['leak'][2]}</li>
          <li>들어온 돈을 같은 통장에 두고 쓰는 순서를 정하지 않는다</li>
          <li>“나중에 정산”으로 넘긴 지인 거래가 그대로 사라진다</li>
        </ol>
      </div>
    </div>

    <div class="flow">
      <div class="flow-in"><b>IN — 세 통로</b><p>계약금 · 외주비 · 플랫폼 정산 · 콘텐츠 판매</p></div>
      <div class="flow-arrow">→</div>
      <div class="flow-out"><b>OUT — 통장 3분할</b>
        <table>
          <tr><td>세금·고정비</td><td>30% 자동이체</td></tr>
          <tr><td>비상금</td><td>10% (500만 원까지)</td></tr>
          <tr><td>생활·재투자</td><td>나머지 · 재투자 월 10만 원 상한</td></tr>
        </table>
      </div>
    </div>

    <div class="grid2 mbot">
      <div>
        <div class="sec-k">수입 시나리오 — 예시</div>
        <table class="scen">
          <thead><tr><th>구간</th><th>구성</th><th>월 합계</th></tr></thead>
          <tbody>
            <tr><td>보수</td><td>플랫폼 외주 1건 + 소액 판매</td><td class="n">120만</td></tr>
            <tr><td>표준</td><td>외주 2건 + 템플릿·콘텐츠</td><td class="n">200만</td></tr>
            <tr><td>도전</td><td>계약 1건 + 정기 판매 + 중개</td><td class="n">350만</td></tr>
          </tbody>
        </table>
        <p class="fine mt">구조상 <b>표준 구간</b>이 가장 안전합니다. 도전 구간은 5월(계약 성사)과 12월(판매)에만 열립니다.</p>
      </div>
      <div>
        <div class="sec-k">재물 지수 {score} 의 구성</div>
        <table class="score-t">
          <tr><th>원국 구조</th><td>관성 3 · 식상 2 · 비겁 2 · 재성 0</td><td class="num">기본</td></tr>
          <tr><th>세운 가산</th><td>정관(관성) + 정인(인성)</td><td class="num">+</td></tr>
          <tr><th>일간 기준</th><td>경금 · 규칙 안에서 커지는 유형</td><td class="num">{score}</td></tr>
        </table>
        <p class="fine mt">같은 구조라도 세운이 토(土)를 채워 주는 해라 <b>3년 안에 가장 안정적인 상승 구간</b>입니다.
        2028년 이후를 준비하는 해로 쓰세요.</p>
      </div>
    </div>

    <div class="sec-k mt">통로별 첫 실행 — 이번 달에 할 수 있는 것</div>
    <table class="fst">
      <thead><tr><th>통로</th><th>이번 달 첫 실행</th></tr></thead>
      <tbody>
        <tr><td>① 계약과 직함</td><td>프로필에 자격·경력 3줄 추가하고, 견적서 템플릿을 만든다 — 정관을 실물로 바꾸는 일</td></tr>
        <tr><td>② 결과물 반복 판매</td><td>지난 결과물 중 하나를 상품 형태로 다듬는다 — 식상을 재성으로 바꾸는 일</td></tr>
        <tr><td>③ 정보와 중개</td><td>아는 사람 3명에게 소개 문의를 보낸다 — 물처럼 흐르는 돈에 길을 내는 일</td></tr>
      </tbody>
    </table>
  </div>
  {pf(8)}
</section>

<!-- 09 사업/부업 -->
<section class="page">
  {ph(9, "Ⅲ · 재물과 사업", "사업·부업운 — 직함으로 버는 구조")}
  <div class="body">
    <p class="lede">관성 3 + 식상 2의 조합은 <b>“자격을 만들고, 결과물을 반복 판매하는”</b> 모델에 가장 잘 맞습니다.
    재성이 없으니 <b>재고를 쥐는 장사</b>보다 <b>일과 결과물을 파는 쪽</b>이 안전합니다.</p>

    <div class="grid2 biz">
      <div class="biz-card ok">
        <div class="biz-k">맞는 형태</div>
        <ul>
          <li><b>전문 용역·외주</b> — 디자인·인쇄·마케팅 대행. 계약서와 견적서가 곧 실력</li>
          <li><b>플랫폼 판매</b> — 크몽·숨고·Fiverr. 직함(전문가 등급)이 단가를 올림</li>
          <li><b>반복 판매형 결과물</b> — 템플릿·PDF·강의. 한 번 만들어 여러 번 판매</li>
          <li><b>중개·대행</b> — 생산은 외주로, 계약과 관리는 직접</li>
        </ul>
      </div>
      <div class="biz-card no">
        <div class="biz-k">맞지 않는 형태</div>
        <ul>
          <li><b>재고를 쥐는 리셀</b> — 돈이 물건에 묶이면 회수 시점을 잃습니다. 하려면 건당 상한을 정하세요</li>
          <li><b>동업·공동구매</b> — 비겁 2, 지분이 말로 흐려지면 그대로 손실</li>
          <li><b>값을 깎는 경쟁</b> — 비슷한 사람과 같은 것을 팔면 단가만 내려갑니다</li>
          <li><b>준비만 하는 사업</b> — 인성이 강해 공부로 도망가기 쉽습니다</li>
        </ul>
      </div>
    </div>

    <div class="sec-k mt">부업 후보 비교 — 구조 적합도</div>
    <table class="bizt">
      <thead><tr><th>아이템</th><th>초기 비용</th><th>회수</th><th>적합도</th><th>이유</th></tr></thead>
      <tbody>
        <tr><td>크몽·숨고 외주</td><td>없음</td><td>즉시</td><td class="st">★★★★★</td><td>계약서·견적서 = 정관, 결과물 = 식상</td></tr>
        <tr><td>템플릿·PDF 판매</td><td>시간만</td><td>2~3개월</td><td class="st">★★★★☆</td><td>한 번 만들어 반복 판매 — 재성 없는 구조의 정답</td></tr>
        <tr><td>인쇄·간판 대행</td><td>소액</td><td>즉시</td><td class="st">★★★★☆</td><td>생산 외주 + 계약 관리 = 정관격에 맞는 형태</td></tr>
        <tr><td>중고 리셀</td><td>건당 5~30만</td><td>1~2개월</td><td class="st">★★☆☆☆</td><td>재고가 돈을 묶음 — 하려면 건당 상한 필수</td></tr>
      </tbody>
    </table>

    <div class="callout"><div class="co-k">사업 리스크 3</div>
      <p><b>계약서 없는 착수 · 정산 미루기 · 동업 지분.</b> 이 셋이 올해 손실의 대부분을 만듭니다.
      일이 들어오면 <b>범위·단가·마감·정산일</b> 네 줄을 먼저 적어 보내세요. 그 네 줄이 이 사람의 재산입니다.</p></div>

    <div class="sec-k mt">첫 30일 부업 순서</div>
    <div class="week4">
      <div class="wk"><span>1주</span><b>견적서</b><p>범위·단가·마감·정산일 템플릿</p></div>
      <div class="wk"><span>2주</span><b>프로필</b><p>플랫폼에 전문가 등급 등록</p></div>
      <div class="wk"><span>3주</span><b>첫 문의</b><p>아는 사람 3명에게 견적 발송</p></div>
      <div class="wk"><span>4주</span><b>정산</b><p>입금 확인, 세금 계좌로 30%</p></div>
    </div>
  </div>
  {pf(9)}
</section>

<!-- 10 상반기 -->
<section class="page">
  {ph(10, "Ⅳ · 월별 흐름", "상반기 1월 — 6월")}
  <div class="body">
    <p class="lede">상반기는 <b>2·3월에 문이 열리고 5월에 정점</b>을 지나 6월부터 압박이 시작됩니다.
    벌리는 일은 상반기에, 지키는 일은 하반기에 배치하세요.</p>
    <div class="mtable">{half1}</div>
    <div class="halfnum">
      <div class="hn"><span>상반기 평균</span><b>{(months[0]['score'] + months[1]['score'] + months[2]['score'] + months[3]['score'] + months[4]['score'] + months[5]['score']) / 6:.0f}</b><em>1 — 6월</em></div>
      <div class="hn"><span>최고</span><b>{max(m['score'] for m in months[:6])}</b><em>{max(months[:6], key=lambda x: x['score'])['name']}</em></div>
      <div class="hn"><span>최저</span><b>{min(m['score'] for m in months[:6])}</b><em>{min(months[:6], key=lambda x: x['score'])['name']}</em></div>
      <div class="hn"><span>상승 달</span><b>{sum(1 for m in months[:6] if m['score'] >= 72)}</b><em>72점 이상</em></div>
    </div>
    <div class="todo">
      <div><span>1 – 2월</span><b>장치 만들기</b><p>통장 3분할·자동이체, 견적서와 계약서 네 줄 템플릿.</p></div>
      <div><span>2 – 3월</span><b>첫 입금</b><p>재성이 드는 달. 첫 계약과 첫 입금을 이 구간에 걸어 두세요.</p></div>
      <div><span>5월</span><b>단가 인상</b><p>사(巳)가 신(申)과 합하는 달. 기존 고객 한 명의 단가를 올립니다.</p></div>
    </div>
    <div class="half-sum">
      <div class="hs-k">상반기 요약</div>
      <p><b>2월(76)과 3월(76)</b>이 가장 좋습니다. 재성(재물)이 처음 들어오는 달이라
      <b>첫 입금·첫 계약</b>을 이 두 달에 걸어 두세요. 5월(74)은 사(巳)가 일지 신(申)과 합해
      협상이 성사되는 달 — 단가 협상은 반드시 이 달에 합니다.
      6월(64)부터 관성이 겹치며 일이 몰리니, 5월까지 마무리해 두는 것이 핵심입니다.</p>
    </div>
  </div>
  {pf(10)}
</section>

<!-- 11 하반기 -->
<section class="page">
  {ph(11, "Ⅳ · 월별 흐름", "하반기 7월 — 12월")}
  <div class="body">
    <p class="lede">하반기는 <b>7월에 세운이 겹치고 8~10월이 바닥</b>입니다. 이 3개월을 어떻게 쓰느냐가
    내년의 출발선을 바꿉니다. 12월에 다시 문이 열립니다.</p>
    <div class="mtable">{half2}</div>
    <div class="halfnum">
      <div class="hn"><span>하반기 평균</span><b>{sum(m['score'] for m in months[6:]) / 6:.0f}</b><em>7 — 12월</em></div>
      <div class="hn"><span>최고</span><b>{max(m['score'] for m in months[6:])}</b><em>{max(months[6:], key=lambda x: x['score'])['name']}</em></div>
      <div class="hn"><span>최저</span><b>{min(m['score'] for m in months[6:])}</b><em>{min(months[6:], key=lambda x: x['score'])['name']}</em></div>
      <div class="hn"><span>조정 달</span><b>{sum(1 for m in months[6:] if m['score'] < 62)}</b><em>61점 이하</em></div>
    </div>
    <div class="todo">
      <div><span>7월</span><b>서류 마감</b><p>세운과 같은 달. 세금·계약서·정산서를 이 달에 끝냅니다.</p></div>
      <div><span>8 – 10월</span><b>동결과 회복</b><p>새 일을 벌이지 않고 지출 상한을 지킵니다. 몸을 먼저 챙기세요.</p></div>
      <div><span>12월</span><b>판매 주간</b><p>식신·상관. 만들어 둔 것을 한 번에 팔고 내년 계약을 잡습니다.</p></div>
    </div>
    <div class="half-sum">
      <div class="hs-k">하반기 요약</div>
      <p><b>7월은 세운과 같은 정미(丁未)가 다시 오는 달</b>이라 올해의 성격이 농축됩니다 — 계약·문서가 몰리고 판단이 무거워집니다.
      <b>8·9·10월(56·56·52)</b>은 올해의 바닥입니다. 비견·겁재가 겹쳐 돈이 새고 손이 분산되니 이 구간에는
      <b>새 일을 시작하지 말고</b> 서류를 끝내고 몸을 챙기세요. 11월(57)부터 회복, <b>12월(74)</b>에 판매가 가장 잘 붙습니다.</p>
    </div>
  </div>
  {pf(11)}
</section>

<!-- 12 12개월 -->
<section class="page dark">
  {ph(12, "Ⅳ · 월별 흐름", "12개월 한눈에")}
  <div class="body">
    <p class="lede">같은 해라도 달마다 문의 크기가 다릅니다. <b>72 이상은 밀어붙이고, 62 미만은 접으세요.</b>
    각 달의 한 줄은 그 달에 해야 할 일입니다.</p>
    <div class="cal">{cells}</div>
    <div class="cal-legend">
      <span><i class="lg up"></i>상승 72+</span><span><i class="lg mid"></i>균형 62–71</span><span><i class="lg low"></i>조정 61 이하</span>
      <em>십신 표기: 천간 · 지지 (일간 경금 기준)</em>
    </div>
    <div class="cal-note">
      <b>상승 4개월</b> — 2·3·5·12월 &nbsp;·&nbsp; <b>조정 5개월</b> — 6·7·8·9·10월 &nbsp;·&nbsp;
      올해의 승부는 <b>상승 4개월에 벌고 조정 5개월에 지키는 것</b>으로 갈립니다.
      5월에 단가를 올려 두면 조정 구간의 수입이 그대로 유지됩니다.
    </div>
    <div class="use">
      <div class="up"><span>상승 4개월 사용법 · 2·3·5·12월</span><b>벌어 두는 구간</b>
        <p>2·3월에 첫 입금과 첫 계약을 걸고, 5월에 단가를 올리고, 12월에 만들어 둔 것을 팔아 내년 계약까지 잡습니다.
        이 네 달에 <b>한 해 수입의 절반</b>을 배치하세요.</p></div>
      <div class="low"><span>조정 5개월 사용법 · 6·7·8·9·10월</span><b>지키는 구간</b>
        <p>6·7월은 일이 몰리고 8~10월은 돈이 샙니다. 이 구간에는 새 일을 벌이지 말고 <b>세금·정산·서류</b>를 끝내고,
        지출 상한을 숫자로 정해 지키세요.</p></div>
    </div>
  </div>
  {pf(12)}
</section>

<!-- 13 길일 -->
<section class="page">
  {ph(13, "Ⅳ · 월별 흐름", "길일과 주의일")}
  <div class="body">
    <p class="lede">일진(日辰)의 십신과 합충, 월건(月建)의 관계를 함께 계산해 <b>달마다 상위 3일과 하위 3일</b>을 골랐습니다.
    계약·입금·판매는 길일로, 서명·큰 지출은 주의일을 피하세요.</p>
    <table class="dayt">
      <thead><tr><th>월</th><th>길일 — 계약 · 입금 · 판매</th><th>주의일 — 서명 · 큰 지출</th></tr></thead>
      <tbody>{rows_days}</tbody>
    </table>
    <div class="grid2 dnote">
      <div class="callout tight"><div class="co-k">산출 규칙</div>
        <p>일진 천간의 십신(재성 +12 · 식상 +8 · 관성 +4 · 인성 −2 · 비겁 −9)과 지지의 관계
        (일지 신(申)과 육합 사(巳)·반합 자(子)·진(辰) 가점, 충 인(寅) 감점), 월건과의 충·합, 세운 미(未)와의 충(축)을
        합산한 점수의 순위입니다. 택일을 대신하지 않는 <b>참고일</b>입니다.</p></div>
      <div class="callout tight"><div class="co-k">꼭 피할 조합</div>
        <p><b>경신(庚申)·신유(辛酉)일</b> — 자기 일주와 같은 결이라 비견이 겹칩니다. 큰 계약·동업 시작은 피하세요.
        <b>경인(庚寅)일</b>은 일지와 정면으로 충하는 날이라 이동·서명 모두 미루는 편이 좋습니다.</p></div>
    </div>
    <div class="dnote-tip">TIP — 길일이라도 <b>시간</b>이 있습니다. 오전 9–11시(사시)와 오후 1–3시(미시)가
    토(土)의 기운이 살아 있는 시간대입니다. 서명과 입금은 이 시간에 맞추세요.</div>
  </div>
  {pf(13)}
</section>

<!-- 14 개운 -->
<section class="page">
  {ph(14, "Ⅴ · 개운과 실행", "실전 개운 가이드 — 희용신 토(土)")}
  <div class="body">
    <p class="lede">이 사람의 여덟 자에는 <b>토(土)가 없습니다.</b> 화를 설하고 금을 생하는 완충재가 비어 있으니,
    생활에서 토를 채우는 것이 가장 빠른 개운입니다.</p>

    <div class="lucky-card">
      <div class="lc-glyph">土</div>
      <div class="lc-body">
        <div class="sec-k">희용신 · 토(土)</div>
        <div class="lc-grid">
          <div><span>색</span><b>황토 · 베이지 · 카키</b></div>
          <div><span>방향</span><b>중앙 · 남서</b></div>
          <div><span>숫자</span><b>5 · 10</b></div>
          <div><span>물건</span><b>도자기 · 흙색 가죽 · 패브릭</b></div>
        </div>
      </div>
    </div>

    <div class="grid2 rx">
      <div>
        <div class="sec-k">생활 처방 다섯</div>
        <ol class="rx-list">
          <li><b>아침을 흙색 그릇에</b> — 도자기 그릇으로 먹는 습관. 사소하지만 토를 매일 채웁니다.</li>
          <li><b>책상 남서쪽에 흙</b> — 작은 화분이나 도자기 오브제. 일하는 자리에 두세요.</li>
          <li><b>옷장에 베이지·카키</b> — 계약·미팅 날은 흰 셔츠보다 베이지 톤이 유리합니다.</li>
          <li><b>5·10 숫자 쓰기</b> — 저축 목표를 50만·100만처럼 5와 10으로 끊으세요.</li>
          <li><b>매일 10분 기록</b> — 토는 기록입니다. 하루 지출과 한 일을 적는 것만으로 남는 돈이 달라집니다.</li>
        </ol>
      </div>
      <div>
        <div class="sec-k">분기 루틴</div>
        <table class="routine">
          <tr><th>1–3월</th><td>자동이체 3개 세팅 · 견적서 양식 만들기</td></tr>
          <tr><th>4–6월</th><td>단가 인상 1회 · 계약서에 정산일 명시</td></tr>
          <tr><th>7–9월</th><td>지출 동결 · 세금 서류 정리 · 휴식 확보</td></tr>
          <tr><th>10–12월</th><td>결과물 판매 · 내년 계약 2건 미리 잡기</td></tr>
        </table>
        <div class="sec-k mt">피해야 할 것</div>
        <ul class="avoid">
          <li>빨간색·강한 조명으로 밀어붙이는 일 (화 과다)</li>
          <li>즉석 결제와 충동 구매 — 하루만 두면 절반은 사라집니다</li>
          <li>“준비되면 시작” — 시작이 곧 개운입니다</li>
        </ul>
      </div>
    </div>

    <div class="items">
      <div><span>ITEM 01</span><b>도자기 컵</b><p>매일 물을 담아 마시는 그릇. 토를 가장 자주 채우는 물건입니다.</p></div>
      <div><span>ITEM 02</span><b>황토색 노트</b><p>지출과 한 일을 적는 기록장. 재성이 없어 기록이 재성 노릇을 합니다.</p></div>
      <div><span>ITEM 03</span><b>남서쪽 화분</b><p>일하는 자리 남서쪽에 작은 흙 화분. 토의 방향을 채웁니다.</p></div>
    </div>

    <div class="week4">
      <div class="wk"><span>1주</span><b>장치 세우기</b><p>통장 3분할, 자동이체 3개, 지출 기록 시작</p></div>
      <div class="wk"><span>2주</span><b>팔 것 정리</b><p>포트폴리오 3건, 단가표, 계약서 네 줄</p></div>
      <div class="wk"><span>3주</span><b>한 번 팔기</b><p>플랫폼 등록과 첫 문의 대응</p></div>
      <div class="wk"><span>4주</span><b>정산과 기록</b><p>들어온 돈 확인, 나간 돈 분류, 다음 달 계획</p></div>
    </div>

    <div class="day">
      <div><span>아침 7시</span><b>도자기 컵에 물 한 잔</b><p>하루의 첫 접촉을 흙으로 시작하면 토가 하루 종일 붙어 있습니다.</p></div>
      <div><span>낮 12시</span><b>베이지 톤 옷</b><p>계약·미팅이 있는 날은 흰 셔츠보다 황토·베이지가 유리합니다.</p></div>
      <div><span>밤 10시</span><b>10분 기록</b><p>오늘 쓴 돈과 한 일을 적습니다. 기록이 재성 노릇을 합니다.</p></div>
    </div>
  </div>
  {pf(14)}
</section>

<!-- 15 실행 -->
<section class="page dark">
  {ph(15, "Ⅴ · 개운과 실행", "30일 실행 체크리스트")}
  <div class="body">
    <p class="lede">해석은 여기까지입니다. 아래 열 가지는 <b>오늘부터 30일 안에</b> 끝낼 수 있는 것들입니다.
    체크가 다 채워질 때 이 리포트의 값이 실제 돈이 됩니다.</p>
    <ol class="check">
      <li><b>통장 3분할</b>세금·비상금·생활 계좌를 나누고 자동이체 3개를 건다 — 재성 없는 구조의 첫 장치</li>
      <li><b>단가표 만들기</b>일의 범위와 금액을 한 장으로 정리한다 — 깎지 않을 기준을 먼저 만드는 일</li>
      <li><b>계약서 네 줄</b>범위·단가·마감·정산일을 템플릿으로 만든다 — 정관격의 재산</li>
      <li><b>포트폴리오 3건</b>지난 결과물 중 팔 수 있는 것 세 개를 정리한다 — 식상의 증거</li>
      <li><b>플랫폼 프로필</b>크몽·숨고·Fiverr 중 하나에 전문가 등급으로 등록한다 — 직함이 단가를 올린다</li>
      <li><b>반복 상품 하나</b>한 번 만든 것을 여러 번 팔 수 있는 형태로 만든다</li>
      <li><b>2월 첫 계약</b>2·3월 안에 첫 입금을 만든다 — 재성이 열리는 첫 구간</li>
      <li><b>5월 단가 협상</b>기존 고객 한 명의 단가를 올린다 — 사(巳)가 신(申)과 합하는 달</li>
      <li><b>7~9월 동결 예산</b>조정 구간 지출 상한을 숫자로 정한다 — 방어가 곧 수익</li>
      <li><b>12월 판매 주간</b>만들어 둔 것을 한 번에 팔고 내년 계약을 잡는다</li>
    </ol>

    <div class="review">
      <div><span>REVIEW 01 · 1월 첫 주</span><b>12개월 표를 인쇄</b><p>P.12를 뽑아 책상에 붙이고, 상승·조정 구간에 약속을 미리 넣습니다.</p></div>
      <div><span>REVIEW 02 · 5월 첫 주</span><b>단가표를 다시 연다</b><p>P.09의 비교표를 보며, 올릴 단가와 정리할 일을 정합니다.</p></div>
      <div><span>REVIEW 03 · 12월 첫 주</span><b>체크리스트 재점검</b><p>이 페이지로 돌아와 열 가지를 다시 채점하고 내년 계획을 세웁니다.</p></div>
    </div>

    <div class="closing">
      <div class="close-q">벼린 칼은 칼집이 있어야 오래 잘 듭니다.</div>
      <p>2027년의 칼집은 <b>기록 · 계약 · 저축</b>입니다. 이 셋만 챙기면, 재성이 없는 구조도 남는 해가 됩니다.
      상승 4개월에 벌고 조정 5개월에 지키는 것 — 그 한 줄이 이 리포트의 전부입니다.</p>
    </div>

    <div class="pub">
      <div class="pub-l">
        <b>2027 정미년 재물운 리포트</b>
        <span>벤 · 1990.06.24 양력 · 정오 오시 기준 · 15페이지</span>
        <span>산출: 만세력 정밀 계산(입춘·12절 절입, 조자시 적용) · 2026. 12.</span>
      </div>
      <div class="pub-r"><span class="seal">丁未</span></div>
    </div>
    <p class="fine dark">이 리포트는 재미와 참고용 콘텐츠이며, 투자·금전 결정의 근거로 사용할 수 없습니다.
    길일·주의일은 일진의 십신·합충으로 산출한 참고일입니다.</p>
  </div>
  {pf(15)}
</section>

</body></html>"""
    return html


def main():
    _setup_env()
    data = engine_data()
    html = build_html(data)
    HTML_OUT.parent.mkdir(parents=True, exist_ok=True)
    HTML_OUT.write_text(html, encoding="utf-8")
    print("html", HTML_OUT, len(html), "chars")

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = _launch(p)
        pg = b.new_page()
        pg.goto("file://" + str(HTML_OUT))
        pg.wait_for_timeout(800)
        pg.emulate_media(media="print")
        pg.pdf(path=str(PDF_OUT), format="A4", print_background=True,
               margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
               prefer_css_page_size=True)
        b.close()
    print("pdf", PDF_OUT, PDF_OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
