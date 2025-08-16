"""
Content Cleaner Module

This module provides functionality to clean and normalize article content,
remove HTML tags, normalize text, and improve content quality.
"""

import re
import html
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
import unicodedata
from loguru import logger

from utils.models import Article
from utils.logger import Logger


class ContentCleaner:
    """Content cleaning and normalization utility."""
    
    def __init__(self, logger_instance: Optional[Logger] = None):
        """Initialize the content cleaner.
        
        Args:
            logger_instance: Logger instance for logging
        """
        self.logger = logger_instance or Logger(__name__)
        
        # Common HTML tags to remove
        self.html_tags_to_remove = [
            'script', 'style', 'nav', 'header', 'footer', 'aside',
            'iframe', 'embed', 'object', 'form', 'button', 'input'
        ]
        
        # Text patterns to clean
        self.text_patterns = [
            (r'\s+', ' '),  # Multiple whitespace to single space
            (r'\n\s*\n', '\n\n'),  # Multiple newlines to double newline
            (r'^\s+|\s+$', ''),  # Leading/trailing whitespace
        ]
        
        # Unwanted text patterns
        self.unwanted_patterns = [
            r'cookie|privacy|terms|conditions|subscribe|newsletter',
            r'click here|read more|continue reading',
            r'follow us|share this|like us',
            r'advertisement|sponsored|promoted',
        ]
    
    async def clean_article(self, article: Article) -> Article:
        """Clean and normalize an article's content.
        
        Args:
            article: Article to clean
            
        Returns:
            Cleaned article
        """
        try:
            self.logger.info(f"Cleaning article: {article.title[:50]}...")
            
            # Clean title
            article.title = await self._clean_text(article.title)
            
            # Clean content
            article.content = await self._clean_content(article.content)
            
            # Clean summary if exists
            if article.summary:
                article.summary = await self._clean_text(article.summary)
            
            # Clean description if exists (using summary field)
            if hasattr(article, 'description') and article.description:
                article.description = await self._clean_text(article.description)
            
            # Clean author if exists
            if article.author:
                article.author = await self._clean_text(article.author)
            
            # Clean tags if exists
            if article.tags:
                article.tags = [await self._clean_text(tag) for tag in article.tags]
                article.tags = [tag for tag in article.tags if tag.strip()]
            
            self.logger.info(f"Article cleaned successfully: {article.title[:50]}...")
            return article
            
        except Exception as e:
            self.logger.error(f"Error cleaning article {article.title}: {str(e)}")
            return article
    
    async def clean_articles(self, articles: List[Article]) -> List[Article]:
        """Clean multiple articles.
        
        Args:
            articles: List of articles to clean
            
        Returns:
            List of cleaned articles
        """
        self.logger.info(f"Cleaning {len(articles)} articles...")
        
        cleaned_articles = []
        for article in articles:
            try:
                cleaned_article = await self.clean_article(article)
                cleaned_articles.append(cleaned_article)
            except Exception as e:
                self.logger.error(f"Error cleaning article {article.title}: {str(e)}")
                cleaned_articles.append(article)  # Keep original if cleaning fails
        
        self.logger.info(f"Cleaned {len(cleaned_articles)} articles successfully")
        return cleaned_articles
    
    async def _clean_content(self, content: str) -> str:
        """Clean article content by removing HTML and normalizing text.
        
        Args:
            content: Raw content to clean
            
        Returns:
            Cleaned content
        """
        if not content:
            return ""
        
        try:
            # Decode HTML entities
            content = html.unescape(content)
            
            # Parse HTML
            soup = BeautifulSoup(content, 'html.parser')
            
            # Remove unwanted HTML tags
            for tag in self.html_tags_to_remove:
                for element in soup.find_all(tag):
                    element.decompose()
            
            # Remove elements with unwanted classes/IDs
            unwanted_selectors = [
                '.advertisement', '.ads', '.sponsored', '.promoted',
                '.social-share', '.newsletter', '.subscribe',
                '.cookie-notice', '.privacy-notice'
            ]
            
            for selector in unwanted_selectors:
                for element in soup.select(selector):
                    element.decompose()
            
            # Get text content
            text = soup.get_text()
            
            # Clean text patterns
            text = await self._clean_text(text)
            
            # Remove unwanted content patterns
            text = await self._remove_unwanted_content(text)
            
            return text.strip()
            
        except Exception as e:
            self.logger.error(f"Error cleaning content: {str(e)}")
            return content
    
    async def _clean_text(self, text: str) -> str:
        """Clean and normalize text.
        
        Args:
            text: Text to clean
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        try:
            # Normalize unicode characters
            text = unicodedata.normalize('NFKC', text)
            
            # Apply text patterns
            for pattern, replacement in self.text_patterns:
                text = re.sub(pattern, replacement, text, flags=re.MULTILINE)
            
            # Remove excessive punctuation
            text = re.sub(r'[.!?]{2,}', '.', text)
            text = re.sub(r'[,;]{2,}', ',', text)
            
            return text.strip()
            
        except Exception as e:
            self.logger.error(f"Error cleaning text: {str(e)}")
            return text
    
    async def _remove_unwanted_content(self, text: str) -> str:
        """Remove unwanted content patterns.
        
        Args:
            text: Text to process
            
        Returns:
            Text with unwanted content removed
        """
        try:
            # Remove unwanted patterns (case insensitive)
            for pattern in self.unwanted_patterns:
                text = re.sub(pattern, '', text, flags=re.IGNORECASE)
            
            # Remove excessive whitespace
            text = re.sub(r'\s+', ' ', text)
            
            return text.strip()
            
        except Exception as e:
            self.logger.error(f"Error removing unwanted content: {str(e)}")
            return text
    
    async def extract_main_content(self, content: str) -> str:
        """Extract main content from HTML, removing navigation and ads.
        
        Args:
            content: HTML content
            
        Returns:
            Main content text
        """
        if not content:
            return ""
        
        try:
            soup = BeautifulSoup(content, 'html.parser')
            
            # Remove navigation, ads, and other non-content elements
            selectors_to_remove = [
                'nav', 'header', 'footer', 'aside',
                '.navigation', '.menu', '.sidebar',
                '.advertisement', '.ads', '.sponsored',
                '.social-share', '.newsletter', '.subscribe',
                '.cookie-notice', '.privacy-notice',
                '.breadcrumb', '.pagination'
            ]
            
            for selector in selectors_to_remove:
                for element in soup.select(selector):
                    element.decompose()
            
            # Try to find main content area
            main_content = None
            
            # Common main content selectors
            main_selectors = [
                'main', 'article', '.content', '.post-content',
                '.entry-content', '.article-content', '.story-content'
            ]
            
            for selector in main_selectors:
                main_content = soup.select_one(selector)
                if main_content:
                    break
            
            if main_content:
                text = main_content.get_text()
            else:
                text = soup.get_text()
            
            return await self._clean_text(text)
            
        except Exception as e:
            self.logger.error(f"Error extracting main content: {str(e)}")
            return await self._clean_text(content)
    
    async def normalize_whitespace(self, text: str) -> str:
        """Normalize whitespace in text.
        
        Args:
            text: Text to normalize
            
        Returns:
            Text with normalized whitespace
        """
        if not text:
            return ""
        
        try:
            # Replace multiple spaces with single space
            text = re.sub(r' +', ' ', text)
            
            # Replace multiple newlines with double newline
            text = re.sub(r'\n\s*\n', '\n\n', text)
            
            # Remove leading/trailing whitespace
            text = text.strip()
            
            return text
            
        except Exception as e:
            self.logger.error(f"Error normalizing whitespace: {str(e)}")
            return text
    
    async def remove_duplicate_sentences(self, text: str) -> str:
        """Remove duplicate sentences from text.
        
        Args:
            text: Text to process
            
        Returns:
            Text with duplicate sentences removed
        """
        if not text:
            return ""
        
        try:
            # Split into sentences
            sentences = re.split(r'[.!?]+', text)
            
            # Remove empty sentences and normalize
            sentences = [s.strip() for s in sentences if s.strip()]
            
            # Remove duplicates while preserving order
            seen = set()
            unique_sentences = []
            
            for sentence in sentences:
                if sentence.lower() not in seen:
                    seen.add(sentence.lower())
                    unique_sentences.append(sentence)
            
            # Join sentences back
            return '. '.join(unique_sentences) + '.'
            
        except Exception as e:
            self.logger.error(f"Error removing duplicate sentences: {str(e)}")
            return text 