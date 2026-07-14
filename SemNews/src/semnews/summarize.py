import os
import re
import glob

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>KSIA 데일리 반도체 뉴스 브리핑 - {date}</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-color: #0b0f19;
            --text-color: #f1f5f9;
            --text-muted: #64748b;
            --card-bg: rgba(17, 24, 39, 0.7);
            --card-border: rgba(255, 255, 255, 0.05);
            --primary: #3b82f6;
            --primary-gradient: linear-gradient(135deg, #3b82f6, #8b5cf6);
            --hover-shadow: 0 10px 30px -10px rgba(59, 130, 246, 0.35);
            --font-outfit: 'Outfit', 'Inter', sans-serif;
            --font-inter: 'Inter', sans-serif;
        }}
        
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            scroll-behavior: smooth;
        }}
        
        body {{
            background-color: var(--bg-color);
            color: var(--text-color);
            font-family: var(--font-inter);
            line-height: 1.7;
            padding-bottom: 80px;
            overflow-x: hidden;
        }}
        
        /* Glow background elements */
        .blur-bg {{
            position: fixed;
            width: 600px;
            height: 600px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(59, 130, 246, 0.12) 0%, rgba(139, 92, 246, 0.03) 50%, transparent 100%);
            z-index: -1;
            filter: blur(80px);
        }}
        .blur-1 {{ top: -150px; left: -150px; }}
        .blur-2 {{ bottom: -150px; right: -150px; }}
        
        .container {{
            max-width: 1280px;
            margin: 0 auto;
            padding: 0 24px;
        }}
        
        /* Header styling */
        header {{
            padding: 60px 0 40px;
            text-align: center;
            position: relative;
        }}
        
        h1 {{
            font-family: var(--font-outfit);
            font-size: 3rem;
            font-weight: 700;
            background: var(--primary-gradient);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 12px;
            letter-spacing: -0.03em;
        }}
        
        .subtitle {{
            font-size: 1.15rem;
            color: var(--text-muted);
            margin-bottom: 24px;
        }}
        
        .stats-bar {{
            display: inline-flex;
            gap: 24px;
            background: rgba(255, 255, 255, 0.02);
            padding: 8px 32px;
            border-radius: 100px;
            border: 1px solid var(--card-border);
            backdrop-filter: blur(12px);
        }}
        
        .stat-item {{
            font-size: 0.9rem;
            color: #94a3b8;
            font-weight: 500;
        }}
        
        .stat-item strong {{
            color: #38bdf8;
        }}
        
        /* Multi-column layout */
        .main-layout {{
            display: grid;
            grid-template-columns: 300px 1fr;
            gap: 48px;
            margin-top: 40px;
        }}
        
        /* Sticky sidebar navigation */
        .sidebar {{
            position: sticky;
            top: 40px;
            height: calc(100vh - 80px);
            overflow-y: auto;
            padding-right: 12px;
        }}
        
        .sidebar::-webkit-scrollbar {{
            width: 4px;
        }}
        .sidebar::-webkit-scrollbar-thumb {{
            background: rgba(255, 255, 255, 0.08);
            border-radius: 4px;
        }}
        
        .toc-title {{
            font-family: var(--font-outfit);
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            color: var(--text-muted);
            margin-bottom: 16px;
            font-weight: 600;
            border-bottom: 1px solid var(--card-border);
            padding-bottom: 8px;
        }}
        
        .toc-list {{
            list-style: none;
            display: flex;
            flex-direction: column;
            gap: 6px;
        }}
        
        .toc-item a {{
            display: block;
            color: #94a3b8;
            text-decoration: none;
            font-size: 0.9rem;
            padding: 8px 12px;
            border-radius: 8px;
            transition: all 0.2s ease;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            border-left: 3px solid transparent;
        }}
        
        .toc-item a:hover {{
            color: #ffffff;
            background: rgba(255, 255, 255, 0.03);
            border-left-color: #3b82f6;
            padding-left: 16px;
        }}
        
        /* Articles list */
        .articles-list {{
            display: flex;
            flex-direction: column;
            gap: 36px;
        }}
        
        /* Premium Card style */
        .card {{
            background: var(--card-bg);
            border: 1px solid var(--card-border);
            border-radius: 20px;
            padding: 36px;
            backdrop-filter: blur(20px);
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            position: relative;
        }}
        
        .card:hover {{
            transform: translateY(-4px);
            border-color: rgba(59, 130, 246, 0.25);
            box-shadow: var(--hover-shadow);
        }}
        
        .card-header {{
            margin-bottom: 24px;
        }}
        
        .card-title {{
            font-family: var(--font-outfit);
            font-size: 1.6rem;
            font-weight: 600;
            line-height: 1.4;
            color: #ffffff;
            margin-bottom: 16px;
        }}
        
        .card-meta {{
            display: flex;
            align-items: center;
            gap: 16px;
            flex-wrap: wrap;
        }}
        
        .badge {{
            background: rgba(59, 130, 246, 0.08);
            color: #60a5fa;
            border: 1px solid rgba(59, 130, 246, 0.15);
            padding: 4px 14px;
            border-radius: 100px;
            font-size: 0.8rem;
            font-weight: 500;
        }}
        
        .btn-link {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            color: #3b82f6;
            text-decoration: none;
            font-size: 0.85rem;
            font-weight: 500;
            transition: color 0.2s ease;
        }}
        
        .btn-link:hover {{
            color: #60a5fa;
            text-decoration: underline;
        }}
        
        /* Content body formatting */
        .card-image {{
            width: 100%;
            max-height: 400px;
            object-fit: cover;
            border-radius: 12px;
            margin-bottom: 24px;
            border: 1px solid rgba(255, 255, 255, 0.1);
        }}
        
        .ai-summary {{
            background: rgba(59, 130, 246, 0.05);
            border-left: 4px solid #3b82f6;
            padding: 16px 20px;
            border-radius: 0 8px 8px 0;
            margin-bottom: 24px;
            color: #e2e8f0;
        }}
        
        .ai-summary-title {{
            font-weight: 600;
            color: #60a5fa;
            margin-bottom: 8px;
            display: flex;
            align-items: center;
            gap: 6px;
        }}
        
        .card-content {{
            color: #cbd5e1;
            font-size: 1.05rem;
            display: flex;
            flex-direction: column;
            gap: 16px;
            text-align: justify;
        }}
        
        .card-content p {{
            margin-bottom: 8px;
        }}
        
        /* Back to top button */
        .back-to-top {{
            position: fixed;
            bottom: 40px;
            right: 40px;
            width: 50px;
            height: 50px;
            border-radius: 50%;
            background: var(--primary-gradient);
            border: none;
            color: white;
            font-size: 1.2rem;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
            opacity: 0;
            visibility: hidden;
            transition: all 0.3s ease;
            z-index: 100;
        }}
        
        .back-to-top.visible {{
            opacity: 1;
            visibility: visible;
        }}
        
        .back-to-top:hover {{
            transform: translateY(-4px);
            box-shadow: 0 6px 24px rgba(59, 130, 246, 0.4);
        }}
        
        /* Mobile Layout */
        @media (max-width: 960px) {{
            .main-layout {{
                grid-template-columns: 1fr;
            }}
            .sidebar {{
                display: none;
            }}
            h1 {{
                font-size: 2.2rem;
            }}
            .card {{
                padding: 24px;
            }}
            .card-title {{
                font-size: 1.35rem;
            }}
        }}
    </style>
</head>
<body>
    <div class="blur-bg blur-1"></div>
    <div class="blur-bg blur-2"></div>
    
    <div class="container">
        <header>
            <h1>KSIA 데일리 반도체 뉴스 브리핑</h1>
            <div class="subtitle">{date}자 주요 반도체 기사 핵심 종합 요약</div>
            <div class="stats-bar">
                <div class="stat-item">발행일: <strong>{date}</strong></div>
                <div class="stat-item">총 수집 기사: <strong>{total_articles}개</strong></div>
                {ai_status_html}
            </div>
        </header>
        
        <div class="main-layout">
            <aside class="sidebar">
                <div class="toc-title">목차</div>
                <ul class="toc-list">
                    {toc_items}
                </ul>
            </aside>
            
            <main class="articles-list">
                {article_cards}
            </main>
        </div>
    </div>
    
    <button class="back-to-top" id="btnBackToTop" title="맨 위로 이동">▲</button>
    
    <script>
        // Back to top button control
        const btnBackToTop = document.getElementById("btnBackToTop");
        window.addEventListener("scroll", () => {{
            if (window.scrollY > 300) {{
                btnBackToTop.classList.add("visible");
            }} else {{
                btnBackToTop.classList.remove("visible");
            }}
        }});
        btnBackToTop.addEventListener("click", () => {{
            window.scrollTo({{ top: 0, behavior: "smooth" }});
        }});
    </script>
</body>
</html>
"""

def parse_markdown_file(filepath: str) -> dict:
    """
    Parses our generated .md news file and extracts content and metadata.
    """
    with open(filepath, "r", encoding="utf-8") as f:
        content_text = f.read()
        
    title = ""
    date = ""
    url = ""
    img_url = ""
    ai_summary = ""
    paragraphs = []
    
    # Title is the first line starting with #
    title_match = re.search(r"^#\s+(.+)$", content_text, re.MULTILINE)
    if title_match:
        title = title_match.group(1).strip()
        
    # Date match
    date_match = re.search(r"-\s+\*\*날짜\*\*:\s*([\d-]+)", content_text)
    if date_match:
        date = date_match.group(1).strip()
        
    # URL match
    url_match = re.search(r"-\s+\*\*출처 URL\*\*:\s*\[([^\]]+)\]", content_text)
    if url_match:
        url = url_match.group(1).strip()
        
    # Image match
    img_match = re.search(r"!\[대표이미지\]\(([^)]+)\)", content_text)
    if img_match:
        img_url = img_match.group(1).strip()
        
    # Extract paragraph content: look for everything after '---'
    parts = content_text.split("---", 1)
    
    # Extract AI summary (before '---' and after '## AI 요약')
    if len(parts) > 1:
        header_part = parts[0]
        ai_match = re.search(r"## AI 요약\s+(.+)$", header_part, re.DOTALL)
        if ai_match:
            ai_summary = ai_match.group(1).strip()
            
        body = parts[1].strip()
        paragraphs = [p.strip() for p in re.split(r'\n\s*\n', body) if p.strip()]
        
    return {
        "title": title,
        "date": date,
        "url": url,
        "img_url": img_url,
        "ai_summary": ai_summary,
        "content_paragraphs": paragraphs,
        "filepath": filepath
    }

def generate_html_summary(articles: list[dict], date: str, output_path: str) -> str:
    """
    Builds a beautifully styled HTML file summarizing the collected articles.
    """
    toc_items = []
    article_cards = []
    
    for idx, art in enumerate(articles, 1):
        title = art["title"]
        url = art["url"]
        content_paras = art["content_paragraphs"]
        anchor_id = f"article-{idx}"
        
        # 1. Generate TOC item
        toc_items.append(
            f'<li class="toc-item"><a href="#{anchor_id}" title="{title}">{title}</a></li>'
        )
        
        # 2. Generate content card HTML
        content_html_paras = []
        for p in content_paras:
            # Escape HTML characters just in case
            safe_p = p.replace("<", "&lt;").replace(">", "&gt;")
            content_html_paras.append(f"<p>{safe_p}</p>")
        content_body = "\n".join(content_html_paras)
        
        img_html = f'<img src="{art["img_url"]}" alt="{title} 대표 이미지" class="card-image">' if art.get("img_url") else ""
        
        # 3. Generate AI summary HTML
        ai_html = ""
        if art.get("ai_summary"):
            ai_text_html = art["ai_summary"].replace("\n", "<br>")
            ai_html = f'''
            <div class="ai-summary">
                <div class="ai-summary-title">✨ AI 핵심 요약</div>
                <div>{ai_text_html}</div>
            </div>
            '''
            
        card_html = f"""
        <article class="card" id="{anchor_id}">
            <div class="card-header">
                <h2 class="card-title">{title}</h2>
                <div class="card-meta">
                    <span class="badge">기사 #{idx}</span>
                    <span class="badge" style="background: rgba(139, 92, 246, 0.08); color: #c084fc; border: 1px solid rgba(139, 92, 246, 0.15);">날짜: {art['date']}</span>
                    {f'<a href="{url}" class="btn-link" target="_blank">원본 기사 열기 ↗</a>' if url else ''}
                </div>
            </div>
            {img_html}
            {ai_html}
            <div class="card-content">
                {content_body}
            </div>
        </article>
        """
        article_cards.append(card_html)
        
    has_ai_summary = any(bool(art.get("ai_summary")) for art in articles)
    if has_ai_summary:
        ai_status_html = '<div class="stat-item" style="color: #60a5fa;">AI 모델: <strong>Gemini Flash (2.x/3.x) ⚡</strong></div>'
    else:
        ai_status_html = '<div class="stat-item" style="color: #94a3b8;">AI 요약: <strong>미적용 (원문 제공)</strong></div>'

    html_content = HTML_TEMPLATE.format(
        date=date,
        total_articles=len(articles),
        ai_status_html=ai_status_html,
        toc_items="\n".join(toc_items),
        article_cards="\n".join(article_cards)
    )
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    return output_path

def compile_md_to_html(input_dir: str, target_date: str, output_file: str = None) -> str:
    """
    Finds all md files for the target date, parses them, and compiles them into a single HTML file.
    """
    # Find matching .md files
    pattern = os.path.join(input_dir, f"{target_date}_*.md")
    files = glob.glob(pattern)
    files.sort()
    
    if not files:
        print(f"[!] {target_date} 날짜에 매칭되는 .md 파일을 {input_dir} 에서 찾지 못했습니다.")
        return None
        
    articles = []
    for f in files:
        try:
            art = parse_markdown_file(f)
            if art["title"]:
                articles.append(art)
        except Exception as e:
            print(f"[!] 경고: {os.path.basename(f)} 파싱 실패: {str(e)}")
            
    if not articles:
        print("[!] 파싱에 성공한 기사가 없습니다.")
        return None
        
    if not output_file:
        output_file = os.path.join(input_dir, f"{target_date}_뉴스_요약_리포트.html")
        
    saved_path = generate_html_summary(articles, target_date, output_file)
    return saved_path
