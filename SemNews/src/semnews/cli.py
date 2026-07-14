import argparse
from datetime import datetime
import os
import sys
from semnews.scraper import fetch_news_links, extract_article_content, save_to_doc
from semnews.summarize import compile_md_to_html

def validate_date(date_str: str) -> str:
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return date_str
    except ValueError:
        raise argparse.ArgumentTypeError(f"올바르지 않은 날짜 형식입니다: '{date_str}'. YYYY-MM-DD 형식을 사용하세요.")

def run_workflow(
    date_str: str,
    base_output_dir: str,
    file_format: str = "md",
    no_summary: bool = False,
    summarize_only: bool = False,
    logger=print
) -> str | None:
    """
    Runs the crawler and compiler workflow.
    Returns the path to the HTML summary if generated, or None.
    """
    # 날짜별 개별 폴더 경로 설정 (예: ./news_docs/2026-06-18)
    target_dir = os.path.join(base_output_dir, date_str)
    
    if summarize_only:
        logger(f"[*] 기존 md 파일들을 사용하여 HTML 요약 리포트를 생성합니다.")
        logger(f"    - 대상 날짜: {date_str}")
        logger(f"    - 대상 폴더: {target_dir}")
        logger("=" * 60)
        saved_html = compile_md_to_html(target_dir, date_str)
        if saved_html:
            logger(f"[+] HTML 요약 리포트 생성 완료: {saved_html}")
        else:
            logger(f"[!] HTML 요약 리포트 생성 실패")
        return saved_html
        
    logger(f"[*] KSIA 데일리 뉴스 추출을 시작합니다.")
    logger(f"    - 대상 날짜: {date_str}")
    logger(f"    - 저장 폴더: {target_dir}")
    logger(f"    - 저장 포맷: {file_format}")
    logger("=" * 60)
    
    logger(f"[*] 뉴스 링크 추출 중...")
    news_items = fetch_news_links(date_str)
    
    if not news_items:
        logger(f"[!] {date_str} 날짜의 뉴스 기사를 찾지 못했습니다.")
        logger("    (주말/공휴일이거나 오늘 날짜의 뉴스가 아직 등록되지 않았을 수 있습니다.)")
        return None
        
    total = len(news_items)
    logger(f"[+] {total}개의 뉴스 기사 링크를 찾았습니다.")
    logger("-" * 60)
    
    success_count = 0
    ai_disabled_due_to_error = False
    for idx, item in enumerate(news_items, 1):
        title = item["title"]
        url = item["url"]
        
        logger(f"[{idx}/{total}] 기사 크롤링 중: {title[:40]}...")
        content, img_url = extract_article_content(url)
        
        if content.startswith("Error:"):
            logger(f"    [!] 크롤링 실패: {content}")
            continue
            
        ai_summary = None
        # 파일 포맷이 md이고 no_summary가 아닐 때만 AI 요약 수행
        if file_format == "md" and not no_summary and not ai_disabled_due_to_error:
            from semnews.ai_utils import summarize_article
            logger(f"    [*] AI 요약 중 (안전 대기 4초)...")
            ai_summary = summarize_article(content)
            
            if ai_summary and "[AI 요약 실패]" in ai_summary:
                logger(f"    {ai_summary}")
                if "429" in ai_summary:
                    logger(f"    [!] 429 에러 감지: 크레딧/할당량 부족으로 이후 기사부터 AI 요약을 자동 비활성화합니다.")
                    ai_disabled_due_to_error = True
                
                # 에러 메시지가 마크다운 및 HTML 결과물(UI)에 노출되지 않도록 AI 요약 내용을 무효화
                ai_summary = None
            else:
                logger(f"    [+] AI 요약 완료")

        logger(f"    [+] 본문 추출 성공 (길이: {len(content)}자). 파일 저장 중...")
        saved_path = save_to_doc(
            title=title,
            content=content,
            date=date_str,
            url=url,
            output_dir=target_dir,
            file_format=file_format,
            img_url=img_url,
            ai_summary=ai_summary
        )
        logger(f"    [+] 저장 완료: {saved_path}")
        success_count += 1
        logger("-" * 60)
        
    logger(f"[*] 크롤링 작업 완료.")
    logger(f"    - 성공: {success_count}/{total}개 기사")
    logger(f"    - 저장 폴더: {target_dir}")
    
    saved_html = None
    # md 포맷일 경우 자동으로 HTML 요약 리포트 컴파일 진행
    if file_format == "md" and not no_summary and success_count > 0:
        logger("=" * 60)
        logger(f"[*] md 파일들을 취합하여 하나의 HTML 요약 리포트를 생성합니다...")
        saved_html = compile_md_to_html(target_dir, date_str)
        if saved_html:
            logger(f"[+] HTML 요약 리포트 생성 완료: {saved_html}")
        else:
            logger(f"[!] HTML 요약 리포트 생성 실패")
            
    return saved_html

def main() -> None:
    parser = argparse.ArgumentParser(
        description="KSIA 데일리 반도체 뉴스 크롤러 및 문서/HTML 요약 프로그램"
    )
    parser.add_argument(
        "--date", "-d",
        type=validate_date,
        default=datetime.today().strftime("%Y-%m-%d"),
        help="작업 대상 날짜 (형식: YYYY-MM-DD, 기본값: 오늘 날짜)"
    )
    parser.add_argument(
        "--output-dir", "-o",
        default="./news_docs",
        help="결과물을 저장할 폴더 (기본값: ./news_docs)"
    )
    parser.add_argument(
        "--format", "-f",
        choices=["md", "txt", "docx"],
        default="md",
        help="뉴스 개별 기사 저장 포맷 (기본값: md)"
    )
    parser.add_argument(
        "--no-summary",
        action="store_true",
        help="md 포맷일 때 하나의 HTML 요약 리포트 생성을 건너뜁니다."
    )
    parser.add_argument(
        "--summarize-only",
        action="store_true",
        help="크롤링을 실행하지 않고, 출력 폴더 내 기존 md 파일들로 HTML 요약 리포트만 생성합니다."
    )
    parser.add_argument(
        "--open",
        action="store_true",
        help="수집 완료 후 요약 HTML 리포트를 브라우저에 자동으로 엽니다."
    )
    
    args = parser.parse_args()
    
    saved_html = run_workflow(
        date_str=args.date,
        base_output_dir=args.output_dir,
        file_format=args.format,
        no_summary=args.no_summary,
        summarize_only=args.summarize_only,
        logger=print
    )
    
    if args.open and saved_html and os.path.exists(saved_html):
        import webbrowser
        webbrowser.open(os.path.abspath(saved_html))

if __name__ == "__main__":
    main()
