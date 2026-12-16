#!/usr/bin/env python3
"""관심 분야 4종(재물·직장·연애·건강) 카테고리 기능 검증 + 모바일 스크린샷.

확인 항목
  1. 입력 폼에 카테고리 칩 4개(재물 · 사업운 기본 선택 / 직장 · 이직운 / 연애 · 궁합운 / 건강 · 2027 총운)
  2. 칩을 바꾸면 히어로·브랜드·메인 CTA 문구가 연동
  3. 4개 카테고리 각각 제출 → 결과 화면의 점수·표지·04 세운·2027 포인트·05 세 줄 요약이
     실제로 달라지고, 모두 원국/오행/십성/2027 세운 데이터에서 계산됨
  4. 연애 · 궁합운 선택 시 하단 추천 CTA가 2인 정밀 궁합(120P+)을 부각(주버튼 · 안내 · 상품 리본)
  5. 390px 모바일 스크린샷 저장

사용
  python3 tools/verify_categories.py --file miniapp/index.html --prefix local
  python3 tools/verify_categories.py --miniapp --prefix miniapp     # 배포본 pull 후 검사
  python3 tools/verify_categories.py --url https://kypark61.github.io/daewoon/ --prefix live
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT.parent.parent
APP_ID = "05d2d20e-f9b0-498c-bedd-3cfd57ef10d2"
TARGET = ROOT / "_deployed_check.html"
KAKAO = "https://pf.kakao.com/_FTqDX"
CATS = ["wealth", "career", "love", "health"]
EXPECT = {
    "wealth": {
        "cta": "내 재물·사업운 확인하기",
        "score_label": "2027 재물 지수",
        "hero": "어디로 흐르는지",
        "summary_label": "돈이 새는 포인트",
        "year_part": "재물 기운",
        "lock_order": "basic",
    },
    "career": {
        "cta": "내 직장·이직운 확인하기",
        "score_label": "2027 직장·이직 지수",
        "hero": "어떻게 바뀌는지",
        "summary_label": "일터에서 조심할 포인트",
        "year_part": "일의 기운",
        "lock_order": "basic",
    },
    "love": {
        "cta": "내 연애·궁합운 확인하기",
        "score_label": "2027 인연 지수",
        "hero": "어디에 있는지",
        "summary_label": "관계에서 조심할 포인트",
        "year_part": "인연의 기운",
        "lock_order": "gunghap",
    },
    "health": {
        "cta": "내 건강·2027 총운 확인하기",
        "score_label": "2027 건강·총운 지수",
        "hero": "어떻게 흐르는지",
        "summary_label": "몸이 약해지기 쉬운 포인트",
        "year_part": "몸과 총운의 기운",
        "lock_order": "basic",
    },
}
CHIP_TEXTS = ["재물 · 사업운", "직장 · 이직운", "연애 · 궁합운", "건강 · 2027 총운"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", help="검사할 로컬 html (miniapp/index.html 등)")
    ap.add_argument("--miniapp", action="store_true", help="배포된 미니앱을 pull 해서 검사")
    ap.add_argument("--url", help="라이브 URL 검사")
    ap.add_argument("--prefix", default="cat", help="스크린샷 파일 접두사")
    ap.add_argument("--shot", help="스크린샷 디렉터리 (기본 browser/saju-cat)")
    args = ap.parse_args()

    if args.url:
        url = args.url
    elif args.file:
        url = "file://" + str((ROOT / args.file).resolve())
    else:
        args.miniapp = True
        url = None

    if args.miniapp:
        subprocess.run(["mini-app", "pull", APP_ID, "--out", str(TARGET.relative_to(WORK)), "--force"],
                       check=True, cwd=str(WORK))
        url = "file://" + str(TARGET)
        print("대상: 배포본 미니앱 pull →", TARGET.relative_to(WORK))
    else:
        print("대상:", url)

    os.environ.setdefault("LD_LIBRARY_PATH",
                          f"{WORK}/.sysroot/usr/lib/x86_64-linux-gnu:{WORK}/.sysroot/lib/x86_64-linux-gnu")
    os.environ.setdefault("FONTCONFIG_FILE", str(WORK / ".apt" / "fonts.conf"))
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(WORK / ".pw"))
    from playwright.sync_api import sync_playwright

    exe = str(WORK / ".pw/chromium_headless_shell-1259/chrome-headless-shell-linux64/chrome-headless-shell")
    shot_dir = pathlib.Path(args.shot) if args.shot else (WORK / "browser" / "saju-cat")
    if not shot_dir.is_absolute():
        shot_dir = WORK / shot_dir
    shot_dir.mkdir(parents=True, exist_ok=True)
    pfx = args.prefix

    errors, fails = [], []
    ui = {}
    engine = None
    chips = None

    def expect(cond, msg):
        if not cond:
            fails.append(msg)

    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=exe)
        ctx = b.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR",
                            device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        resp = pg.goto(url, wait_until="networkidle" if url.startswith("http") else "load", timeout=60000)
        status = resp.status if resp else None
        pg.wait_for_timeout(900)
        pg.add_style_tag(content="html{scroll-behavior:auto !important}")

        chips = pg.evaluate("""() => {
            const labels = [...document.querySelectorAll('.cat-chip span')].map(e => e.innerText.trim());
            const inputs = [...document.querySelectorAll('input[name="category"]')].map(e => e.value);
            const checked = document.querySelector('input[name="category"]:checked');
            return {labels, inputs, checked: checked ? checked.value : null,
                    count: document.querySelectorAll('.cat-chip').length};
        }""")
        pg.screenshot(path=str(shot_dir / f"{pfx}-00-input-default.png"))

        pg.select_option("#f-year", "1990")
        pg.select_option("#f-month", "6")
        pg.select_option("#f-day", "24")
        pg.select_option("#f-time", "12")

        for cat in CATS:
            ex = EXPECT[cat]
            pg.locator(f'input[name="category"][value="{cat}"]').check(force=True)
            pg.wait_for_timeout(220)
            head_state = pg.evaluate("""() => ({
                checked: (document.querySelector('input[name="category"]:checked') || {}).value || null,
                cta: (document.querySelector('#submit-label') || {}).textContent || '',
                heroT1: (document.querySelector('#hero-t1') || {}).textContent || '',
                heroT2: (document.querySelector('#hero-t2') || {}).textContent || '',
                brand: (document.querySelector('#brand-mode') || {}).textContent || '',
                loadStep: (document.querySelector('#load-step-last') || {}).textContent || ''
            })""")
            expect(head_state["checked"] == cat, f"[{cat}] 칩 선택 안 됨")
            expect(head_state["cta"] == ex["cta"], f"[{cat}] CTA 문구 불일치: {head_state['cta']}")
            expect(ex["hero"] in head_state["heroT2"], f"[{cat}] 히어로 타이틀 불일치: {head_state['heroT2']}")

            pg.evaluate("window.scrollTo(0, 0)")
            pg.wait_for_timeout(150)
            pg.screenshot(path=str(shot_dir / f"{pfx}-{cat}-01-input.png"))

            pg.click("#submit-btn")
            pg.wait_for_selector("#screen-report.is-active", timeout=8000)
            pg.wait_for_timeout(700)

            data = pg.evaluate("""() => {
                const q = s => document.querySelector(s);
                const qa = s => [...document.querySelectorAll(s)];
                const txt = e => e ? e.innerText.replace(/\\s+/g, ' ').trim() : null;
                const secTitles = qa('.report .sec-title').map(e => e.innerText.trim());
                return {
                    coverKicker: txt(q('.cover .kicker')),
                    coverTitle: txt(q('.cover-title')),
                    coverMeta: txt(q('.cover-meta')),
                    score: Number((q('.score-num strong') || {}).textContent || 0),
                    scoreLabel: txt(q('.score-info .s-label')),
                    scoreValue: txt(q('.score-info .s-value')),
                    yearTitle: secTitles[3] || null,
                    yearBody: txt(q('.year-body')),
                    pointsHeader: txt(q('.yp-k')),
                    points: qa('.yp-list li').map(e => e.innerText.replace(/\\s+/g, ' ').trim()),
                    summaryHead: secTitles[4] || null,
                    summaryLabels: qa('.sum-title').map(e => e.innerText.trim()),
                    keywords: qa('.kw').map(e => e.innerText.trim()),
                    leak: qa('.summary .sum-item:nth-child(2) .bullets li').map(e => e.innerText.trim()),
                    earn: qa('.summary .sum-item:nth-child(3) .bullets li').map(e => e.innerText.trim()),
                    notes: qa('.note-box .note').map(e => e.innerText.replace(/\\s+/g, ' ').trim()),
                    lockSub: txt(q('.lock-sub')),
                    lockLoss: txt(q('.lock-loss')),
                    lockHint: txt(q('.lock-gunghap-hint')),
                    lockBtns: qa('.lock-cta .btn').map(a => ({order: a.dataset.order, cls: a.className,
                        text: a.innerText.replace(/\\s+/g, ' ').trim(), href: a.getAttribute('href')})),
                    ribbons: qa('.prod-ribbon').map(e => e.innerText.replace(/\\s+/g, ' ').trim()),
                    cardCount: qa('.prod-card').length,
                    prodCtas: qa('.prod-card a.btn').map(a => ({href: a.getAttribute('href'), target: a.getAttribute('target')})),
                    calBars: qa('.cal-cell .c-bar i').map(e => e.style.height),
                    calScores: qa('.cal-cell .c-v').map(e => e.textContent.trim()),
                    sharePreview: txt(q('#copy-preview')),
                    tbNote: txt(q('#tb-note')),
                };
            }""")
            data["ctaOnInput"] = head_state["cta"]
            data["heroT2"] = head_state["heroT2"]
            data["brand"] = head_state["brand"]
            data["loadStep"] = head_state["loadStep"]
            ui[cat] = data

            expect(data["scoreLabel"] == ex["score_label"], f"[{cat}] 점수 라벨 불일치: {data['scoreLabel']}")
            expect(ex["summary_label"] in data["summaryLabels"], f"[{cat}] 세 줄 요약 제목 불일치: {data['summaryLabels']}")
            expect(ex["year_part"] in (data["yearTitle"] or ""), f"[{cat}] 04 세운 제목 불일치: {data['yearTitle']}")
            expect(len(data["points"]) == 3, f"[{cat}] 2027 포인트 3개 아님: {len(data['points'])}")
            expect(len(data["keywords"]) == 3, f"[{cat}] 키워드 3개 아님: {data['keywords']}")
            expect(len(data["leak"]) == 3, f"[{cat}] 주의 포인트 3개 아님: {data['leak']}")
            expect(len(data["earn"]) == 3, f"[{cat}] 스타일 3개 아님: {data['earn']}")
            expect(data["cardCount"] == 3, f"[{cat}] 상품 카드 3개 아님: {data['cardCount']}")
            expect(data["lockBtns"] and data["lockBtns"][0]["order"] == ex["lock_order"],
                   f"[{cat}] 잠금 CTA 주버튼 불일치: {data['lockBtns'][:1]}")
            for c in data["prodCtas"]:
                expect(c["href"] == KAKAO and c["target"] == "_blank", f"[{cat}] 상품 주문 링크 이상: {c}")

            if cat == "love":
                expect(data["lockHint"] and "2인 정밀 궁합 (120P+)" in data["lockHint"], "[love] 궁합 안내 박스 없음")
                expect("2인 정밀 궁합" in data["lockBtns"][0]["text"] and data["lockBtns"][0]["order"] == "gunghap",
                       "[love] 주버튼이 2인 정밀 궁합이 아님")
                expect(any("연애 · 궁합운" in r for r in data["ribbons"]), "[love] 상품 리본에 궁합 안내 없음")
                expect("2인 정밀 궁합 (120P+)" in (data["points"][2] or ""), "[love] 2027 포인트에 궁합 안내 없음")
            else:
                expect(not data["lockHint"], f"[{cat}] 궁합 안내가 남아 있음")

            # ---- 모바일 스크린샷 ----
            pg.evaluate("window.scrollTo(0, 0)")
            pg.wait_for_timeout(450)
            pg.screenshot(path=str(shot_dir / f"{pfx}-{cat}-02-cover.png"))

            pg.evaluate("() => document.querySelector('.year-points').scrollIntoView({block:'center'})")
            pg.wait_for_timeout(450)
            pg.screenshot(path=str(shot_dir / f"{pfx}-{cat}-03-year-points.png"))

            pg.evaluate("() => document.querySelector('.summary').scrollIntoView({block:'center'})")
            pg.wait_for_timeout(450)
            pg.screenshot(path=str(shot_dir / f"{pfx}-{cat}-04-summary.png"))

            if cat == "love":
                pg.evaluate("() => document.querySelector('.lock-cta').scrollIntoView({block:'center'})")
                pg.wait_for_timeout(450)
                pg.screenshot(path=str(shot_dir / f"{pfx}-love-05-lock-cta.png"))
                pg.evaluate("() => document.querySelectorAll('.prod-card')[2].scrollIntoView({block:'center'})")
                pg.wait_for_timeout(450)
                pg.screenshot(path=str(shot_dir / f"{pfx}-love-06-gunghap-card.png"))

            pg.evaluate("window.scrollTo(0, 0)")
            pg.click("#again-btn")
            pg.wait_for_selector("#screen-input.is-active", timeout=5000)
            pg.wait_for_timeout(250)

        # ---- 엔진 데이터 기반 검증 (여러 생년월일·성별) ----
        engine = pg.evaluate("""() => {
            const cats = ['wealth', 'career', 'love', 'health'];
            const cases = [
                {label: 'm1990', inp: {year:1990, month:6, day:24, hour:12, minute:0, unknownTime:false, gender:'m'}},
                {label: 'f1995', inp: {year:1995, month:3, day:8, hour:8, minute:0, unknownTime:false, gender:'f'}},
                {label: 'm1985', inp: {year:1985, month:11, day:2, hour:null, minute:0, unknownTime:true, gender:'m'}}
            ];
            const pack = (r, k) => {
                const it = window.__saju.interpret(r, k);
                return {score: it.score, label: it.scoreLabel, head: it.head, keywords: it.keywords,
                        leak: it.leak, earn: it.earn, points: it.points, summary: it.summary,
                        months: it.months.map(m => m.score), notes: it.notes, spouse: it.category};
            };
            const out = cases.map(c => {
                const r = window.__saju.compute(c.inp);
                const o = {};
                for (const k of cats) o[k] = pack(r, k);
                return {label: c.label, pillars: [r.pillars.year, r.pillars.month, r.pillars.day].map(p => p.stem.h + p.branch.h).join(' '),
                        groups: r.groups, counts: r.counts, out: o};
            });
            // 같은 생년월일의 남/여 연애운 비교
            const rm = window.__saju.compute({year:1995, month:3, day:8, hour:8, minute:0, unknownTime:false, gender:'m'});
            const rf = window.__saju.compute({year:1995, month:3, day:8, hour:8, minute:0, unknownTime:false, gender:'f'});
            const loveM = window.__saju.interpret(rm, 'love');
            const loveF = window.__saju.interpret(rf, 'love');
            return {cases: out, loveGender: {m: {score: loveM.score, head: loveM.head, summary: loveM.summary},
                                             f: {score: loveF.score, head: loveF.head, summary: loveF.summary}},
                    selfTest: window.__saju.selfTest()};
        }""")
        b.close()

    # ---- 판정: 콘솔/엔진 ----
    if args.url and status != 200:
        fails.append(f"HTTP {status}")
    if errors:
        fails.append(f"콘솔/페이지 에러: {errors}")
    bad_test = [t for t in engine["selfTest"] if not t["ok"]]
    if bad_test:
        fails.append(f"만세력 selfTest 실패: {bad_test}")

    # ---- 판정: 칩 ----
    expect(chips and chips["count"] == 4, f"카테고리 칩이 4개가 아님: {chips}")
    if chips:
        for i, t in enumerate(CHIP_TEXTS):
            expect(t in chips["labels"][i] if i < len(chips["labels"]) else False,
                   f"칩 문구 불일치 {i}: {chips['labels'][i:i+1]}")
        expect(chips["checked"] == "wealth", f"기본 선택이 재물·사업운이 아님: {chips['checked']}")

    # ---- 판정: 카테고리 간 실제 차이 ----
    scores = [ui[c]["score"] for c in CATS]
    heads = [ui[c]["summaryHead"] for c in CATS]
    bodies = [ui[c]["yearBody"] for c in CATS]
    kw_sets = [tuple(ui[c]["keywords"]) for c in CATS]
    leak_sets = [tuple(ui[c]["leak"]) for c in CATS]
    earn_sets = [tuple(ui[c]["earn"]) for c in CATS]
    point_sets = [tuple(ui[c]["points"]) for c in CATS]
    cal_sets = [tuple(ui[c]["calBars"]) for c in CATS]
    expect(len(set(scores)) >= 2, f"카테고리 점수가 모두 같음: {scores}")
    expect(len(set(heads)) == 4, f"카테고리 05 제목이 겹침: {heads}")
    expect(len(set(bodies)) == 4, "카테고리 04 세운 해석이 겹침")
    expect(len(set(kw_sets)) == 4, f"카테고리 키워드가 겹침: {kw_sets}")
    expect(len(set(leak_sets)) == 4, f"카테고리 주의 포인트가 겹침: {leak_sets}")
    expect(len(set(earn_sets)) == 4, f"카테고리 스타일이 겹침: {earn_sets}")
    expect(len(set(point_sets)) == 4, "카테고리 2027 포인트가 겹침")
    expect(len(set(cal_sets)) >= 3, f"카테고리별 12개월 점수 패턴이 거의 같음: {len(set(cal_sets))}")
    for c in CATS:
        expect(EXPECT[c]["cta"].split("확인")[0].replace("내 ", "") in ui[c]["sharePreview"],
               f"[{c}] 공유 문구에 분야 표시 없음")

    # ---- 판정: 엔진(여러 원국·성별) ----
    for case in engine["cases"]:
        outs = case["out"]
        for k in CATS:
            o = outs[k]
            expect(48 <= o["score"] <= 95, f"[{case['label']}/{k}] 점수 범위 밖: {o['score']}")
            expect(len(o["keywords"]) == 3 and len(o["leak"]) == 3 and len(o["earn"]) == 3 and len(o["points"]) == 3,
                   f"[{case['label']}/{k}] 세 줄/포인트 항목 수 부족")
            expect(len(o["months"]) == 12 and all(42 <= s <= 96 for s in o["months"]),
                   f"[{case['label']}/{k}] 월운 12개 아님/범위 밖")
        expect(len({outs[k]["head"] for k in CATS}) >= 2, f"[{case['label']}] 카테고리 제목이 모두 같음")
        expect(len({tuple(outs[k]["keywords"]) for k in CATS}) >= 3, f"[{case['label']}] 카테고리 키워드가 너무 겹침")
        expect(len({tuple(outs[k]["months"]) for k in CATS}) >= 3, f"[{case['label']}] 카테고리 월운이 너무 겹침")
        for k in ("career", "love", "health"):
            expect(outs[k]["months"] != outs["wealth"]["months"], f"[{case['label']}/{k}] 월운이 재물운과 같음")
            expect(outs[k]["summary"] != outs["wealth"]["summary"], f"[{case['label']}/{k}] 해석이 재물운과 같음")

    c1990 = next(c for c in engine["cases"] if c["label"] == "m1990")
    expect("육합" in c1990["out"]["career"]["summary"], "1990-06-24 직장운: 월지 午–未 육합 반영 안 됨")
    expect("관성 3개" in c1990["out"]["career"]["summary"], "1990-06-24 직장운: 관성 개수 반영 안 됨")
    expect("화(火)가 3개" in c1990["out"]["health"]["summary"], "1990-06-24 건강운: 오행 분포 반영 안 됨")
    expect("열이 넘치는 해" in c1990["out"]["health"]["head"], "1990-06-24 건강운: 화 과다 판정 안 됨")
    cf = next(c for c in engine["cases"] if c["label"] == "f1995")
    expect("형" in cf["out"]["love"]["summary"] and "관성(官星)" in cf["out"]["love"]["summary"],
           "1995-03-08 여성 연애운: 배우자궁 戌–未 형 / 인연 별 관성 반영 안 됨")
    lg = engine["loveGender"]
    expect(lg["m"]["summary"] != lg["f"]["summary"], "같은 원국의 남/여 연애운 해석이 같음 (인연 별 미구분)")
    expect("재성(財星)" in lg["m"]["summary"] and "관성(官星)" in lg["f"]["summary"],
           "남/여 인연 별(재성/관성) 구분 안 됨")

    summary = {
        "target": url, "http_status": status,
        "chips": chips,
        "categories": {c: {
            "cta": ui[c]["ctaOnInput"], "heroT2": ui[c]["heroT2"], "brand": ui[c]["brand"],
            "score": ui[c]["score"], "scoreLabel": ui[c]["scoreLabel"], "scoreValue": ui[c]["scoreValue"],
            "coverTitle": ui[c]["coverTitle"], "yearTitle": ui[c]["yearTitle"],
            "summaryHead": ui[c]["summaryHead"], "summaryLabels": ui[c]["summaryLabels"],
            "keywords": ui[c]["keywords"], "points": ui[c]["points"],
            "leak": ui[c]["leak"], "earn": ui[c]["earn"],
            "lockFirst": ui[c]["lockBtns"][0] if ui[c]["lockBtns"] else None,
            "lockHint": ui[c]["lockHint"], "ribbons": ui[c]["ribbons"],
        } for c in CATS},
        "engine_cases": {c["label"]: {k: {"score": c["out"][k]["score"], "head": c["out"][k]["head"]} for k in CATS}
                         for c in engine["cases"]},
        "loveGender": {g: {"score": lg[g]["score"], "head": lg[g]["head"]} for g in ("m", "f")},
        "consoleErrors": errors,
        "screenshots": str(shot_dir),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print("\n판정:", "통과" if not fails else "실패")
    for f in fails:
        print(" -", f)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
