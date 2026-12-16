# 대운박사 · 2027 정미년 사주 웹앱

운영: 대운컴퍼니 (대표 박경철 · 사업자등록번호 610-51-01171)
라이브: https://kypark61.github.io/daewoon/ · 문의: 카카오톡 채널 `대운박사` https://pf.kakao.com/_FTqDX

## 구성

- `index.html` — 배포용 단일 HTML (만세력 엔진 내장, 외부 API 없음). **`src/`를 고친 뒤 `python3 tools/build.py`로 생성**한다.
- `src/` — 웹앱 원본 소스 (`engine.js` 만세력·분야별 해석, `data.js` 문구 데이터, `app.js` UI, `body.html`, `styles.css`, `jeolgi.js`)
- `tools/` — 빌드(`build.py`, `build_miniapp.py`, `build_jeolgi.py`), PDF 엔진 브리지(`saju_bridge.py`, `book_common.py`), 검증 스크립트(`verify_*.py`)
- `report/` — 9,900원 15P 리포트 PDF 생성기 (`build_report.py`, `report.css`, 생성본 `report.html`)
- `CLAUDE.md` — 구조·수정 포인트·빌드·PDF 생성기·향후 결제(Vercel + 포트원/토스페이먼츠) 확장 스펙

## 빠른 명령

```bash
python3 tools/build.py            # src → index.html
python3 report/build_report.py    # 15P 샘플 PDF 생성 (Playwright + Chromium 필요)
```

자세한 내용과 주의사항(사업자 정보·9,900원·3종 상품 구조 유지, 카톡 채널 비즈 심사)은 `CLAUDE.md`를 먼저 읽는다.
