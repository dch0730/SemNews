import argparse
from datetime import datetime
import sys
from semnews.scraper import fetch_news_links, extract_article_content, save_to_doc
from semnews.summarize import compile_docx_to_html

def validate_date(date_str: str) -> str:
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return date_str
    except ValueError:
        raise argparse.ArgumentTypeError(f"올바르지 않은 날짜 형식입니다: '{date_str}'. YYYY-MM-DD 형식을 사용하세요.")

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
        help="docx 포맷일 때 하나의 HTML 요약 리포트 생성을 건너뜁니다."
    )
    parser.add_argument(
        "--summarize-only",
        action="store_true",
        help="크롤링을 실행하지 않고, 출력 폴더 내 기존 docx 파일들로 HTML 요약 리포트만 생성합니다."
    )
    
    args = parser.parse_args()
    
    if args.summarize_only:
        print(f"[*] 기존 docx 파일들을 사용하여 HTML 요약 리포트를 생성합니다.")
        print(f"    - 대상 날짜: {args.date}")
        print(f"    - 대상 폴더: {args.output_dir}")
        print("=" * 60)
        saved_html = compile_docx_to_html(args.output_dir, args.date)
        if saved_html:
            print(f"[+] HTML 요약 리포트 생성 완료: {saved_html}")
        else:
            print(f"[!] HTML 요약 리포트 생성 실패")
        sys.exit(0)
        
    print(f"[*] KSIA 데일리 뉴스 추출을 시작합니다.")
    print(f"    - 대상 날짜: {args.date}")
    print(f"    - 저장 폴더: {args.output_dir}")
    print(f"    - 저장 포맷: {args.format}")
    print("=" * 60)
    
    print(f"[*] 뉴스 링크 추출 중...")
    news_items = fetch_news_links(args.date)
    
    if not news_items:
        print(f"[!] {args.date} 날짜의 뉴스 기사를 찾지 못했습니다.")
        print("    (주말/공휴일이거나 오늘 날짜의 뉴스가 아직 등록되지 않았을 수 있습니다.)")
        sys.exit(0)
        
    total = len(news_items)
    print(f"[+] {total}개의 뉴스 기사 링크를 찾았습니다.")
    print("-" * 60)
    
    success_count = 0
    for idx, item in enumerate(news_items, 1):
        title = item["title"]
        url = item["url"]
        
        print(f"[{idx}/{total}] 기사 크롤링 중: {title[:40]}...")
        content = extract_article_content(url)
        
        if content.startswith("Error:"):
            print(f"    [!] 크롤링 실패: {content}")
            continue
            
        print(f"    [+] 본문 추출 성공 (길이: {len(content)}자). 파일 저장 중...")
        saved_path = save_to_doc(
            title=title,
            content=content,
            date=args.date,
            url=url,
            output_dir=args.output_dir,
            file_format=args.format
        )
        print(f"    [+] 저장 완료: {saved_path}")
        success_count += 1
        print("-" * 60)
        
    print(f"[*] 크롤링 작업 완료.")
    print(f"    - 성공: {success_count}/{total}개 기사")
    print(f"    - 저장 폴더: {args.output_dir}")
    
    # docx 포맷일 경우 자동으로 HTML 요약 리포트 컴파일 진행
    if args.format == "docx" and not args.no_summary and success_count > 0:
        print("=" * 60)
        print(f"[*] docx 파일들을 취합하여 하나의 HTML 요약 리포트를 생성합니다...")
        saved_html = compile_docx_to_html(args.output_dir, args.date)
        if saved_html:
            print(f"[+] HTML 요약 리포트 생성 완료: {saved_html}")
        else:
            print(f"[!] HTML 요약 리포트 생성 실패")

if __name__ == "__main__":
    main()
