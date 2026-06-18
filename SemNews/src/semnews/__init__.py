"""
SemNews: semiconductor new from KSIA
"""

from __future__ import annotations

from importlib.metadata import version

from semnews.scraper import fetch_news_links, extract_article_content, save_to_doc
from semnews.summarize import compile_docx_to_html
from semnews.cli import main

__all__ = ("__version__", "fetch_news_links", "extract_article_content", "save_to_doc", "compile_docx_to_html", "main")
__version__ = version(__name__)
