import re
import json
from pathlib import Path
import requests


def send_slack_webhook(webhook_url: str, text: str) -> tuple[bool, str]:
    """
    슬랙 Incoming Webhook URL로 텍스트 메시지를 전송합니다.
    """
    if not webhook_url or not webhook_url.startswith("https://hooks.slack.com/"):
        return False, "유효한 슬랙 Webhook URL이 아닙니다."

    headers = {"Content-Type": "application/json; charset=utf-8"}
    payload = {"text": text}

    try:
        response = requests.post(webhook_url, json=payload, headers=headers, timeout=10)
        if response.status_code == 200 and response.text.strip().lower() == "ok":
            return True, "전송 성공"
        else:
            return False, f"슬랙 API 오류 (HTTP {response.status_code}): {response.text}"
    except Exception as e:
        return False, f"네트워크 통신 오류: {str(e)}"


def format_slack_daily_messages(articles: list[dict], date_str: str, max_chars: int = 3500) -> list[str]:
    """
    수집된 기사 목록을 슬랙 마크다운 형식으로 포맷팅하고,
    슬랙 메시지 길이 제한을 방어하기 위해 max_chars 단위로 분할하여 반환합니다.
    """
    if not articles:
        return [f"*KSIA 반도체 데일리 뉴스 브리핑 ({date_str})*\n- 수집된 기사가 없습니다."]

    total = len(articles)
    header = (
        f"*KSIA 반도체 데일리 뉴스 브리핑 ({date_str})*\n"
        f"- 총 수집 기사: {total}개\n"
        f"--------------------------------------------------\n\n"
    )

    chunks = []
    current_chunk = header

    for idx, art in enumerate(articles, 1):
        title = art.get("title", "제목 없음")
        url = art.get("url", "")
        summary = art.get("ai_summary", "").strip()

        # 슬랙 링크 형식: <URL|텍스트>
        if url:
            article_block = f"*{idx}. <{url}|{title}>*\n"
        else:
            article_block = f"*{idx}. {title}*\n"

        if summary:
            # 인용구 형식으로 정리
            summary_quoted = "\n".join(f"> {line}" for line in summary.split("\n") if line.strip())
            article_block += f"{summary_quoted}\n\n"
        else:
            article_block += "> (요약 본문 없음)\n\n"

        # 글자 수 초과 시 새 청크로 분할
        if len(current_chunk) + len(article_block) > max_chars and current_chunk != header:
            chunks.append(current_chunk.strip())
            current_chunk = f"*KSIA 반도체 데일리 뉴스 ({date_str}) (이어서)*\n\n" + article_block
        else:
            current_chunk += article_block

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks


def load_articles_from_dir(target_dir: Path) -> list[dict]:
    """
    해당 날짜 디렉토리의 모든 마크다운 파일(.md)에서 기사 메타데이터 및 요약본을 파싱합니다.
    """
    if not target_dir.exists() or not target_dir.is_dir():
        return []

    articles = []
    for md_path in target_dir.glob("*.md"):
        if md_path.name.startswith("Weekly_Summary_"):
            continue

        try:
            content = md_path.read_text(encoding="utf-8")
            title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
            url_match = re.search(r'-\s+\*\*출처 URL\*\*:\s+\[(.+?)\]', content)
            ai_summary_match = re.search(r'## AI 요약\s*(.*?)(?=\n---|##|$)', content, re.DOTALL)

            title = title_match.group(1).strip() if title_match else md_path.stem
            url = url_match.group(1).strip() if url_match else ""
            summary = ai_summary_match.group(1).strip() if ai_summary_match else ""

            articles.append({
                "title": title,
                "url": url,
                "ai_summary": summary,
                "filepath": str(md_path)
            })
        except Exception:
            continue

    return articles


def send_daily_news_to_slack(
    date_str: str,
    base_output_dir: str | Path,
    webhook_url: str,
    force_scrape: bool = False,
    use_ai: bool = True,
    logger=print
) -> tuple[bool, str]:
    """
    금일자 뉴스가 이미 로컬에 있다면 캐시된 내용을 그대로 전송하고,
    없거나 force_scrape=True인 경우 크롤링을 수행한 뒤 슬랙으로 전송합니다.
    """
    if not webhook_url:
        return False, "슬랙 Webhook URL이 설정되지 않았습니다."

    out_dir = Path(base_output_dir).resolve()
    target_dir = out_dir / date_str

    articles = []
    if not force_scrape and target_dir.exists():
        articles = load_articles_from_dir(target_dir)

    # 기사가 없거나 강제 크롤링 모드인 경우
    if not articles:
        logger(f"[*] {date_str} 기존 기사 데이터가 없어 크롤링을 시작합니다.")
        from semnews.cli import run_workflow
        saved_html = run_workflow(
            date_str=date_str,
            base_output_dir=str(out_dir),
            file_format="md",
            no_summary=False,
            summarize_only=False,
            use_ai=use_ai,
            logger=logger
        )
        if not saved_html and not target_dir.exists():
            return False, f"{date_str} 기사 수집 결과가 없습니다 (공휴일 또는 등록된 뉴스 없음)."
        articles = load_articles_from_dir(target_dir)

    if not articles:
        return False, f"{date_str} 날짜에 전송할 유효한 기사 데이터가 없습니다."

    logger(f"[+] 총 {len(articles)}개 기사를 슬랙으로 전송 준비 중입니다.")
    messages = format_slack_daily_messages(articles, date_str)

    success_all = True
    last_msg = ""
    for idx, msg in enumerate(messages, 1):
        logger(f"[*] 슬랙 메시지 전송 중 ({idx}/{len(messages)})...")
        ok, res_text = send_slack_webhook(webhook_url, msg)
        if not ok:
            success_all = False
            last_msg = res_text
            logger(f"[!] 슬랙 전송 실패 (파트 {idx}): {res_text}")
            break

    if success_all:
        logger(f"[+] 슬랙 전송 완료: 총 {len(articles)}개 기사 ({len(messages)}건 메시지)")
        return True, f"{len(articles)}개 기사가 슬랙으로 성공적으로 전송되었습니다."
    else:
        return False, f"슬랙 전송 중 오류 발생: {last_msg}"
