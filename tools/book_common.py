#!/usr/bin/env python3
"""장편 PDF 공통 빌더 — 페이지 조립, 표지/파트 오프너, 표·카드·SVG, 인쇄, 검수."""
import datetime
import math
import os
import pathlib

import saju_bridge as B

ROOT = B.ROOT
WORK = B.WORK
PREVIEW = ROOT / "preview"
EL = B.EL
EL_H = B.EL_H
EL_C = B.EL_C
STEM_KR = B.STEM_KR
BR_KR = B.BR_KR
BR_K = B.BR_K
GRP = B.GRP
GRP_C = B.GRP_C
WD = B.WD

EL_ORDER = ["목", "화", "토", "금", "수"]
STEM_EL = dict(zip(B.STEMS, B.STEM_EL))
BR_EL = dict(zip(B.BRANCHES, B.BR_EL))


# ────────────────────────────── 데이터 ──────────────────────────────
class Chart:
    """한 사람의 사주 데이터 + 계산 편의."""

    def __init__(self, inp):
        self.inp = inp
        self.data = B.engine_data(inp)
        r = self.data["result"]
        self.r = r
        self.pillars = {k: ([v["stem"]["h"], v["branch"]["h"]] if v else None)
                        for k, v in r["pillars"].items()}
        self.tg = r["tenGods"]
        self.counts = r["counts"]
        self.groups = r["groups"]
        self.pct = r["elementPercent"]
        self.total = r["total"]
        self.score = r["score"]
        self.lucky = r["luckyEl"]
        self.day_stem = self.pillars["day"][0]
        self.day_branch = self.pillars["day"][1]
        self.daewoon = B.daewoon(inp, self.data)
        self.sinsal = B.sinsal(self.pillars, self.day_stem)
        self.relations = B.relations([(k, v[1]) for k, v in self.pillars.items() if v])
        self.name = inp.get("name") or "무명"
        self.gender = "남" if inp["gender"] == "m" else "여"
        self.birth = datetime.date(inp["year"], inp["month"], inp["day"])
        self.unknown = inp.get("unknownTime")
        self.hour = inp.get("hour")
        self.minute = inp.get("minute") or 0

    # ---- 기둥 ----
    def stem(self, key):
        return self.pillars[key][0] if self.pillars[key] else None

    def branch(self, key):
        return self.pillars[key][1] if self.pillars[key] else None

    def pillar(self, key):
        p = self.pillars[key]
        return p[0] + p[1] if p else "—"

    def stem_han(self, key):
        return self.stem(key) or ""

    # ---- 십신 ----
    def tg_gan(self, key):
        g = self.tg[key]
        return g["gan"] if g and g["gan"] else "일간"

    def tg_zhi(self, key):
        g = self.tg[key]
        return g["zhi"] if g else ""

    def group_of(self, tg):
        return GRP[tg]

    def group_list(self):
        """(기둥, 천간 십신, 지지 십신, 그룹) 목록"""
        out = []
        for k in ("year", "month", "day", "hour"):
            if not self.pillars[k]:
                continue
            out.append((k, self.tg_gan(k), self.tg_zhi(k)))
        return out

    # ---- 오행 ----
    def pct_sorted(self):
        return sorted(EL_ORDER, key=lambda e: -self.counts[e])

    def strong_el(self):
        return self.pct_sorted()[0]

    def weak_el(self):
        return self.pct_sorted()[-1]

    def has(self, el):
        return self.counts[el] > 0

    # ---- 신살 ----
    def sinsal_names(self):
        return [s["name"] for s in self.sinsal]

    def sinsal_at(self, pos):
        return [s for s in self.sinsal if s["where"].startswith(pos)]

    # ---- 세운/월운 ----
    def sewoon(self, year):
        y = self.data["years"].get(year)
        if not y:
            return None
        return y

    def months(self, year):
        return self.data["months"][year]

    def days(self):
        return self.data["days"]

    # ---- 나이 ----
    def age_at(self, year):
        return year - self.inp["year"]


# ────────────────────────────── 페이지 조립 ──────────────────────────────
class Book:
    def __init__(self, title, footer_left, subtitle="", css_extra=""):
        self.title = title
        self.subtitle = subtitle
        self.footer_left = footer_left
        self.pages = []            # (id, factory)
        self.css_extra = css_extra

    def add(self, pid, factory):
        self.pages.append((pid, factory))

    def blank(self, pid="blank"):
        self.add(pid, lambda n, total: '<section class="page blank"></section>')

    def numbers(self):
        return {pid: i + 1 for i, (pid, _) in enumerate(self.pages)}

    def render(self, toc_factory=None):
        total = len(self.pages)
        num = self.numbers()
        out = []
        for pid, f in self.pages:
            out.append(f(num.get(pid), total) if callable(f) else f)
        return "".join(out), total, num

    def html(self, body):
        css = (ROOT / "report" / "report.css").read_text(encoding="utf-8")
        css2 = (ROOT / "tools" / "book_style.css").read_text(encoding="utf-8")
        return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><title>{self.title}</title>
<style>{css}
{css2}
{self.css_extra}</style></head><body>
{body}
</body></html>"""


def head(no, part, title):
    return (f'<div class="hd"><div class="hd-l"><span class="hd-p">{part}</span>'
            f'<span class="hd-t">{title}</span></div><div class="hd-n">{no:02d}</div></div>')


def foot(no, left, total=""):
    r = f'{no:02d}' + (f' / {total:02d}' if total else '')
    return f'<div class="ft"><span>{left}</span><span>{r}</span></div>'


def page(no, part, title, body, dark=False, left="", total=None):
    cls = "page dark" if dark else "page"
    return (f'<section class="{cls}">{head(no, part, title)}'
            f'<div class="body2">{body}</div>{foot(no, left, total or "")}</section>')


def part_opener(no, roman, kicker, title, desc, items, left=""):
    lis = "".join(f'<div><b>{i+1:02d}</b><span>{t}</span></div>' for i, t in enumerate(items))
    return f"""<section class="page dark part">
  <div class="part-in"></div>
  <div class="grid-bg"></div>
  <div class="part-no">{roman}</div>
  <div class="part-k">{kicker}</div>
  <div class="part-t">{title}</div>
  <div class="part-d">{desc}</div>
  <div class="part-list">{lis}</div>
  <div class="part-foot">{left or 'DAEWOON DOCTOR · 대운박사'}</div>
</section>"""


def cover(no, kicker, title_html, dek, name_html, meta, seal_text="大運", top_right="FORTUNE REPORT",
          edition=""):
    return f"""<section class="page dark cover">
  <div class="cover-frame"></div>
  <div class="cover-wm">運</div>
  <div class="cover-top">
    <div class="brand"><span class="seal">{seal_text}</span><span class="brand-t">대운박사 · DAEWOON DOCTOR</span></div>
    <div class="cover-top-r">{top_right}</div>
  </div>
  <div class="cov-label">
    <div class="kicker light">{kicker}</div>
    <h1 class="cov-h1">{title_html}</h1>
    <div class="cov-rule"></div>
    <p class="cov-dek">{dek}</p>
  </div>
  <div class="cv-badge"><span>{edition or 'DEEP READING EDITION'}</span></div>
  <div class="cov-bottom">
    <div>
      <div class="cov-name">{name_html}</div>
      <div class="cov-meta">{meta}</div>
    </div>
    <div class="cov-mark"><b>大運博士</b>DAEWOON DOCTOR<br>PRIVATE EDITION</div>
  </div>
</section>"""


# ────────────────────────────── SVG ──────────────────────────────
def radar_svg(chart, w=250, h=228):
    pct = chart.pct
    cx, cy, R = 120, 112, 80
    out = [f'<svg viewBox="0 0 {w} {h}" class="radar">']
    for r in (0.25, 0.5, 0.75, 1.0):
        pts = []
        for i in range(5):
            a = math.radians(-90 + i * 72)
            pts.append(f"{cx + R*r*math.cos(a):.1f},{cy + R*r*math.sin(a):.1f}")
        op = 0.18 if r == 1.0 else 0.09
        out.append(f'<polygon points="{" ".join(pts)}" fill="none" stroke="rgba(20,22,26,{op})" stroke-width="0.6"/>')
    for i in range(5):
        a = math.radians(-90 + i * 72)
        out.append(f'<line x1="{cx}" y1="{cy}" x2="{cx+R*math.cos(a):.1f}" y2="{cy+R*math.sin(a):.1f}" stroke="rgba(20,22,26,0.09)" stroke-width="0.6"/>')
    pts = []
    for i, e in enumerate(EL_ORDER):
        a = math.radians(-90 + i * 72)
        v = max(pct[e], 1.5) / 100 * R
        pts.append(f"{cx + v*math.cos(a):.2f},{cy + v*math.sin(a):.2f}")
    out.append(f'<polygon points="{" ".join(pts)}" fill="rgba(200,169,106,0.22)" stroke="#8C7440" stroke-width="1.2" stroke-linejoin="round"/>')
    for i, e in enumerate(EL_ORDER):
        a = math.radians(-90 + i * 72)
        v = max(pct[e], 1.5) / 100 * R
        out.append(f'<circle cx="{cx+v*math.cos(a):.1f}" cy="{cy+v*math.sin(a):.1f}" r="2.6" fill="{EL_C[e]}"/>')
    for i, e in enumerate(EL_ORDER):
        a = math.radians(-90 + i * 72)
        lx, ly = cx + (R + 28) * math.cos(a), cy + (R + 28) * math.sin(a)
        out.append(f'<text x="{lx:.1f}" y="{ly+2:.1f}" text-anchor="middle" class="rd-l">{EL_H[e]}</text>')
        out.append(f'<text x="{lx:.1f}" y="{ly+15:.1f}" text-anchor="middle" class="rd-v">{pct[e]:.1f}%</text>')
    out.append("</svg>")
    return "".join(out)


def gauge_svg(score, size=108):
    cx = cy = size / 2
    R = size / 2 - 8
    circ = 2 * math.pi * R
    dash = circ * min(score, 100) / 100
    return ('<svg viewBox="0 0 %d %d" class="gauge" style="width:%dmm;height:%dmm">' % (size, size, size * .2646, size * .2646) +
            '<defs><linearGradient id="gg2" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0" stop-color="#C8A96A"/><stop offset="1" stop-color="#EBD9AE"/></linearGradient></defs>'
            f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="rgba(255,255,255,.10)" stroke-width="2"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="url(#gg2)" stroke-width="3.6" stroke-linecap="round" '
            f'stroke-dasharray="{dash:.1f} {circ:.1f}" transform="rotate(-90 {cx} {cy})"/></svg>')


def bars_svg(vals, labels, width=210, height=64, hi=-1):
    """간단 막대 그래프"""
    n = len(vals)
    lo, hi_v = min(vals), max(vals)
    span = max(hi_v - lo, 1)
    bw = width / n
    out = [f'<svg viewBox="0 0 {width} {height}" style="width:100%;height:auto">']
    out.append(f'<line x1="0" y1="{height-0.5}" x2="{width}" y2="{height-0.5}" stroke="rgba(20,22,26,.14)" stroke-width=".6"/>')
    for i, v in enumerate(vals):
        h = 6 + (v - lo) / span * (height - 16)
        x = i * bw + bw * 0.22
        col = "#A8544A" if i == hi else "#C8A96A"
        out.append(f'<rect x="{x:.1f}" y="{height-1-h:.1f}" width="{bw*0.56:.1f}" height="{h:.1f}" rx=".8" fill="{col}" opacity="{0.95 if i==hi else 0.8}"/>')
        out.append(f'<text x="{i*bw+bw*0.5:.1f}" y="{height-4:.1f}" text-anchor="middle" style="font-size:5.2px;fill:#9A9E9F">{labels[i]}</text>')
    out.append("</svg>")
    return "".join(out)


# ────────────────────────────── 렌더 ──────────────────────────────
def render(html_path, pdf_path):
    from playwright.sync_api import sync_playwright
    B.setup_env()
    with sync_playwright() as p:
        b = B.launch_chromium(p)
        pg = b.new_page(viewport={"width": 1240, "height": 1754})
        pg.goto("file://" + str(pathlib.Path(html_path).resolve()))
        pg.wait_for_timeout(700)
        pg.emulate_media(media="print")
        pg.pdf(path=str(pdf_path), format="A4", print_background=True,
               margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
               prefer_css_page_size=True)
        b.close()


def BUILD_FONTS():
    return B.BUILD / "fonts.conf"


def check_overflow(html_path, limit_mm=14):
    """각 페이지에서 내용이 하단 여백(푸터 자리)을 침범했는지 검사."""
    from playwright.sync_api import sync_playwright
    B.setup_env()
    with sync_playwright() as p:
        b = B.launch_chromium(p)
        pg = b.new_page(viewport={"width": 794, "height": 1123})
        pg.goto("file://" + str(pathlib.Path(html_path).resolve()))
        pg.wait_for_timeout(600)
        pg.emulate_media(media="print")
        res = pg.evaluate("""(limitMm) => {
          const mm = 96/25.4; const out = [];
          const pages = [...document.querySelectorAll('.page')];
          pages.forEach((pg, i) => {
            const pr = pg.getBoundingClientRect();
            let maxb = -1e9, worst = '';
            pg.querySelectorAll('.body2 *, .body2, .part-d, .part-list, .cov-dek').forEach(el => {
              const cs = getComputedStyle(el);
              if (cs.position === 'absolute' || cs.position === 'fixed') return;
              const r = el.getBoundingClientRect();
              if (r.height === 0) return;
              if (r.bottom > maxb) { maxb = r.bottom; worst = el.className || el.tagName; }
            });
            const over = (maxb - (pr.bottom - limitMm*mm)) / mm;
            out.push({page: i+1, over: Math.round(over*10)/10, worst: String(worst).slice(0,60)});
          });
          return out;
        }""", limit_mm)
        b.close()
    return res


def png_pages(pdf_path, pages, out_dir, prefix, dpi=110):
    import pymupdf
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(str(pdf_path))
    paths = []
    for pno in pages:
        if pno < 1 or pno > doc.page_count:
            continue
        pix = doc[pno - 1].get_pixmap(dpi=dpi)
        p = out_dir / f"{prefix}-p{pno:03d}.png"
        pix.save(str(p))
        paths.append(str(p))
    return paths, doc.page_count
