# Money-cache

국내 리워드/출석/광고형 이벤트를 반자동으로 수집하고, 승인된 기회만 단일 운영자 환경에서 실행하기 위한 v1 서비스입니다.

## 구성

- FastAPI 제어 서버
- SQLAlchemy 2.0 + Alembic 스키마 관리
- 단일 운영자용 관리자 화면
- Playwright 기반 웹 커넥터 골격
- `scrcpy + adb/uiautomator dump` 기반 Android 로컬 러너

## v1 경계

- 지원: 승인된 URL/앱 진입점, 공식 출처 탐색, 실행 이력/증적 저장, 수동 takeover
- 미지원: CAPTCHA, OTP, 생체인증 자동화, 위치 조작, 만보기/센서 위조, 탐지 회피

## 빠른 시작

```bash
uv sync --extra dev --extra android
cp .env.example .env
uv run alembic upgrade head
uv run python -m money_cache serve
```

Android 앱 자동화는 로컬 PC에 `adb`와 [`scrcpy`](https://github.com/Genymobile/scrcpy) 가 설치되어 있고, USB 디버깅이 켜진 단일 Android 기기를 전제로 합니다.

기본 관리자 토큰은 `.env`의 `MONEY_CACHE_ADMIN_TOKEN`으로 제어합니다.

로컬 워커는 API가 떠 있는 상태에서 한 번 실행할 수 있습니다.

```bash
uv run python -m money_cache run-once \
  --base-url http://127.0.0.1:8000 \
  --admin-token "$MONEY_CACHE_ADMIN_TOKEN" \
  --device-name pixel-01 \
  --adb-serial emulator-5554 \
  --scrcpy-path /usr/local/bin/scrcpy \
  --scrcpy-arg=--stay-awake
```

## 테스트

```bash
uv run pytest -q
```

## 주요 경로

- `src/money_cache/api`: 제어 서버와 관리자 UI
- `src/money_cache/connectors`: 플랫폼별 커넥터 골격
- `src/money_cache/domain`: 분류, 승인, 스케줄 정책
- `src/money_cache/runner`: `scrcpy + adb` 제어 백엔드와 로컬 러너 프로토콜
- `tests`: API, 커넥터, 마이그레이션, 러너 테스트
