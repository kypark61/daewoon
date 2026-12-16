#!/usr/bin/env python3
"""사주 엔진(src/engine.js) 브리지 — 임의 생년월일시로 원국·대운·세운·월운·일진 데이터를 뽑는다.

이 모듈은 PDF 생성기들이 공통으로 쓴다. 외부 요청 없음, 지출 0원.
"""
import datetime
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent          # 저장소 루트
# 원래 작업 환경이면 WORK=/workspace, 다른 곳에 클론한 저장소면 WORK=ROOT
WORK = pathlib.Path(os.environ.get("SAJU_WORK", str(ROOT.parent.parent)))
if not (WORK / ".apt").exists() and not (WORK / ".pw").exists():
    WORK = ROOT
BUILD = pathlib.Path(os.environ.get("SAJU_BUILD", str(WORK / ".apt")))


def chrome_exe():
    """작업 환경의 크로미움(있으면). 없으면 Playwright 기본 브라우저를 쓴다."""
    p = WORK / ".pw/chromium_headless_shell-1259/chrome-headless-shell-linux64/chrome-headless-shell"
    return str(p) if p.exists() else None


def launch_chromium(p):
    exe = chrome_exe()
    return p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()


def setup_env():
    sysroot = WORK / ".sysroot"
    if (sysroot / "usr/lib/x86_64-linux-gnu").exists():
        os.environ.setdefault("LD_LIBRARY_PATH",
                              f"{sysroot}/usr/lib/x86_64-linux-gnu:{sysroot}/lib/x86_64-linux-gnu")
    if (BUILD / "fonts.conf").exists():
        os.environ.setdefault("FONTCONFIG_FILE", str(BUILD / "fonts.conf"))
    if (WORK / ".pw").exists():
        os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(WORK / ".pw"))

EL = ["목", "화", "토", "금", "수"]
EL_H = {"목": "木", "화": "火", "토": "土", "금": "金", "수": "水"}
EL_C = {"목": "#5F7F6A", "화": "#A8544A", "토": "#B08A4F", "금": "#9A9C97", "수": "#4C6472"}
STEM_KR = {"甲": "갑목", "乙": "을목", "丙": "병화", "丁": "정화", "戊": "무토",
           "己": "기토", "庚": "경금", "辛": "신금", "壬": "임수", "癸": "계수"}
BR_KR = {"子": "자수", "丑": "축토", "寅": "인목", "卯": "묘목", "辰": "진토", "巳": "사화",
         "午": "오화", "未": "미토", "申": "신금", "酉": "유금", "戌": "술토", "亥": "해수"}
STEMS = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
BRANCHES = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
STEM_EL = ["목", "목", "화", "화", "토", "토", "금", "금", "수", "수"]
BR_EL = ["수", "토", "목", "목", "토", "화", "화", "토", "금", "금", "토", "수"]
BR_ANIMAL = ["쥐", "소", "호랑이", "토끼", "용", "뱀", "말", "양", "원숭이", "닭", "개", "돼지"]
JIJANGAN = {"子": ["癸"], "丑": ["癸", "辛", "己"], "寅": ["戊", "丙", "甲"], "卯": ["甲", "乙"],
            "辰": ["乙", "癸", "戊"], "巳": ["戊", "庚", "丙"], "午": ["丙", "己", "丁"],
            "未": ["丁", "乙", "己"], "申": ["戊", "壬", "庚"], "酉": ["庚", "辛"],
            "戌": ["辛", "丁", "戊"], "亥": ["戊", "甲", "壬"]}
UNSEONG = {"子": "사", "丑": "묘", "寅": "절", "卯": "태", "辰": "양", "巳": "장생",
           "午": "목욕", "未": "관대", "申": "건록", "酉": "제왕", "戌": "쇠", "亥": "병"}
GRP = {"비견": "비겁", "겁재": "비겁", "식신": "식상", "상관": "식상", "편재": "재성", "정재": "재성",
       "편관": "관성", "정관": "관성", "편인": "인성", "정인": "인성"}
GRP_C = {"비겁": "#8C7440", "식상": "#5F7F6A", "재성": "#B08A4F", "관성": "#A8544A", "인성": "#4C6472"}
WD = ["월", "화", "수", "목", "금", "토", "일"]
BR_K = {"子": "자", "丑": "축", "寅": "인", "卯": "묘", "辰": "진", "巳": "사",
        "午": "오", "未": "미", "申": "신", "酉": "유", "戌": "술", "亥": "해"}
GAN_HAP = [("甲", "己"), ("乙", "庚"), ("丙", "辛"), ("丁", "壬"), ("戊", "癸")]


# ────────────────────────────── 엔진 호출 ──────────────────────────────
def _harness():
    BUILD.mkdir(parents=True, exist_ok=True)
    harness = BUILD / "harness2.html"
    src = ROOT / "src"
    harness.write_text(
        '<!doctype html><meta charset="utf-8">'
        f'<script src="file://{src}/jeolgi.js"></script>'
        f'<script src="file://{src}/data.js"></script>'
        f'<script src="file://{src}/engine.js"></script>', encoding="utf-8")
    return harness


JS_EXTRACT = r"""
(input) => {
  const r = SAJU.compute(input), i = SAJU.interpret(r);
  const monthPillar = (y, m) => {
    const dd = SAJU.compute({year:y, month:m, day:15, hour:12, minute:0, unknownTime:false, gender:input.gender, name:''});
    const s = dd.pillars.month.stem, br = dd.pillars.month.branch;
    return {sIdx: dd.idx.month.s, bIdx: dd.idx.month.b,
      sHan: s.h, bHan: br.h, sK: s.k, bK: br.k, sEl: s.el, bEl: br.el,
      sTG: SAJU.tenGod(r.dayStemIdx, dd.idx.month.s),
      bTG: SAJU.tenGod(r.dayStemIdx, SAJU.STEMS.findIndex(x => x.h === br.hidden))};
  };
  const yearPillar = (y) => {
    const dd = SAJU.compute({year:y, month:6, day:1, hour:12, minute:0, unknownTime:false, gender:input.gender, name:''});
    const s = dd.pillars.year.stem, br = dd.pillars.year.branch;
    return {sIdx: dd.idx.year.s, bIdx: dd.idx.year.b,
      sHan: s.h, bHan: br.h, sK: s.k, bK: br.k, sEl: s.el, bEl: br.el,
      sTG: SAJU.tenGod(r.dayStemIdx, dd.idx.year.s),
      bTG: SAJU.tenGod(r.dayStemIdx, SAJU.STEMS.findIndex(x => x.h === br.hidden))};
  };
  const out = {result: r, interp: i, months: {}, years: {}, terms: {}, days: []};
  const Y0 = 2024, Y1 = 2040;
  for (let y = Y0; y <= Y1; y++) {
    out.years[y] = yearPillar(y);
    out.months[y] = [];
    for (let m = 1; m <= 12; m++) out.months[y].push(monthPillar(y, m));
  }
  for (let y = Math.max(1899, input.year - 2); y <= Math.min(2040, input.year + 2); y++) {
    out.terms[y] = SAJU.termsOfYear(y);
  }
  for (let m = 1; m <= 12; m++) {
    const last = new Date(Date.UTC(input.year, m, 0)).getUTCDate();
    for (let d = 1; d <= last; d++) {
      const dd = SAJU.compute({year:input.year, month:m, day:d, hour:12, minute:0, unknownTime:false, gender:input.gender, name:''});
      const s = dd.pillars.day.stem, br = dd.pillars.day.branch;
      out.days.push({m, d, sIdx: dd.idx.day.s, bIdx: dd.idx.day.b,
        sHan: s.h, bHan: br.h, sK: s.k, bK: br.k, sEl: s.el, bEl: br.el,
        sTG: SAJU.tenGod(r.dayStemIdx, dd.idx.day.s),
        bTG: SAJU.tenGod(r.dayStemIdx, SAJU.STEMS.findIndex(x => x.h === br.hidden))});
    }
  }
  return out;
}
"""


def engine_data(inp):
    """inp: {year, month, day, hour, minute, unknownTime, gender, name}"""
    from playwright.sync_api import sync_playwright
    setup_env()
    harness = _harness()
    with sync_playwright() as p:
        b = launch_chromium(p)
        pg = b.new_page()
        pg.goto("file://" + str(harness))
        pg.wait_for_timeout(200)
        data = pg.evaluate(JS_EXTRACT, inp)
        b.close()
    data["years"] = {int(k): v for k, v in data["years"].items()}
    data["months"] = {int(k): v for k, v in data["months"].items()}
    data["terms"] = {int(k): v for k, v in data["terms"].items()}
    return data


# ────────────────────────────── 대운 ──────────────────────────────
def daewoon(inp, data, count=10):
    """대운 10개. 순행/역행은 년간 음양 × 성별. 대운수는 절입까지 거리(3일=1년)."""
    y, m, d = inp["year"], inp["month"], inp["day"]
    has_time = not inp.get("unknownTime")
    h = inp.get("hour") if has_time else 12
    mi = (inp.get("minute") or 0) if has_time else 0

    def jdn(yy, mm, dd):
        a = (14 - mm) // 12
        y2 = yy + 4800 - a
        m2 = mm + 12 * a - 3
        return dd + (153 * m2 + 2) // 5 + 365 * y2 + y2 // 4 - y2 // 100 + y2 // 400 - 32045

    # 절입 경계를 절대 분으로 펼친다
    bounds = []
    for yy in range(y - 1, y + 2):
        base = jdn(yy, 1, 1)
        for t in data["terms"][yy]:
            bounds.append((base * 1440 + t["minutes"], t["branch"], yy, t["i"]))
    bounds.sort()
    birth = jdn(y, m, d) * 1440 + h * 60 + mi
    prev_b = max([b for b in bounds if b[0] <= birth], key=lambda x: x[0])
    next_b = min([b for b in bounds if b[0] > birth], key=lambda x: x[0])

    r = data["result"]
    year_stem_yang = STEMS.index(r["pillars"]["year"]["stem"]["h"]) % 2 == 0
    male = inp["gender"] == "m"
    forward = (year_stem_yang and male) or ((not year_stem_yang) and (not male))
    dist = (next_b[0] - birth) if forward else (birth - prev_b[0])
    days = dist / 1440
    years_f = days / 3
    start_age = int(round(years_f))
    start_age = max(1, start_age)

    month_idx = r["idx"]["month"]["s"]  # 0..9
    # 월주 六十갑자 인덱스
    ms, mb = r["idx"]["month"]["s"], r["idx"]["month"]["b"]
    m60 = next(k for k in range(60) if k % 10 == ms and k % 12 == mb)
    day_stem = r["idx"]["day"]["s"]
    out = []
    for i in range(1, count + 1):
        k = (m60 + (i if forward else -i)) % 60
        s, br = k % 10, k % 12
        out.append({
            "n": i, "ageFrom": start_age + (i - 1) * 10, "ageTo": start_age + i * 10 - 1,
            "sHan": STEMS[s], "bHan": BRANCHES[br], "sK": STEMS[s], "bK": BRANCHES[br],
            "sEl": STEM_EL[s], "bEl": BR_EL[br],
            "pillar": STEMS[s] + BRANCHES[br],
            "ganTG": _ten_god(day_stem, s),
            "zhiTG": _ten_god(day_stem, STEMS.index(JIJANGAN[BRANCHES[br]][-1])),
        })
    return {"forward": forward, "dir": "순행" if forward else "역행",
            "startAge": start_age, "yearsFloat": round(years_f, 2), "startYear": y + start_age,
            "list": out}


def _ten_god(day_idx, other_idx):
    me, ot = STEM_EL[day_idx], STEM_EL[other_idx]
    same = (day_idx % 2) == (other_idx % 2)
    gen = {"목": "화", "화": "토", "토": "금", "금": "수", "수": "목"}
    ctl = {"목": "토", "화": "금", "토": "수", "금": "목", "수": "화"}
    if me == ot:
        return "비견" if same else "겁재"
    if gen[me] == ot:
        return "식신" if same else "상관"
    if ctl[me] == ot:
        return "편재" if same else "정재"
    if ctl[ot] == me:
        return "편관" if same else "정관"
    return "편인" if same else "정인"


# ────────────────────────────── 신살 ──────────────────────────────
CHEONEUL = {"甲": ["丑", "未"], "乙": ["子", "申"], "丙": ["亥", "酉"], "丁": ["亥", "酉"],
            "戊": ["丑", "未"], "己": ["子", "申"], "庚": ["丑", "未"], "辛": ["寅", "午"],
            "壬": ["卯", "巳"], "癸": ["卯", "巳"]}
MUNCHANG = {"甲": "巳", "乙": "午", "丙": "申", "丁": "酉", "戊": "申", "己": "酉",
            "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯"}
GEONROK = {"甲": "寅", "乙": "卯", "丙": "巳", "丁": "午", "戊": "巳", "己": "午",
           "庚": "申", "辛": "酉", "壬": "亥", "癸": "子"}
YANGIN = {"甲": "卯", "乙": "寅", "丙": "午", "丁": "巳", "戊": "午", "己": "巳",
          "庚": "酉", "辛": "申", "壬": "子", "癸": "亥"}
HONGYEOM = {"甲": "午", "乙": "午", "丙": "寅", "丁": "寅", "戊": "辰", "己": "辰",
            "庚": "戌", "辛": "戌", "壬": "子", "癸": "子"}
DOHAWA = {"甲": "卯", "乙": "寅", "丙": "午", "丁": "巳", "戊": "午", "己": "巳",
          "庚": "酉", "辛": "申", "壬": "子", "癸": "亥"}  # 도화(년지 삼합 기준은 별도)
SAMHAP = {"신자진": "수", "해묘미": "목", "인오술": "화", "사유축": "금"}
_YEOKMA = {"신": "인", "자": "인", "진": "인", "해": "사", "묘": "사", "미": "사",
           "인": "신", "오": "신", "술": "신", "사": "해", "유": "해", "축": "해"}
_DOHWA = {"신": "유", "자": "유", "진": "유", "해": "묘", "묘": "묘", "미": "묘",
          "인": "오", "오": "오", "술": "오", "사": "자", "유": "자", "축": "자"}
_HWAGAE = {"신": "진", "자": "진", "진": "진", "해": "미", "묘": "미", "미": "미",
           "인": "술", "오": "술", "술": "술", "사": "축", "유": "축", "축": "축"}
_JANGSEONG = {"신": "자", "자": "자", "진": "자", "해": "묘", "묘": "묘", "미": "묘",
              "인": "오", "오": "오", "술": "오", "사": "유", "유": "유", "축": "유"}
_GONGMANG = {0: ["술", "해"], 1: ["신", "유"], 2: ["오", "미"], 3: ["진", "사"],
             4: ["인", "묘"], 5: ["자", "축"], 6: ["술", "해"], 7: ["신", "유"],
             8: ["오", "미"], 9: ["진", "사"]}


def sinsal(pillars, day_stem_h):
    """pillars: {year:[s,b], month:[s,b], day:[s,b], hour:[s,b] or None} (한자)"""
    found = []

    def hit(name, where, note):
        found.append({"name": name, "where": where, "note": note})

    ds = day_stem_h
    # 천을귀인
    cu = CHEONEUL[ds]
    for pos, p in pillars.items():
        if not p:
            continue
        if p[1] in cu:
            hit("천을귀인", pos + "지", f"{STEM_KR[ds]} 일간의 천을귀인 {cu[0]}·{cu[1]}이 {pos}지에 있음")
    # 문창
    mc = MUNCHANG[ds]
    for pos, p in pillars.items():
        if p and p[1] == mc:
            hit("문창성", pos + "지", f"학문·문서·글의 별. {pos}지 {BR_KR[mc]}")
    # 건록
    gr = GEONROK[ds]
    for pos, p in pillars.items():
        if p and p[1] == gr:
            hit("건록", pos + "지", "제 힘으로 서는 자리. 월급·자격·전문성")
    # 양인
    ya = YANGIN[ds]
    for pos, p in pillars.items():
        if p and p[1] == ya:
            hit("양인", pos + "지", "칼날의 기운. 결단과 투지, 대신 강한 자기주장")
    # 홍염
    hy = HONGYEOM[ds]
    for pos, p in pillars.items():
        if p and p[1] == hy:
            hit("홍염", pos + "지", "매력·인기·표현력. 사람을 끄는 힘")
    # 삼합 기준(년지) 역마·도화·화개·장성
    yb = BR_K[pillars["year"][1]]
    for pos, p in pillars.items():
        if not p:
            continue
        b = BR_K[p[1]]
        if _YEOKMA[yb] == b:
            hit("역마", pos + "지", "이동·변화·출장·플랫폼. 제자리보다 움직이며 버는 자리")
        if _DOHWA[yb] == b:
            hit("도화", pos + "지", "눈에 띄는 매력. 인기와 인연이 붙는 자리")
        if _HWAGAE[yb] == b:
            hit("화개", pos + "지", "몰입·예술·종교. 혼자 파고드는 힘")
        if _JANGSEONG[yb] == b:
            hit("장성", pos + "지", "조직을 장악하는 힘. 직함과 책임이 값이 되는 자리")
    # 공망 (일주 기준)
    gm = _GONGMANG[STEMS.index(pillars["day"][0])]
    for pos, p in pillars.items():
        if p and p[1] in gm:
            hit("공망", pos + "지", "비어 있는 자리. 그 자리의 것을 붙잡아도 손에 잘 남지 않음")
    # 12신살 (일지 기준)
    db = BR_K[pillars["day"][1]]
    order = ["겁살", "재살", "천살", "지살", "년살", "월살", "망신", "장성", "반안", "역마", "육해", "화개"]
    start = {"신": 8, "자": 8, "진": 8, "사": 11, "유": 11, "축": 11,
             "인": 2, "오": 2, "술": 2, "해": 5, "묘": 5, "미": 5}[db]
    for pos, p in pillars.items():
        if not p:
            continue
        k = (BRANCHES.index(p[1]) - start) % 12
        found.append({"name": "12신살·" + order[k], "where": pos + "지", "note": ""})
    return found


# ────────────────────────────── 지지 관계 ──────────────────────────────
YUKHAP = [("子", "丑"), ("寅", "亥"), ("卯", "戌"), ("辰", "酉"), ("巳", "申"), ("午", "未")]
CHUNG = [("子", "午"), ("丑", "未"), ("寅", "申"), ("卯", "酉"), ("辰", "戌"), ("巳", "亥")]
PA = [("子", "酉"), ("丑", "辰"), ("寅", "亥"), ("卯", "午"), ("巳", "申"), ("未", "戌")]
HAE = [("子", "未"), ("丑", "午"), ("寅", "巳"), ("卯", "辰"), ("申", "亥"), ("酉", "戌")]
HYEONG = [("寅", "巳", "申"), ("丑", "戌", "未"), ("子", "卯")]
SAMHAP_G = [("申", "子", "辰", "수"), ("亥", "卯", "未", "목"), ("寅", "午", "戌", "화"),
            ("巳", "酉", "丑", "금")]
BANGHAP = [("寅", "卯", "辰", "목"), ("巳", "午", "未", "화"), ("申", "酉", "戌", "금"),
           ("亥", "子", "丑", "수")]


def relations(branches):
    """branches: [(label, 한자)] → 관계 목록"""
    out = []
    for i in range(len(branches)):
        for j in range(i + 1, len(branches)):
            (l1, b1), (l2, b2) = branches[i], branches[j]
            for pair, name in ((YUKHAP, "육합"), (CHUNG, "충"), (PA, "파"), (HAE, "해")):
                if {b1, b2} == set(pair):
                    out.append({"type": name, "a": l1, "b": l2, "chars": b1 + b2})
    bs = {b for _, b in branches}
    for h in HYEONG:
        if set(h) <= bs:
            out.append({"type": "삼형", "a": "·".join(h), "b": "", "chars": "".join(h)})
    for s in SAMHAP_G:
        if set(s[:3]) <= bs:
            out.append({"type": "삼합", "a": "·".join(s[:3]), "b": s[3], "chars": "".join(s[:3])})
    for s in BANGHAP:
        if set(s[:3]) <= bs:
            out.append({"type": "방합", "a": "·".join(s[:3]), "b": s[3], "chars": "".join(s[:3])})
    return out


def gan_relations(stems):
    out = []
    for i in range(len(stems)):
        for j in range(i + 1, len(stems)):
            (l1, s1), (l2, s2) = stems[i], stems[j]
            for a, b in GAN_HAP:
                if {s1, s2} == {a, b}:
                    out.append({"type": "천간합", "a": l1, "b": l2, "chars": s1 + s2})
            if STEMS.index(s1) % 2 == STEMS.index(s2) % 2 and abs(STEMS.index(s1) - STEMS.index(s2)) == 6:
                out.append({"type": "천간충", "a": l1, "b": l2, "chars": s1 + s2})
    return out


def relation_of(a, b):
    for pair, name in ((YUKHAP, "육합"), (CHUNG, "충"), (PA, "파"), (HAE, "해")):
        if {a, b} == set(pair):
            return name
    return None
