import sys
import os

# 현재 디렉터리를 sys.path에 추가하여 모듈을 임포트할 수 있도록 함
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from semnews.scraper import extract_article_content

url = "https://n.news.naver.com/mnews/article/015/0005309494?sid=100"
text, img = extract_article_content(url)

print("=== IMAGE ===")
print(img)
print("\n=== TEXT ===")
print(text)
