# Troubleshooting & Test Failure History

이 문서는 테스트 실패(Fail), 회귀(Regression) 원인 및 해결 조치 이력을 기록하는 프로젝트 전용 지식 베이스입니다.
경미한 문법 에러나 일회성 오타를 제외하고, 구조적/로직적 결함 및 디버깅 교훈을 기록합니다.

---

## 이력 (History)

## [2026-10-06] scraper.extract_article_content 반환 타입 불일치 (회귀 버그)

* **분류**: `[Project-Specific]`
* **테스트 타겟**: `SemNews/tests/test_scraper.py::test_extract_article_content`
* **실패 증상 (Error Summary)**:
  ```text
  AttributeError: 'tuple' object has no attribute 'startswith'
  SemNews/tests/test_scraper.py:17: in test_extract_article_content
      assert not content.startswith("Error:"), f"Extraction failed with: {content}"
  ```
* **근본 원인 (Root Cause)**:
  - 기사 본문 추출기(`extract_article_content`)가 대표 이미지 URL까지 함께 수집하도록 시그니처가 `tuple[str, str | None]`(본문, 이미지URL)으로 확장되었으나, 단위 테스트가 기존의 단일 `str` 반환값을 전제로 작성되어 있어 언패킹 누락에 따른 런타임 에러 발생.
* **해결 조치 (Resolution)**:
  - `SemNews/tests/test_scraper.py`에서 `content, img_url = extract_article_content(url)`로 튜플을 정상 언패킹하도록 수정하여 테스트 100% Pass 달성.
* **재발 방지 교훈 (Lesson & Invariant)**:
  - 핵심 비즈니스 로직의 반환 시그니처 변경 시, 호출처뿐만 아니라 모든 연관 테스트 케이스의 시그니처 정합성을 즉시 동기화해야 함.

## [2026-10-07] Python 3.14 / Tcl 9.0 환경 PyInstaller 패키징 시 _tcl_data 누락 결함

* **분류**: `[Universal-Candidate]`
* **실행 타겟**: `dist/반도체뉴스알리미.exe` (PyInstaller 런타임 훅 `pyi_rth__tkinter.py`)
* **실패 증상 (Error Summary)**:
  ```text
  Traceback (most recent call last):
    File "pyi_rth__tkinter.py", line 36, in <module>
    File "pyi_rth__tkinter.py", line 28, in _pyi_rthook
  FileNotFoundError: Tcl data directory "C:\Users\<USER>\AppData\Local\Temp\_MEI...\_tcl_data" not found.
  ```
* **근본 원인 (Root Cause)**:
  - Python 3.14.x에 탑재된 Tcl/Tk 9.0은 스크립트 라이브러리를 가상 파일시스템 zipfs(`//zipfs:/lib/tcl/tcl_library`)로 마운트하여 관리함.
  - PyInstaller 6.x의 Tcl/Tk 훅(`PyInstaller/utils/hooks/tcl_tk.py`)은 `tcl.eval("info library")` 경로가 일반 디렉토리일 것으로 가정하여 검사하므로 `//zipfs:...` 경로를 감지하지 못하고 `_tcl_data` 및 `_tk_data` 수집을 누락함.
  - 결과적으로 번들링된 실행 파일 압축 해제 위치(`sys._MEIPASS`)에 `_tcl_data` 디렉토리가 생성되지 않아 런타임 훅에서 `FileNotFoundError` 발생.
* **해결 조치 (Resolution)**:
  - [`반도체뉴스알리미.spec`](file:///c:/Project/Practice/python/SemNews/%EB%B0%98%EB%8F%84%EC%B2%B4%EB%89%B4%EC%8A%A4%EC%95%8C%EB%A6%AC%EB%AF%B8.spec) 상단에 전처리 스크립트를 추가하여 `sys.base_prefix/tcl`의 `libtcl*.zip`, `libtk*.zip`을 `build/tcl_extracted/`에 언팩.
  - 언팩된 `_tcl_data`, `_tk_data`를 `Analysis.datas`에 명시적으로 추가하여 exe 번들에 포함.
* **재발 방지 교훈 (Lesson & Invariant)**:
  - Python 3.14+ 및 Tcl/Tk 9.0 기반 Tkinter 애플리케이션을 PyInstaller로 패키징할 경우, 공식 훅의 zipfs 지원 전까지 spec 파일 레벨에서 `libtcl*.zip`/`libtk*.zip` 자동 압축 해제 및 `datas` 매핑 인젝션 패턴을 필수로 적용해야 함.
