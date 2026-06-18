"""
SemNews: semiconductor new from KSIA
"""

from __future__ import annotations

from importlib.metadata import version, PackageNotFoundError

from semnews.scraper import fetch_news_links, extract_article_content, save_to_doc
from semnews.summarize import compile_md_to_html
from semnews.cli import main
from semnews.gui import start_gui

__all__ = ("__version__", "fetch_news_links", "extract_article_content", "save_to_doc", "compile_md_to_html", "main", "start_gui")

try:
    __version__ = version("semnews")
except PackageNotFoundError:
    __version__ = "1.0.0"

