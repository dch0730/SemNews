import os
from semnews.scraper import fetch_news_links, extract_article_content, save_to_doc

def test_fetch_news_links():
    # Fetch links for a date that has news (verified from the website)
    date = "2026-06-17"
    links = fetch_news_links(date)
    assert len(links) > 0, "Should find at least one news article for 2026-06-17"
    assert links[0]["date"] == date, "Found date must match target date"
    assert "url" in links[0]
    assert "title" in links[0]

def test_extract_article_content():
    # Test using a known Naver News article URL from the list
    url = "https://n.news.naver.com/mnews/article/030/0003438155?rc=N&ntype=RANKING"
    content = extract_article_content(url)
    assert not content.startswith("Error:"), f"Extraction failed with: {content}"
    assert len(content) > 100, "Extracted content should be of substantial length"

def test_save_to_doc(tmp_path):
    title = "테스트 뉴스 제목"
    content = "이것은 테스트 뉴스 기사 본문입니다. 여러 문단으로 구성될 수 있습니다.\n\n두 번째 문단입니다."
    date = "2026-06-17"
    url = "https://example.com"
    
    # 1. Test Markdown saving
    saved_md = save_to_doc(title, content, date, url, str(tmp_path), "md")
    assert os.path.exists(saved_md)
    assert saved_md.endswith(".md")
    with open(saved_md, "r", encoding="utf-8") as f:
        text = f.read()
        assert title in text
        assert "2026-06-17" in text
        assert "두 번째 문단입니다." in text
        
    # 2. Test Plain Text saving
    saved_txt = save_to_doc(title, content, date, url, str(tmp_path), "txt")
    assert os.path.exists(saved_txt)
    assert saved_txt.endswith(".txt")
    with open(saved_txt, "r", encoding="utf-8") as f:
        text = f.read()
        assert title in text
        assert "2026-06-17" in text
        assert "두 번째 문단입니다." in text

def test_summarize(tmp_path):
    from semnews.summarize import parse_docx_file, generate_html_summary, compile_docx_to_html
    
    title = "반도체 혁신 뉴스"
    content = "첫 번째 문단입니다.\n\n두 번째 문단입니다."
    date = "2026-06-17"
    url = "https://example.com/news/1"
    
    saved_file = save_to_doc(title, content, date, url, str(tmp_path), "docx")
    
    # If python-docx is installed and wrote a docx file
    if saved_file.endswith(".docx"):
        art = parse_docx_file(saved_file)
        assert art["title"] == title
        assert art["date"] == date
        assert art["url"] == url
        assert "첫 번째 문단입니다." in art["content_paragraphs"]
        
        # Test HTML compilation
        html_file = os.path.join(tmp_path, "summary.html")
        saved_html = compile_docx_to_html(str(tmp_path), date, html_file)
        assert saved_html is not None
        assert os.path.exists(saved_html)
        with open(saved_html, "r", encoding="utf-8") as f:
            html_text = f.read()
            assert title in html_text
            assert "KSIA 데일리 반도체 뉴스 브리핑" in html_text
