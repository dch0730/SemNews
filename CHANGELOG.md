# Development History (Git Log Format)

이 파일은 `SemNews` 프로젝트의 주요 개발 변경 사항을 Git 커밋 로그 스타일로 기록하고 관리하는 문서입니다.

* **Commit**: 8ae6ed7
* **Author**: AI Agent
* **Date**: 2026-12-16
* **Category**: feat/fix/test/security
* **Message**: 주간 종합 리포트(Weekly) 및 슬랙(Slack) 일간 뉴스 자동 송부 기능 도입
  * [feat] 슬랙 Incoming Webhook 기반 일간 뉴스 자동/수동 발송 모듈 구현 (`slack.py`)
  * [feat] 로컬 기사 존재 시 크롤링을 건너뛰는 캐시 우선 전송 정책 및 기사 전체 상세 요약 분할(Chunking) 발송 지원 (`slack.py`)
  * [feat] 환경 설정 팝업 내 [슬랙 연동] 탭(Webhook URL 설정, 테스트 전송, 아침 스케줄러 자동 발송 연동) 신설 (`gui.py`)
  * [feat] 메인 화면 '선택 리포트 열기' 및 '보고서 확인하기' 클릭 시 슬랙 채널로도 송부할지 묻는 대화형 팝업 연동 (`gui.py`)
  * [refactor] 환경 설정의 중복 일간 뉴스 송부 UI를 제거하고 메인 화면 확인 팝업으로 단일화 (`gui.py`)
  * [feat] CLI 옵션(`--slack`, `--slack-webhook`) 추가로 터미널 및 자동화 스크립트 발송 지원 (`cli.py`)
  * [security] 슬랙 Webhook URL을 Windows DPAPI로 안전하게 암호화하여 저장 (`gui.py`, `security.py`)
  * [test] 슬랙 메시지 청크 분할 및 캐시 우선 전송 로직 단위 테스트 구축 (`test_slack.py`)
  * [feat] 과거 7일간 수집 기사를 통합 분석하는 주간 리포트 엔진 구현 (`weekly.py`)
  * [feat] Gemini AI 기반 주간 핵심 요약 및 카테고리별 동향 분석 리포트 생성 (`weekly.py`)
  * [feat] 환경 설정 팝업 내 [주간 요약] 탭 신설 및 금요일 자동 스케줄러 등록 지원 (`gui.py`, `schedule_weekly.bat`)
  * [fix] `extract_article_content` 튜플 반환값에 맞추어 단위 테스트 언패킹 수정 (`test_scraper.py`, `docs/TROUBLESHOOTING.md`)
  * [fix] Python 3.14/Tcl 9.0 zipfs 환경에서 PyInstaller 번들링 시 `_tcl_data` 누락 런타임 크래시 해결 및 spec 자동 언팩 인젝션 구현 (`반도체뉴스알리미.spec`, `docs/TROUBLESHOOTING.md`)
  * [test] 주간 요약 기능 및 Fallback 로직 검증 단위 테스트 구축 (`test_weekly.py`)
  * [refactor] 메인 화면에서 주간 버튼을 분리하여 일간 수집에 집중되도록 단순화하고, UI/마크다운 내 불필요한 이모지 제거 및 `pathlib.Path` 기반 절대 경로 리팩토링 (`gui.py`, `weekly.py`)
  * [build] PyInstaller 기반 `반도체뉴스알리미.exe` 최신 배포 바이너리 빌드 및 정상 구동 검증 완료 (`dist/반도체뉴스알리미.exe`)


* **Commit**: b1a2c3d
* **Author**: AI Agent
* **Date**: 2026-07-14
* **Category**: feat/security
* **Message**: Windows DPAPI 활용한 API Key 보안 저장 아키텍처 도입 및 마이그레이션 적용
  * [feat] `ctypes`를 통해 Windows `crypt32.dll`의 DPAPI(`CryptProtectData`/`CryptUnprotectData`)를 직접 호출하는 암복호화 도구 구현 (`security.py`)
  * [feat] GUI 실행 시 기존 평문 API 키를 자동 감지하여 암호화 포맷으로 업그레이드하는 자동 마이그레이션 기능 구현 (`gui.py`)
  * [feat] 설정 저장 시점에만 암호화를 적용하고, 메모리 내에서는 평문 데이터 상태를 유지하도록 `_save_config` 및 `_load_config` 개선 (`gui.py`)
  * [fix] 백엔드 모듈이 API 키를 읽을 때도 DPAPI 복호화를 거쳐 동작하도록 수집 및 요약기 로직 연동 (`ai_utils.py`)


* **Commit**: a9c8d7e
* **Author**: AI Agent
* **Date**: 2026-07-14
* **Category**: docs
* **Message**: 파이썬 프로젝트 환경(GUI, API, 보안 등)에 특화된 지역 에이전트 지침 고도화
  * [docs] `.agents/AGENTS.md`에 파이썬 GUI 개발 시 OS별 렌더링 파편화 방지 및 PyInstaller 패키징 대응을 위한 Base64 아이콘 내장 규정 추가
  * [docs] `google.genai` SDK 사용 강제 및 `tkinter` 람다 클로저 버그 방지 규칙 추가
  * [docs] BeautifulSoup 비구조화 HTML 본문 파싱 시 `.get_text(separator='\n')` 강제 사용 규정 명문화
  * [docs] 로컬 자격 증명(API Key 등) 평문 저장 금지 및 Windows DPAPI 우선 적용 보안 가이드 명문화


* **Commit**: a8b7c6d
* **Author**: AI Agent
* **Date**: 2026-07-14
* **Category**: feat/fix/refactor
* **Message**: 설정 UI 모던화, 구글 AI SDK 마이그레이션 및 예외 처리 버그 수정
  * [feat] 설정 버튼을 텍스트에서 Material Design 톱니바퀴 아이콘(Base64)과 캔버스 기반 알림 배지(API 연동 상태 표시)로 교체 (`gui.py`)
  * [refactor] 지원 종료된 `google.generativeai`를 최신 `google.genai` 패키지로 전면 마이그레이션 (`ai_utils.py`, `pyproject.toml`)
  * [feat] HTML 요약 리포트에 표시되는 AI 모델명을 고정 텍스트에서 동적 버전명(`Gemini Flash (2.x/3.x)`)으로 변경 (`summarize.py`)
  * [fix] `gui.py` 예외 처리(try-except) 블록에서 람다(lambda) 클로저 스코프 문제로 발생하던 `NameError: cannot access free variable 'e'` 런타임 에러 해결
  * [fix] 설정 뱃지 주변에 사각형 배경이 렌더링되던 스타일(TFrame) 매칭 오류 수정


* **Commit**: a7e4b9c
* **Author**: AI Agent
* **Date**: 2026-07-14
* **Category**: feat/fix
* **Message**: 기사 본문 추출 로직 고도화 및 불필요한 푸터 필터링 적용
  * [feat] 언론사 자체 기사 요약본(`.media_end_summary` 등) 추출 및 마크다운 인용구 형태로 강조하는 기능 추가
  * [feat] 기사 하단의 저작권, 발행인 정보 등 불필요한 보일러플레이트 텍스트 필터링 기능 추가
  * [fix] 네이버 뉴스 등에서 텍스트 노드가 태그 없이 노출되는 경우 본문을 누락하던 버그 해결 (줄바꿈 기반 구조화 파싱 적용)

---

* **Commit**: d4f8a9e
* **Author**: AI Agent
* **Date**: 2026-07-14
* **Category**: feat/fix
* **Message**: Gemini API 고도화, 429 에러 대응 및 이미지 수집 버그 수정
  * [feat] GUI 설정에서 API 키 저장 시 즉각적인 유효성 검증 기능 추가 (`gui.py`, `ai_utils.py`)
  * [fix] 단종된 Gemini 1.5 버전을 대체하여 2026년 기준 가용 모델(2.x/3.x)로 우선순위 재조정
  * [fix] API 호출 전 무조건 4초 대기하던 비효율 로직을 마지막 호출 시간 기반 스마트 대기로 개선
  * [feat] 크레딧 소진(429 에러) 감지 시 이후 기사부터 AI 요약을 자동 비활성화하고, HTML 리포트에 에러가 노출되지 않도록 숨김 처리 (`cli.py`)
  * [fix] 언론사 지연 로딩(Lazy-loading) 썸네일 수집 지원 및 `og:image` 메타 태그 폴백 로직 강화 (`scraper.py`)

---

* **Commit**: b9c0d32
* **Author**: AI Agent
* **Date**: 2026-07-03
* **Category**: docs
* **Message**: AGENTS.md 파일에 배포 및 패키징 관련 규칙(Retrospective) 추가
  * 작업 스케줄러 버그 해결 과정의 교훈을 바탕으로 PyInstaller 실행 경로(`sys.frozen`) 처리 지침 추가.
  * 윈도우 환경 배치 파일 동적 생성 시 한글 인코딩(`mbcs`) 처리 필수 규정 추가.

---

* **Commit**: a8f9c21
* **Author**: AI Agent
* **Date**: 2026-07-03
* **Category**: fix
* **Message**: 작업 스케줄러 등록 시 PyInstaller 실행 환경 경로 오류 및 한글 경로 인코딩 깨짐 문제 해결
  * `sys.frozen` 속성을 검사하여 패키징된 실행 파일(`sys.executable`) 경로를 올바르게 찾도록 수정.
  * 윈도우 작업 스케줄러(`cmd.exe`)가 한글 경로를 정상적으로 읽도록 `.bat` 파일 저장 인코딩을 `utf-8`에서 `mbcs`로 변경.
