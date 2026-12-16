@echo off
chcp 65001 > nul
echo ===================================================
echo   KSIA 반도체 뉴스 주간 종합 리포트 자동화 등록
echo ===================================================
echo.

set "TASK_NAME=SemNewsWeeklySummary"
set "WORKSPACE_DIR=%~dp0"
set "PYTHON_EXE=%WORKSPACE_DIR%env\Scripts\python.exe"
set "MAIN_PY=%WORKSPACE_DIR%SemNews\src\semnews\__main__.py"

if not exist "%PYTHON_EXE%" (
    set "PYTHON_EXE=python"
)

echo 스케줄러에 등록할 명령어:
echo "%PYTHON_EXE%" "%MAIN_PY%" --weekly
echo.

echo 매주 금요일 18:00에 실행되도록 작업 스케줄러에 등록합니다.
echo 기존에 등록된 동일한 작업이 있다면 덮어씁니다.
pause

schtasks /create /tn "%TASK_NAME%" /tr "\"%PYTHON_EXE%\" \"%MAIN_PY%\" --weekly" /sc weekly /d FRI /st 18:00 /f

if %ERRORLEVEL% equ 0 (
    echo.
    echo [성공] 매주 금요일 오후 6시에 주간 리포트가 자동 생성되도록 예약되었습니다!
    echo 생성된 파일은 news_docs/ 폴더에서 확인할 수 있습니다.
) else (
    echo.
    echo [실패] 작업 스케줄러 등록에 실패했습니다. 관리자 권한으로 실행해 보세요.
)

echo.
pause
