from pathlib import Path
from unittest.mock import patch, MagicMock
from semnews.slack import (
    send_slack_webhook,
    format_slack_daily_messages,
    load_articles_from_dir,
    send_daily_news_to_slack
)


def test_send_slack_webhook_invalid_url():
    ok, msg = send_slack_webhook("https://invalid.com/test", "Hello")
    assert not ok
    assert "유효한 슬랙 Webhook URL이 아닙니다" in msg


def test_format_slack_daily_messages_chunking():
    # 3개 기사 생성 (작은 max_chars 설정으로 분할 테스트)
    articles = [
        {"title": f"기사 제목 {i}", "url": f"https://example.com/{i}", "ai_summary": f"기사 요약 내용 {i}" * 10}
        for i in range(1, 10)
    ]
    
    chunks = format_slack_daily_messages(articles, "2026-10-06", max_chars=300)
    assert len(chunks) > 1, "글자 수 제한에 따라 여러 청크로 분할되어야 합니다."
    assert "KSIA 반도체 데일리 뉴스 브리핑 (2026-10-06)" in chunks[0]
    assert "기사 제목 1" in chunks[0]


def test_load_articles_from_dir(tmp_path):
    day_dir = tmp_path / "2026-10-06"
    day_dir.mkdir(parents=True, exist_ok=True)
    
    content = (
        "# 삼성전자 차세대 메모리 발표\n\n"
        "- **출처 URL**: [https://example.com/sec](https://example.com/sec)\n\n"
        "## AI 요약\n"
        "삼성전자가 신규 고성능 D램을 발표했습니다.\n\n"
        "---\n\n본문"
    )
    (day_dir / "art1.md").write_text(content, encoding="utf-8")
    
    # 주간 요약 파일은 제외되어야 함
    (day_dir / "Weekly_Summary_20260930_20261006.md").write_text("# 주간 요약", encoding="utf-8")
    
    articles = load_articles_from_dir(day_dir)
    assert len(articles) == 1
    assert articles[0]["title"] == "삼성전자 차세대 메모리 발표"
    assert articles[0]["url"] == "https://example.com/sec"
    assert "신규 고성능 D램" in articles[0]["ai_summary"]


@patch("semnews.slack.send_slack_webhook")
def test_send_daily_news_to_slack_cached(mock_send, tmp_path):
    mock_send.return_value = (True, "전송 성공")
    
    day_dir = tmp_path / "2026-10-06"
    day_dir.mkdir(parents=True, exist_ok=True)
    
    content = (
        "# SK하이닉스 HBM 공급 계약\n\n"
        "- **출처 URL**: [https://example.com/sk](https://example.com/sk)\n\n"
        "## AI 요약\n"
        "SK하이닉스가 대규모 공급 계약을 체결했습니다.\n"
    )
    (day_dir / "art1.md").write_text(content, encoding="utf-8")
    
    webhook_url = "https://hooks.slack.com/services/T00/B00/XXXX"
    ok, msg = send_daily_news_to_slack(
        date_str="2026-10-06",
        base_output_dir=tmp_path,
        webhook_url=webhook_url,
        force_scrape=False,
        logger=lambda x: None
    )
    
    assert ok
    assert "1개 기사가 슬랙으로 성공적으로 전송되었습니다" in msg
    assert mock_send.called
