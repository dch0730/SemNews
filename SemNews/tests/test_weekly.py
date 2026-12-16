from pathlib import Path
from semnews.weekly import generate_weekly_summary


def test_generate_weekly_summary_invalid_date(tmp_path):
    result = generate_weekly_summary(tmp_path, "invalid-date", use_ai=False)
    assert result is None


def test_generate_weekly_summary_no_articles(tmp_path):
    result = generate_weekly_summary(tmp_path, "2026-07-30", use_ai=False)
    assert result is None


def test_generate_weekly_summary_fallback_success(tmp_path):
    # 과거 7일 중 2개 날짜에 샘플 기사 작성
    # 2026-07-30 기준 7일: 2026-07-24 ~ 2026-07-30
    day1_dir = tmp_path / "2026-07-25"
    day1_dir.mkdir(parents=True, exist_ok=True)
    
    article1_content = (
        "# SK하이닉스 5세대 HBM3E 양산 돌파\n\n"
        "- **날짜**: 2026-07-25\n"
        "- **출처 URL**: [https://news.example.com/art1](https://news.example.com/art1)\n\n"
        "## AI 요약\n"
        "SK하이닉스가 고대역폭메모리 HBM3E 양산에 성공하여 공급을 확대합니다.\n\n"
        "---\n\n"
        "본문 기사 텍스트가 여기에 포함됩니다."
    )
    (day1_dir / "article_01.md").write_text(article1_content, encoding="utf-8")
    
    day2_dir = tmp_path / "2026-07-28"
    day2_dir.mkdir(parents=True, exist_ok=True)
    
    article2_content = (
        "# TSMC 2나노 공정 수율 안정화 선언\n\n"
        "- **날짜**: 2026-07-28\n"
        "- **출처 URL**: [https://news.example.com/art2](https://news.example.com/art2)\n\n"
        "## AI 요약\n"
        "TSMC가 차세대 2나노 파운드리 공정 수율 목표를 조기 달성했습니다.\n\n"
        "---\n\n"
        "본문 내용입니다."
    )
    (day2_dir / "article_02.md").write_text(article2_content, encoding="utf-8")
    
    # 주간 요약 생성 실행 (Fallback 모드)
    result_path = generate_weekly_summary(
        base_output_dir=tmp_path,
        end_date_str="2026-07-30",
        use_ai=False
    )
    
    assert result_path is not None
    result_file = Path(result_path)
    assert result_file.exists()
    assert result_file.name == "Weekly_Summary_20260724_20260730.md"
    
    content = result_file.read_text(encoding="utf-8")
    assert "# 주간 반도체 뉴스 종합본" in content
    assert "2026-07-24 ~ 2026-07-30" in content
    assert "총 기사 수**: 2개" in content
    assert "### 메모리/HBM" in content
    assert "SK하이닉스 5세대 HBM3E 양산 돌파" in content
    assert "### 파운드리/공정" in content
    assert "TSMC 2나노 공정 수율 안정화 선언" in content
