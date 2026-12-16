import re
from datetime import datetime, timedelta
from pathlib import Path


def generate_weekly_summary(
    base_output_dir: str | Path,
    end_date_str: str,
    use_ai: bool = True,
    logger=print
) -> str | None:
    """
    end_date_str를 기준으로 과거 7일간의 기사를 모아 주간 리포트(Markdown)를 생성합니다.
    """
    try:
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
    except ValueError:
        logger(f"[!] 올바르지 않은 날짜 형식입니다: '{end_date_str}'")
        return None

    output_dir = Path(base_output_dir).resolve()
    if not output_dir.exists():
        output_dir.mkdir(parents=True, exist_ok=True)

    # 최근 7일간의 폴더 탐색
    start_date = end_date - timedelta(days=6)
    logger(f"[*] 주간 리포트 생성 시작 ({start_date.strftime('%Y-%m-%d')} ~ {end_date_str})")
    
    collected_articles = []
    
    for i in range(7):
        target_date = start_date + timedelta(days=i)
        target_date_str = target_date.strftime("%Y-%m-%d")
        target_dir = output_dir / target_date_str
        
        if not target_dir.exists() or not target_dir.is_dir():
            continue
            
        # 디렉토리 내의 모든 마크다운 파일 검색 (.md)
        for md_path in target_dir.glob("*.md"):
            # 주간 요약 파일 자체가 수집되지 않도록 방지
            if md_path.name.startswith("Weekly_Summary_"):
                continue
            
            try:
                content = md_path.read_text(encoding="utf-8")
                    
                # 메타데이터 및 AI 요약 추출 파싱
                title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
                url_match = re.search(r'-\s+\*\*출처 URL\*\*:\s+\[(.+?)\]', content)
                ai_summary_match = re.search(r'## AI 요약\s*(.*?)(?=\n---|##|$)', content, re.DOTALL)
                
                title = title_match.group(1).strip() if title_match else md_path.stem
                url = url_match.group(1).strip() if url_match else ""
                
                ai_summary = ""
                if ai_summary_match:
                    ai_summary = ai_summary_match.group(1).strip()
                
                collected_articles.append({
                    "date": target_date_str,
                    "title": title,
                    "url": url,
                    "ai_summary": ai_summary,
                    "raw_content": content
                })
            except Exception as e:
                logger(f"    [!] 파일 읽기 에러 ({md_path.name}): {e}")

    if not collected_articles:
        logger("[!] 지정된 기간 내에 요약할 기사(.md)를 찾지 못했습니다.")
        return None
        
    logger(f"[+] 총 {len(collected_articles)}개의 기사를 수집했습니다. (AI 사용: {'O' if use_ai else 'X'})")
    
    weekly_filename = f"Weekly_Summary_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.md"
    weekly_filepath = output_dir / weekly_filename
    
    if use_ai:
        from semnews.ai_utils import _get_api_key
        from google import genai
        
        api_key = _get_api_key()
        if not api_key:
            logger("[!] AI API 키가 설정되지 않아 Fallback 모드로 진행합니다.")
            return _generate_fallback_summary(collected_articles, weekly_filepath, start_date.strftime('%Y-%m-%d'), end_date_str, logger)
            
        try:
            client = genai.Client(api_key=api_key)
            
            preferred_models = [
                'gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-3.1-flash-lite', 'models/gemini-2.5-flash'
            ]
            
            available_models = [m.name for m in client.models.list()]
            model_name = next((m for m in preferred_models if m in available_models), None)
            if not model_name:
                fallback_flash = [m for m in available_models if 'flash' in m.lower()]
                model_name = fallback_flash[0] if fallback_flash else 'gemini-2.5-flash'
            
            logger(f"[*] AI 주간 종합 분석 중... (모델: {model_name})")
            
            # 입력 데이터 준비
            input_text = ""
            for idx, art in enumerate(collected_articles, 1):
                input_text += f"[{idx}] 제목: {art['title']}\n"
                input_text += f"날짜: {art['date']}\n"
                input_text += f"내용 요약: {art['ai_summary'] if art['ai_summary'] else '요약 없음'}\n\n"
                
            sys_instruction = (
                "너는 반도체 산업 전문 애널리스트야. "
                "제공된 한 주간의 기사 요약본들을 바탕으로 주간 트렌드를 분석하고 종합 리포트를 작성해줘.\n"
                "결과물은 반드시 마크다운(.md) 형식이어야 하며, 다음 구조를 따라야 해:\n\n"
                "# 주간 반도체 산업 리포트\n\n"
                "## 주간 핵심 요약 (Executive Summary)\n"
                "- 한 주간의 주요 흐름을 3~5줄로 요약\n\n"
                "## 주요 카테고리별 동향\n"
                "(메모리, 파운드리, 정책/투자, AI/기타 등 적절한 카테고리로 나누어, 관련된 뉴스들을 연결해서 설명해줘. 각 뉴스에 대한 개별적인 나열보다는 전체적인 흐름과 맥락을 짚어줘.)\n\n"
                "## 주간 주요 뉴스 리스트\n"
                "- 제목, 날짜 형식으로 리스트업"
            )
            
            response = client.models.generate_content(
                model=model_name,
                contents=f"{sys_instruction}\n\n[주간 뉴스 데이터]\n{input_text}"
            )
            
            ai_result = response.text.strip()
            
            full_content = (
                f"{ai_result}\n\n"
                f"---\n"
                f"*생성일: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} (AI 요약)*\n"
            )
            weekly_filepath.write_text(full_content, encoding="utf-8")
                
            logger(f"[+] 주간 AI 요약 리포트 생성 완료: {weekly_filepath}")
            return str(weekly_filepath)
            
        except Exception as e:
            logger(f"[!] AI 종합 중 에러 발생: {e}")
            logger("[!] Fallback 모드로 진행합니다.")
            return _generate_fallback_summary(collected_articles, weekly_filepath, start_date.strftime('%Y-%m-%d'), end_date_str, logger)
            
    else:
        return _generate_fallback_summary(collected_articles, weekly_filepath, start_date.strftime('%Y-%m-%d'), end_date_str, logger)


def _generate_fallback_summary(articles: list[dict], filepath: Path, start_date: str, end_date: str, logger) -> str:
    """
    AI를 사용하지 않고 날짜/제목별로 단순 리스트업하는 Fallback 로직
    """
    logger("[*] Fallback 병합 중 (AI 미사용)...")
    
    # 키워드 기반 단순 그룹화
    categories = {
        "메모리/HBM": ["메모리", "hbm", "d램", "낸드", "sk하이닉스", "삼성전자", "마이크론"],
        "파운드리/공정": ["파운드리", "tsmc", "공정", "수율", "패키징", "3나노", "2나노"],
        "정책/투자": ["정책", "투자", "보조금", "수출", "규제", "정부", "미국", "중국", "국회"],
        "기타": []
    }
    
    grouped = {k: [] for k in categories.keys()}
    
    for art in articles:
        title_lower = art['title'].lower()
        matched = False
        for cat, keywords in categories.items():
            if cat == "기타":
                continue
            if any(kw in title_lower for kw in keywords):
                grouped[cat].append(art)
                matched = True
                break
        if not matched:
            grouped["기타"].append(art)
            
    lines = [
        "# 주간 반도체 뉴스 종합본\n",
        f"- **기간**: {start_date} ~ {end_date}",
        f"- **총 기사 수**: {len(articles)}개\n",
        "---",
        "## 주요 카테고리별 뉴스 (키워드 자동 분류)\n"
    ]
    
    for cat, items in grouped.items():
        if not items:
            continue
        lines.append(f"### {cat}")
        for item in items:
            lines.append(f"- **[{item['date']}]** [{item['title']}]({item['url']})")
            if item['ai_summary']:
                summary_lines = item['ai_summary'].split('\n')
                for s_line in summary_lines:
                    lines.append(f"  > {s_line}")
        lines.append("")
        
    lines.append("---")
    lines.append(f"*생성일: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} (Fallback 병합)*\n")
    
    filepath.write_text("\n".join(lines), encoding="utf-8")
        
    logger(f"[+] Fallback 주간 리포트 생성 완료: {filepath}")
    return str(filepath)
