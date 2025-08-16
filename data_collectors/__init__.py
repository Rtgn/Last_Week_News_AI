"""
GeçenHaftaAi - Data Collectors
"""

from .base_collector import BaseCollector
from .web_scraper import WebScraper
from .rss_collector import RSSCollector
from .youtube_collector import YouTubeCollector
from .api_collector import APICollector
__all__ = [
    'BaseCollector',
    'WebScraper', 
    'RSSCollector',
    'YouTubeCollector',
    'APICollector'
] 