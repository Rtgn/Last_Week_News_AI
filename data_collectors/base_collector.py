"""
Base Collector Module
"""

import asyncio
import uuid
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime
import aiohttp

from utils import Config, Logger, Source, Article, DomainType
from utils.time_utils import TimeUtils

class BaseCollector(ABC):
    """Temel veri toplama sınıfı"""
    
    def __init__(self, config: Config, logger: Logger, domain: DomainType):
        self.config = config
        self.logger = logger
        self.domain = domain
        self.time_utils = TimeUtils()
        
        # HTTP ayarları
        self.session: Optional[aiohttp.ClientSession] = None
        self.max_retries = config.get_setting('data_collection.max_retries', 3)
        self.retry_delay = config.get_setting('data_collection.retry_delay', 2)
        self.request_delay = config.get_setting('data_collection.request_delay', [1, 3])
        
        # Cache ayarları
        self._cache = {}
        self.cache_duration = config.get_setting('data_collection.cache_duration', 300)
        
        # Toplama ayarları
        self.max_articles = config.get_setting('data_collection.max_articles', 10)
        self.collected_articles = []
    
    async def __aenter__(self):
        """Async context manager entry"""
        timeout = aiohttp.ClientTimeout(total=45)  # Daha uzun timeout
        connector = aiohttp.TCPConnector(
            limit=20,  # Daha fazla bağlantı
            limit_per_host=10,  # Host başına daha fazla
            ttl_dns_cache=300,
            use_dns_cache=True,
            enable_cleanup_closed=True,  # Kapalı bağlantıları temizle
            keepalive_timeout=30  # Keep-alive timeout
        )
        
        # Gelişmiş header'lar
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9,tr;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        }
        
        self.session = aiohttp.ClientSession(
            timeout=timeout,
            connector=connector,
            headers=headers
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    @abstractmethod
    async def collect_from_source(self, source: Source) -> List[Article]:
        """Kaynaktan veri topla - abstract method"""
        pass
    
    async def collect_all(self) -> List[Article]:
        """Tüm kaynaklardan veri topla"""
        sources = self._get_sources()
        all_articles = []
        
        for source in sources:
            try:
                articles = await self.collect_from_source(source)
                all_articles.extend(articles)
                self.logger.info(f"Collected {len(articles)} articles from {source.name}")
                
                # Rate limiting
                await asyncio.sleep(self._get_random_delay())
                
            except Exception as e:
                self.logger.error(f"Error collecting from {source.name}: {e}")
                continue
        
        self.collected_articles = all_articles
        return all_articles
    
    def _get_sources(self) -> List[Source]:
        """Domain için kaynakları al"""
        sources = []
        domain_sources = self.config.get_source(self.domain.value)
        
        for source_type, source_list in domain_sources.items():
            for source_data in source_list:
                try:
                    source = Source(
                        name=source_data['name'],
                        url=source_data['url'],
                        type=source_data['type'],
                        language=source_data['language'],
                        reliability=source_data['reliability']
                    )
                    sources.append(source)
                except Exception as e:
                    self.logger.error(f"Error creating source {source_data.get('name', 'Unknown')}: {e}")
                    continue
        
        return sources
    
    async def _make_request(self, url: str, headers: Dict[str, str] = None) -> Optional[str]:
        """HTTP isteği yap - retry mekanizması ile"""
        if not self.session:
            raise RuntimeError("Session not initialized. Use async context manager.")
        
        # Cache kontrolü
        cache_key = f"{url}_{hash(str(headers) if headers else '')}"
        if cache_key in self._cache:
            cache_time, cache_data = self._cache[cache_key]
            if (datetime.now() - cache_time).seconds < self.cache_duration:
                self.logger.debug(f"Cache hit for {url}")
                return cache_data
        
        for attempt in range(self.max_retries):
            try:
                # Rate limiting - her deneme için daha uzun bekle
                delay = self._get_random_delay() + (attempt * 2)
                await asyncio.sleep(delay)
                
                # Farklı User-Agent'lar dene
                user_agents = [
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0',
                    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:109.0) Gecko/20100101 Firefox/121.0'
                ]
                
                current_user_agent = user_agents[attempt % len(user_agents)]
                
                # Site-specific header'lar
                site_headers = {}
                if 'bookriot.com' in url:
                    site_headers = {
                        'Referer': 'https://www.google.com/',
                        'Origin': 'https://bookriot.com',
                        'Sec-Fetch-Site': 'same-origin'
                    }
                elif 'lithub.com' in url:
                    site_headers = {
                        'Referer': 'https://www.google.com/',
                        'Origin': 'https://lithub.com',
                        'Sec-Fetch-Site': 'same-origin'
                    }
                elif 'theguardian.com' in url:
                    site_headers = {
                        'Referer': 'https://www.google.com/',
                        'Origin': 'https://www.theguardian.com',
                        'Sec-Fetch-Site': 'same-origin'
                    }
                elif 'nytimes.com' in url:
                    site_headers = {
                        'Referer': 'https://www.google.com/',
                        'Origin': 'https://www.nytimes.com',
                        'Sec-Fetch-Site': 'same-origin'
                    }
                else:
                    site_headers = {
                        'Referer': 'https://www.google.com/',
                        'Sec-Fetch-Site': 'none'
                    }
                
                request_headers = {
                    'User-Agent': current_user_agent,
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.9,tr;q=0.8',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'DNT': '1',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1',
                    'Sec-Fetch-Dest': 'document',
                    'Sec-Fetch-Mode': 'navigate',
                    'Cache-Control': 'max-age=0',
                    **site_headers
                }
                
                if headers:
                    request_headers.update(headers)
                
                async with self.session.get(url, headers=request_headers) as response:
                    if response.status == 200:
                        content = await response.text()
                        self._cache[cache_key] = (datetime.now(), content)
                        return content
                    elif response.status == 403:
                        self.logger.warning(f"HTTP 403 for {url} (attempt {attempt + 1})")
                        if attempt < self.max_retries - 1:
                            await asyncio.sleep(self.retry_delay * 2)
                        continue
                    elif response.status == 429:
                        self.logger.warning(f"Rate limit (429) for {url}, attempt {attempt + 1}/{self.max_retries}")
                        if attempt < self.max_retries - 1:
                            await asyncio.sleep(self.retry_delay * (attempt + 1))
                        continue
                    else:
                        self.logger.warning(f"HTTP {response.status} for {url}")
                        if attempt < self.max_retries - 1:
                            await asyncio.sleep(self.retry_delay)
                        continue
                        
            except Exception as e:
                self.logger.error(f"Request error for {url} (attempt {attempt + 1}): {e}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay)
                    continue
        
        return None
    
    def _get_random_delay(self) -> float:
        """Rastgele gecikme süresi"""
        import random
        return random.uniform(self.request_delay[0], self.request_delay[1])
    
    def _create_article(self, title: str, content: str, url: str, source: Source, 
                       published_date: datetime = None, author: str = None) -> Article:
        """Makale oluştur"""
        article_id = str(uuid.uuid4())
        
        return Article(
            id=article_id,
            title=title,
            content=content,
            url=url,
            source=source,
            domain=self.domain,
            published_date=published_date,
            author=author,
            collected_at=datetime.now()
        )
    
    def _filter_recent_content(self, articles: List[Article], max_days: int = 90) -> List[Article]:  # 30'dan 90'a çıkarıldı
        """Son N gün içindeki içerikleri filtrele - Daha esnek"""
        filtered_articles = []
        removed_by_date = 0
        removed_by_content = 0
        
        for article in articles:
            # Yayın tarihi varsa kontrol et
            if article.published_date:
                if self.time_utils.is_within_days(article.published_date, max_days):
                    filtered_articles.append(article)
                else:
                    removed_by_date += 1
                    self.logger.debug(f"📅 Removed by date: {article.title[:50]}... (published: {article.published_date})")
            else:
                # Tarih yoksa çok daha esnek - sadece çok eski içerikleri filtrele
                if self.time_utils.is_recent_content(article.content, max_days * 2):  # 2 kat daha esnek
                    filtered_articles.append(article)
                else:
                    removed_by_content += 1
                    self.logger.debug(f"📅 Removed by content analysis: {article.title[:50]}...")
        
        self.logger.info(f"📅 Date filter: {len(articles)} -> {len(filtered_articles)} (removed: {removed_by_date + removed_by_content})")
        return filtered_articles
    
    def _filter_by_keywords(self, articles: List[Article]) -> List[Article]:
        """Anahtar kelimelere göre filtrele - Daha esnek"""
        keywords = self.config.get_keywords(self.domain.value, 'primary_keywords')
        exclude_keywords = self.config.get_keywords(self.domain.value, 'exclude_keywords')
        
        # Eğer hiç keyword yoksa, tüm makaleleri kabul et
        if not keywords:
            self.logger.info(f"🔍 No keywords configured for {self.domain.value}, accepting all articles")
            return articles
        
        filtered_articles = []
        removed_by_exclude = 0
        removed_by_keywords = 0
        
        for article in articles:
            title_lower = article.title.lower()
            content_lower = article.content.lower()
            
            # Hariç tutulacak kelimeleri kontrol et - daha katı
            has_exclude = any(keyword.lower() in title_lower or keyword.lower() in content_lower 
                            for keyword in exclude_keywords)
            
            if has_exclude:
                removed_by_exclude += 1
                self.logger.debug(f"🚫 Removed by exclude keyword: {article.title[:50]}...")
                continue
            
            # Anahtar kelimeleri kontrol et - daha esnek
            has_keyword = any(keyword.lower() in title_lower or keyword.lower() in content_lower 
                            for keyword in keywords)
            
            if has_keyword:
                filtered_articles.append(article)
            else:
                # Keyword yoksa da kabul et (çok esnek)
                filtered_articles.append(article)
                self.logger.debug(f"✅ Accepted without keyword match: {article.title[:50]}...")
        
        self.logger.info(f"🔍 Keyword filter: {len(articles)} -> {len(filtered_articles)} (removed by exclude: {removed_by_exclude})")
        return filtered_articles
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Toplama istatistiklerini döndür"""
        return {
            'domain': self.domain.value,
            'total_collected': len(self.collected_articles),
            'recent_filtered': len(self._filter_recent_content(self.collected_articles)),
            'keyword_filtered': len(self._filter_by_keywords(self.collected_articles)),
            'collection_time': datetime.now()
        } 