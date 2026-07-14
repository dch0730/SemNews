import os
import json
import time
import google.generativeai as genai

CONFIG_PATH = os.path.abspath("config.json")

def _get_api_key() -> str | None:
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                config = json.load(f)
                return config.get("gemini_api_key")
        except Exception:
            return None
    return None

def validate_api_key(api_key: str) -> tuple[bool, str]:
    """
    Validates the given Gemini API key by making a lightweight request.
    Returns (True, "") if valid, (False, error_message) if invalid.
    """
    try:
        genai.configure(api_key=api_key)
        # Use list_models instead of get_model to avoid 404 on specific model versions
        models = list(genai.list_models())
        if not models:
            return False, "API 키는 유효하지만 사용 가능한 모델이 없습니다."
        return True, "API 키 인증 성공"
    except Exception as e:
        return False, str(e)

_last_request_time = 0.0

def summarize_article(text: str) -> str | None:
    """
    Summarizes the article using Gemini 1.5 Flash.
    Applies dual logic based on text length.
    """
    global _last_request_time
    
    api_key = _get_api_key()
    if not api_key:
        return None
        
    try:
        genai.configure(api_key=api_key)
        
        # 구글의 API 모델 지원 현황(2026년 기준)에 맞춰 우선순위 재조정
        # 하위 버전(더 안정적이고 저렴한)부터 우선적으로 선택되도록 배치합니다.
        preferred_models = [
            'models/gemini-2.0-flash',
            'models/gemini-2.0-flash-lite',
            'models/gemini-2.5-flash',
            'models/gemini-2.5-flash-lite',
            'models/gemini-3.1-flash-lite',
            'models/gemini-3.5-flash'
        ]
        
        available_models = [
            m.name for m in genai.list_models() 
            if 'generateContent' in m.supported_generation_methods
        ]
        
        model_name = None
        for pref in preferred_models:
            if pref in available_models:
                model_name = pref
                break
                
        # 선호 모델이 없다면, flash가 포함된 1.5 모델 중 하나를 먼저 찾고, 없으면 아무 flash나 선택
        if not model_name:
            fallback_flash = [m for m in available_models if 'flash' in m.lower()]
            if fallback_flash:
                model_name = fallback_flash[0]
            else:
                model_name = 'models/gemini-1.5-flash' # 최후의 수단
        
        model = genai.GenerativeModel(model_name)
        
        # Determine prompt based on length
        if len(text) < 1500:
            sys_instruction = (
                "너는 반도체 산업 전문 뉴스 요약기야. "
                "주어진 기사 본문을 읽고 가장 중요한 핵심 내용을 3~4줄의 글머리 기호(Bullet points) 형태로 요약해줘. "
                "반드시 '- ' 로 시작하는 형태로 간결하게 작성해."
            )
        else:
            sys_instruction = (
                "너는 반도체 산업 전문 심층 뉴스 요약기야. "
                "기사 본문을 읽고 다음의 두 가지 형태로 요약해줘:\n"
                "**📌 핵심**: (가장 중요한 내용을 1줄로 요약)\n"
                "**📝 상세**: (기사의 세부 맥락과 의미를 2~3문장의 줄글로 자연스럽게 요약)"
            )
            
        prompt = f"{sys_instruction}\n\n[기사 본문]\n{text}"
        
        # 이전 요청으로부터 4초가 경과했는지 확인하고, 부족한 시간만큼만 대기
        elapsed = time.time() - _last_request_time
        if elapsed < 4.0:
            time.sleep(4.0 - elapsed)
            
        response = model.generate_content(prompt)
        
        # 요청이 완료된 시간을 갱신
        _last_request_time = time.time()
        
        return response.text.strip()
        
    except Exception as e:
        # 에러가 나더라도 다음 호출을 대비해 시간을 갱신 (선택사항)
        _last_request_time = time.time()
        return f"[AI 요약 실패] {str(e)}"
