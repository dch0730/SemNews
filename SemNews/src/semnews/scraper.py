import os
import re
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup
import urllib3

# SSL 인증서 경고 비활성화 (일부 한국 언론사/공공기관 SSL 이슈 해결)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def fetch_news_links(target_date: str) -> list[dict]:
    """
    Fetches news links from KSIA dailyNews board for target_date.
    target_date format: YYYY-MM-DD
    """
    base_url = "https://www.ksia.or.kr/bbs/board.php"
    params = {
        "bo_table": "dailyNews",
        "page": 1
    }
    
    links = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    page = 1
    while True:
        params["page"] = page
        try:
            # SSL 검증 비활성화(verify=False) 및 타임아웃 설정으로 네트워크 안정성 확보
            response = requests.get(base_url, params=params, headers=headers, timeout=10, verify=False)
            if response.status_code != 200:
                print(f"[!] 경고: 페이지 {page} 호출 실패 (HTTP {response.status_code})")
                break
        except Exception as e:
            print(f"[!] 경고: 페이지 {page} 네트워크 연결 실패: {str(e)}")
            break
            
        try:
            soup = BeautifulSoup(response.text, "lxml")
        except Exception:
            soup = BeautifulSoup(response.text, "html.parser")
        rows = soup.select("table tr")
        
        data_rows = []
        for row in rows:
            subject_td = row.select_one("td.td_subject")
            date_td = row.select_one("td.td_date")
            if subject_td and date_td:
                data_rows.append((subject_td, date_td))
                
        if not data_rows:
            break
            
        older_date_found = False
        for subj_td, date_td in data_rows:
            date_str = date_td.text.strip()
            a_tag = subj_td.select_one("a")
            if not a_tag:
                continue
                
            href = a_tag.get("href", "").strip()
            title = a_tag.text.strip()
            
            # Clean up white space in title
            title = re.sub(r'\s+', ' ', title)
            
            # Resolve relative URLs just in case
            full_url = urljoin(base_url, href)
            
            if date_str == target_date:
                links.append({
                    "title": title,
                    "url": full_url,
                    "date": date_str
                })
            elif date_str < target_date:
                older_date_found = True
                
        if older_date_found:
            break
            
        page += 1
        
    return links

def extract_article_content(url: str) -> tuple[str, str | None]:
    """
    Fetches the URL and extracts clean article text.
    """
    def _is_valid_text(t: str, min_len: int) -> bool:
        if len(t) < min_len:
            return False
        
        # 불필요한 언론사 푸터/저작권 텍스트 필터링
        boilerplates = [
            "무단전재", "무단 전재", "재배포 금지", "재배포금지", "무단 복제",
            "Copyright", "All Rights Reserved", "청소년보호책임자", 
            "한국온라인신문협회", "인터넷신문윤리위원회", "발행인·편집인", 
            "발행인/편집인", "대표 :", "기사제보 및 보도자료", "제보전화 :"
        ]
        for kw in boilerplates:
            if kw in t:
                return False
        return True

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        response = requests.get(url, headers=headers, timeout=10, verify=False)
        if response.encoding == 'ISO-8859-1':
            response.encoding = response.apparent_encoding
            
        if response.status_code != 200:
            return f"Error: Failed to fetch article content (HTTP {response.status_code})", None
    except Exception as e:
        return f"Error: Failed to connect to article URL ({str(e)})", None
        
    try:
        soup = BeautifulSoup(response.text, "lxml")
    except Exception:
        soup = BeautifulSoup(response.text, "html.parser")
    
    # Selectors for main article body in popular Korean portal/news sites
    selectors = [
        "#newsct_article",         # Naver News main body
        "#articleBodyContents",    # Old Naver News body
        "#articleBody",            # Daum News / others
        "#article-view-content-div", # Generic news body
        ".article-body",
        ".article_body",
        "div[itemprop='articleBody']",
        ".view_txt",
        ".view_content",
        "#article_content",
    ]
    
    article_body = None
    for sel in selectors:
        element = soup.select_one(sel)
        if element:
            article_body = element
            break
            
    # Extract main image BEFORE decomposing tags if possible.
    main_img_url = None
    if article_body:
        # 여러 img 태그 중 유효한 첫 번째 이미지를 찾음 (Lazy-loading 속성 우선 체크)
        for img in article_body.find_all("img"):
            src = img.get("data-src") or img.get("data-original") or img.get("lazy-src") or img.get("src")
            if src and not src.startswith("data:") and not src.endswith(".gif"):
                main_img_url = urljoin(url, src)
                break
                
    # 본문 안에서 이미지를 찾지 못했거나, 본문 추출을 실패한 경우 공통으로 메타태그(og:image) 폴백 적용
    if not main_img_url:
        og_img = soup.find("meta", property="og:image")
        if og_img and og_img.get("content"):
            main_img_url = og_img.get("content")
        else:
            # property 대신 name 속성을 쓰는 일부 언론사 대응
            og_img = soup.find("meta", attrs={"name": "og:image"})
            if og_img and og_img.get("content"):
                main_img_url = og_img.get("content")

    # Strip script/style tags
    for tag in soup(["script", "style", "iframe", "header", "footer", "nav", "aside", "form"]):
        tag.decompose()
        
    # Strip image captions and descriptions to keep text clean
    caption_selectors = [
        "figcaption",
        ".img_desc", 
        ".img_info", 
        ".caption", 
        ".image-caption", 
        ".end_photo_org",
        ".desc_thumb"
    ]
    for sel in caption_selectors:
        for tag in soup.select(sel):
            tag.decompose()
        
    if article_body:
        summary_blocks = []
        
        # 강조/요약 문단(리드문) 별도 추출 및 마크다운 포맷팅
        summary_selectors = [
            ".media_end_summary", ".article_summary", ".summary", "strong.summary"
        ]
        for sel in summary_selectors:
            for tag in article_body.select(sel):
                for br in tag.find_all("br"):
                    br.replace_with("\n")
                text = tag.get_text().strip()
                lines = []
                for line in text.split('\n'):
                    cl = re.sub(r'[ \t]+', ' ', line).strip()
                    if cl:
                        lines.append(f"> {cl}")
                if lines:
                    formatted_summary = "> **[기사 핵심 요약]**\n" + "\n".join(lines) + "\n"
                    if formatted_summary not in summary_blocks:
                        summary_blocks.append(formatted_summary)
                tag.decompose()
                
        # 완벽한 텍스트 추출을 위해 블록 레벨 태그 전후로 줄바꿈 삽입
        for br in article_body.find_all("br"):
            br.replace_with("\n")
        for block_tag in article_body.find_all(["p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "li"]):
            block_tag.insert_before("\n")
            block_tag.insert_after("\n")
            
        paragraphs = []
        raw_text = article_body.get_text()
        for line in raw_text.split('\n'):
            line = re.sub(r'\s+', ' ', line).strip()
            if _is_valid_text(line, 15) and line not in paragraphs:
                paragraphs.append(line)
                    
        final_blocks = summary_blocks + paragraphs
        if final_blocks:
            return "\n\n".join(final_blocks), main_img_url
            
    # Universal fallback: gather all p tags
    paragraphs = []
    for p in soup.find_all("p"):
        text = p.get_text().strip()
        text = re.sub(r'\s+', ' ', text)
        if _is_valid_text(text, 20):
            paragraphs.append(text)
            
    if paragraphs:
        return "\n\n".join(paragraphs), main_img_url
        
    # Hard fallback: body text
    body = soup.find("body")
    if body:
        text_lines = []
        for line in body.stripped_strings:
            if _is_valid_text(line, 25):
                text_lines.append(line)
        return "\n\n".join(text_lines), main_img_url
        
    return "Error: Could not extract body text from article", None

def save_to_doc(title: str, content: str, date: str, url: str, output_dir: str, file_format: str = "md", img_url: str | None = None, ai_summary: str | None = None) -> str:
    """
    Saves the article to a file in output_dir.
    Supported formats: 'md', 'txt', 'docx'
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # Sanitize title for filename
    safe_title = re.sub(r'[\\/*?:"<>|]', "", title).strip()
    safe_title = safe_title[:50]
    filename = f"{date}_{safe_title}.{file_format}"
    filepath = os.path.join(output_dir, filename)
    
    if file_format == "docx":
        try:
            import docx
            from docx.shared import Pt
            from docx.enum.text import WD_ALIGN_PARAGRAPH
        except ImportError:
            # Fall back to md if python-docx is not installed
            file_format = "md"
            filepath = os.path.join(output_dir, f"{date}_{safe_title}.md")
            return _save_markdown(filepath, title, content, date, url, img_url, ai_summary)
            
        doc = docx.Document()
        
        # Document Title
        title_p = doc.add_paragraph()
        run = title_p.add_run(title)
        run.bold = True
        run.font.size = Pt(16)
        title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Meta info
        meta_p = doc.add_paragraph()
        meta_p.add_run(f"날짜: {date}\n").bold = True
        meta_p.add_run(f"출처 URL: {url}\n")
        meta_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        
        doc.add_paragraph("=" * 50)
        
        # Content body
        for para in content.split("\n\n"):
            p_text = para.strip()
            if p_text:
                p = doc.add_paragraph(p_text)
                p.paragraph_format.line_spacing = 1.15
                p.paragraph_format.space_after = Pt(10)
                
        doc.save(filepath)
        
    elif file_format == "txt":
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"제목: {title}\n")
            f.write(f"날짜: {date}\n")
            f.write(f"출처 URL: {url}\n")
            f.write("=" * 80 + "\n\n")
            f.write(content)
            
    else: # Default is md
        _save_markdown(filepath, title, content, date, url, img_url, ai_summary)
        
    return filepath

def _save_markdown(filepath: str, title: str, content: str, date: str, url: str, img_url: str | None = None, ai_summary: str | None = None) -> str:
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"# {title}\n\n")
        f.write(f"- **날짜**: {date}\n")
        f.write(f"- **출처 URL**: [{url}]({url})\n\n")
        
        if img_url:
            f.write(f"![대표이미지]({img_url})\n\n")
            
        if ai_summary:
            f.write("## AI 요약\n\n")
            f.write(f"{ai_summary}\n\n")
            
        f.write("---\n\n")
        f.write(content)
    return filepath
