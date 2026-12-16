#!/usr/bin/env python3
"""index.html(배포용, 외부 폰트 CDN 사용) → miniapp/index.html(피클 미니앱용) 변환.

미니앱은 네트워크가 막혀 있어 외부 폰트 링크가 로드되지 않고,
내장 폰트 이름(Hahmlet)을 쓰고 `<html data-wide>` 로 넓은 화면 레이아웃을 허용한다.

    python3 tools/build_miniapp.py          # 생성 (+현재 파일과 같은지 확인)
    python3 tools/build_miniapp.py --check  # 생성하지 않고 검사만

실행 결과가 기존 miniapp/index.html 과 다르면, 그 차이가 곧 이번 변경분이다.
"""
import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
DST = ROOT / "miniapp" / "index.html"

DROP_LINES = [
    '<link rel="preconnect" href="https://fonts.googleapis.com">',
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@300;400;500;600;700&display=swap">',
    '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">',
]


def build(text: str) -> str:
    out = []
    for line in text.split("\n"):
        if any(line.strip() == d for d in DROP_LINES):
            continue
        out.append(line)
    html = "\n".join(out)
    html = html.replace('<html lang="ko">', '<html lang="ko" data-wide>', 1)
    html = html.replace('--ff-serif: "Noto Serif KR", "Nanum Myeongjo"',
                        '--ff-serif: "Hahmlet", "Noto Serif KR", "Nanum Myeongjo"', 1)
    return html


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    new = build(SRC.read_text(encoding="utf-8"))
    cur = DST.read_text(encoding="utf-8") if DST.exists() else None

    if "fonts.googleapis.com" in new or "cdn.jsdelivr.net" in new:
        print("!! 외부 폰트 링크가 남아 있습니다")
        return 1
    if new.count("data-wide") == 0 or '"Hahmlet"' not in new:
        print("!! 미니앱 규칙(내장 폰트/data-wide)이 적용되지 않았습니다")
        return 1

    if new == cur:
        print(f"동일: {DST.relative_to(ROOT.parent.parent)} 는 이미 최신 ({len(new):,}자)")
        return 0

    print(f"차이: 기존 {len(cur or ''):,}자 → 새 {len(new):,}자")
    if args.check:
        return 2

    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_text(new, encoding="utf-8")
    print(f"작성: {DST.relative_to(ROOT.parent.parent)} ({len(new):,}자)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
