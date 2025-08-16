import feedparser
from typing import List, Optional
from datetime import datetime
import re

from .base_collector import BaseCollector
from utils import Source, Article, ContentType

class RSSCollector(BaseCollector):
    """RSS feed toplama için özelleştirilmiş collector"""
    
    def __init__(self, config, logger, domain):
        super().__init__(config, logger, domain)
        self.min_title_length = 5
        self.min_content_length = 50
    
    async def collect_from_source(self, source: Source) -> List[Article]:
        """RSS feed'den makale topla"""
        if source.type.value != 'rss':
            return []
        
        self.logger.info(f"Collecting RSS from: {source.name} ({source.url})")
        
        try:
            # RSS feed'i parse et
            feed = await self._parse_rss_feed(source.url)
            if not feed:
                return []
            
            # Feed entries'lerini makaleye çevir
            articles = []
            for entry in feed.entries[:self.max_articles]:
                try:
                    article = self._create_article_from_entry(entry, source)
                    if article:
                        articles.append(article)
                except Exception as e:
                    self.logger.error(f"Error processing RSS entry: {e}")
                    continue
            
            # Filtreleme
            articles = self._filter_recent_content(articles)
            articles = self._filter_by_keywords(articles)
            
            self.logger.info(f"Collected {len(articles)} articles from RSS {source.name}")
            return articles
            
        except Exception as e:
            self.logger.error(f"Error collecting RSS from {source.name}: {e}")
            return []
    
    async def _parse_rss_feed(self, url: str) -> Optional[feedparser.FeedParserDict]:
        """RSS feed'i parse et"""
        try:
            # RSS içeriğini al
            content = await self._make_request(url)
            if not content:
                return None
            
            # Feedparser ile parse et
            feed = feedparser.parse(content)
            
            # Feed geçerli mi kontrol et
            if feed.bozo:
                self.logger.warning(f"RSS feed has parsing errors: {feed.bozo_exception}")
            
            if not feed.entries:
                self.logger.warning(f"No entries found in RSS feed: {url}")
                return None
            
            return feed
            
        except Exception as e:
            self.logger.error(f"Error parsing RSS feed {url}: {e}")
            return None
    
    def _create_article_from_entry(self, entry, source: Source) -> Optional[Article]:
        """RSS entry'sinden makale oluştur"""
        try:
            # Temel bilgileri al
            title = self._extract_title(entry)
            content = self._extract_content(entry)
            url = self._extract_url(entry)
            published_date = self._extract_published_date(entry)
            author = self._extract_author(entry)
            
            # Geçerlilik kontrolü
            if not self._is_valid_entry(title, content, url):
                return None
            
            # Makale oluştur
            return self._create_article(
                title=title,
                content=content,
                url=url,
                source=source,
                published_date=published_date,
                author=author
            )
            
        except Exception as e:
            self.logger.error(f"Error creating article from RSS entry: {e}")
            return None
    
    def _extract_title(self, entry) -> str:
        """Entry'den başlık çıkar"""
        # Farklı title field'larını dene
        title_fields = ['title', 'title_detail', 'name']
        
        for field in title_fields:
            if hasattr(entry, field):
                title = getattr(entry, field)
                if isinstance(title, str) and title.strip():
                    return title.strip()
                elif hasattr(title, 'value') and title.value.strip():
                    return title.value.strip()
        
        return ""
    
    def _extract_content(self, entry) -> str:
        """Entry'den içerik çıkar - summary ve content birleştir"""
        content_parts = []
        
        # Farklı content field'larını dene
        content_fields = [
            'content', 'summary', 'description', 'subtitle',
            'content_detail', 'summary_detail', 'description_detail'
        ]
        
        for field in content_fields:
            if hasattr(entry, field):
                content = getattr(entry, field)
                
                if isinstance(content, str) and content.strip():
                    cleaned_content = self._clean_html_content(content)
                    if cleaned_content:
                        content_parts.append(cleaned_content)
                
                elif hasattr(content, 'value') and content.value.strip():
                    cleaned_content = self._clean_html_content(content.value)
                    if cleaned_content:
                        content_parts.append(cleaned_content)
                
                elif isinstance(content, list) and content:
                    # İlk content item'ını al
                    first_content = content[0]
                    if hasattr(first_content, 'value') and first_content.value.strip():
                        cleaned_content = self._clean_html_content(first_content.value)
                        if cleaned_content:
                            content_parts.append(cleaned_content)
        
        # Tüm içerikleri birleştir
        if content_parts:
            combined_content = ' '.join(content_parts)
            # Duplikasyonları kaldır
            combined_content = ' '.join(dict.fromkeys(combined_content.split()))
            return combined_content
        
        return ""
    
    def _extract_url(self, entry) -> str:
        """Entry'den URL çıkar"""
        # Farklı URL field'larını dene
        url_fields = ['link', 'url', 'href']
        
        for field in url_fields:
            if hasattr(entry, field):
                url = getattr(entry, field)
                if isinstance(url, str) and url.strip():
                    return url.strip()
        
        return ""
    
    def _extract_published_date(self, entry) -> Optional[datetime]:
        """Entry'den yayın tarihi çıkar"""
        # Farklı date field'larını dene
        date_fields = [
            'published', 'published_parsed', 'updated', 'updated_parsed',
            'date', 'date_parsed', 'pubDate', 'pubDate_parsed'
        ]
        
        for field in date_fields:
            if hasattr(entry, field):
                date_value = getattr(entry, field)
                
                if isinstance(date_value, datetime):
                    return date_value
                
                elif isinstance(date_value, str):
                    try:
                        # String tarihi parse et
                        from dateutil import parser
                        return parser.parse(date_value)
                    except:
                        continue
                
                elif hasattr(date_value, 'tm_year') and date_value.tm_year > 0:
                    # Time tuple'ı datetime'a çevir
                    try:
                        return datetime(*date_value[:6])
                    except:
                        continue
        
        return None
    
    def _extract_author(self, entry) -> Optional[str]:
        """Entry'den yazar bilgisi çıkar"""
        # Farklı author field'larını dene
        author_fields = ['author', 'author_detail', 'dc_creator', 'creator']
        
        for field in author_fields:
            if hasattr(entry, field):
                author = getattr(entry, field)
                
                if isinstance(author, str) and author.strip():
                    return author.strip()
                
                elif hasattr(author, 'name') and author.name.strip():
                    return author.name.strip()
                
                elif hasattr(author, 'value') and author.value.strip():
                    return author.value.strip()
        
        return None
    
    def _clean_html_content(self, content: str) -> str:
        """HTML içeriğini temizle"""
        if not content:
            return ""
        
        # HTML tag'lerini kaldır
        content = re.sub(r'<[^>]+>', '', content)
        
        # HTML entities'leri decode et
        import html
        content = html.unescape(content)
        
        # Fazla boşlukları temizle
        content = re.sub(r'\s+', ' ', content)
        
        return content.strip()
    
    def _is_valid_entry(self, title: str, content: str, url: str) -> bool:
        """Entry geçerli mi kontrol et"""
        # Başlık kontrolü
        if not title or len(title.strip()) < self.min_title_length:
            return False
        
        # İçerik kontrolü - RSS için daha esnek
        min_content_length = 30  # RSS için daha kısa
        if not content or len(content.strip()) < min_content_length:
            return False
        
        # URL kontrolü
        if not url or not url.startswith('http'):
            return False
        
        # Spam/ads kontrolü
        spam_indicators = [
            'click here', 'subscribe now', 'buy now', 'limited time',
            'special offer', 'discount', 'sale', 'free trial',
            'sponsored', 'advertisement', 'promoted'
        ]
        
        text_lower = (title + ' ' + content).lower()
        if any(indicator in text_lower for indicator in spam_indicators):
            return False
        
        return True
    
    def _extract_metadata(self, entry) -> dict:
        """Entry'den metadata çıkar"""
        metadata = {}
        
        # Tags/categories
        if hasattr(entry, 'tags') and entry.tags:
            metadata['tags'] = [tag.term for tag in entry.tags if hasattr(tag, 'term')]
        
        # Categories
        if hasattr(entry, 'category') and entry.category:
            metadata['category'] = entry.category
        
        # Comments
        if hasattr(entry, 'comments') and entry.comments:
            metadata['comments_url'] = entry.comments
        
        # Enclosure (media files)
        if hasattr(entry, 'enclosures') and entry.enclosures:
            metadata['enclosures'] = [
                {
                    'url': enc.get('href', ''),
                    'type': enc.get('type', ''),
                    'length': enc.get('length', '')
                }
                for enc in entry.enclosures
            ]
        
        return metadata 