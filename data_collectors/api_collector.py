import json
import asyncio
import aiohttp
from typing import List, Optional, Dict, Any
from datetime import datetime
import subprocess
import sys

from .base_collector import BaseCollector
from utils import Source, Article, ContentType

class APICollector(BaseCollector):
    """Genel API veri toplama için özelleştirilmiş collector"""
    
    def __init__(self, config, logger, domain):
        super().__init__(config, logger, domain)
    
    async def collect_from_source(self, source: Source) -> List[Article]:
        """API'den veri topla"""
        if source.type.value not in ['academic', 'blog']:
            return []
        
        self.logger.info(f"Collecting from API: {source.name} ({source.url})")
        
        try:
            # API endpoint'ine istek yap
            data = await self._fetch_api_data(source.url)
            if not data:
                return []
            
            # Veriyi makaleye çevir
            articles = []
            for item in data[:self.max_articles]:
                try:
                    article = self._create_article_from_api_data(item, source)
                    if article:
                        articles.append(article)
                except Exception as e:
                    self.logger.error(f"Error processing API item: {e}")
                    continue
            
            # Filtreleme
            articles = self._filter_recent_content(articles)
            articles = self._filter_by_keywords(articles)
            
            self.logger.info(f"Collected {len(articles)} articles from API {source.name}")
            return articles
            
        except Exception as e:
            self.logger.error(f"Error collecting from API {source.name}: {e}")
            return []
    
    async def collect_from_google_search(self, query: str, max_results: int = 10) -> List[Article]:
        """Google Search Tool kullanarak arama yap"""
        self.logger.info(f"🔍 Google Search Tool ile arama: '{query}'")
        
        try:
            # Daha uzun rate limiting
            rate_limit_delay = self.config.get_setting('data_collection.google_search.rate_limit_delay', 5)
            await asyncio.sleep(rate_limit_delay)
            
            # Google Search Tool'u çağır
            search_results = await self._call_google_search_tool(query, max_results)
            if not search_results:
                self.logger.warning(f"Google Search Tool'dan sonuç alınamadı: '{query}'")
                return []
            
            # Sonuçları makaleye çevir
            articles = []
            for result in search_results:
                try:
                    article = await self._create_article_from_search_result(result, query)
                    if article:
                        articles.append(article)
                except Exception as e:
                    self.logger.error(f"Search result'tan makale oluşturma hatası: {e}")
                    continue
            
            # Filtreleme - daha esnek
            articles = self._filter_recent_content(articles)
            # Keyword filtrelemeyi geçici olarak kapat
            # articles = self._filter_by_keywords(articles)
            
            self.logger.info(f"Google Search: '{query}' aramasından {len(articles)} makale")
            return articles
            
        except Exception as e:
            self.logger.error(f"Google Search Tool hatası: {e}")
            return []
    
    async def _fetch_api_data(self, url: str) -> Optional[List[Dict[str, Any]]]:
        """API'den veri al"""
        try:
            # JSON response al
            response_text = await self._make_request(url)
            if not response_text:
                return None
            
            # JSON parse et
            data = json.loads(response_text)
            
            # Veri yapısını kontrol et
            if isinstance(data, list):
                return data
            elif isinstance(data, dict):
                # Yaygın API response formatları
                if 'items' in data:
                    return data['items']
                elif 'results' in data:
                    return data['results']
                elif 'data' in data:
                    return data['data']
                elif 'articles' in data:
                    return data['articles']
                elif 'posts' in data:
                    return data['posts']
                else:
                    # Tek item olarak döndür
                    return [data]
            
            return None
            
        except json.JSONDecodeError as e:
            self.logger.error(f"JSON decode error for {url}: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Error fetching API data from {url}: {e}")
            return None
    
    async def _call_google_search_tool(self, query: str, max_results: int) -> Optional[List[Dict[str, Any]]]:
        """Google Search Tool'u çağır"""
        try:
            self.logger.debug(f"Google Search Tool çağrılıyor: {query}")
            
            # Google Custom Search API kullan
            api_key = self.config.get_google_search_api_key()
            search_engine_id = self.config.get_google_search_engine_id()
            
            if not api_key or not search_engine_id:
                self.logger.warning("Google Search API anahtarı veya Search Engine ID bulunamadı. Simülasyon kullanılıyor.")
                return await self._simulate_google_search(query, max_results)
            
            return await self._real_google_search(query, max_results, api_key, search_engine_id)
            
        except Exception as e:
            self.logger.error(f"Google Search Tool çağrı hatası: {e}")
            return await self._simulate_google_search(query, max_results)
    
    async def _simulate_google_search(self, query: str, max_results: int) -> List[Dict[str, Any]]:
        """Google Search simülasyonu (geçici)"""
        # Bu fonksiyon gerçek tool entegrasyonu ile değiştirilecek
        self.logger.warning("⚠️ Google Search Tool henüz entegre edilmedi. Simülasyon kullanılıyor.")
        
        # Basit simülasyon sonuçları
        return [
            {
                'title': f'Simulated result for: {query}',
                'url': f'https://example.com/search-result-1',
                'snippet': f'This is a simulated search result for the query: {query}',
                'source': 'Google Search Tool (Simulated)'
            }
        ]
    
    async def _real_google_search(self, query: str, max_results: int, api_key: str, search_engine_id: str) -> List[Dict[str, Any]]:
        """Gerçek Google Custom Search API kullan"""
        max_retries = 3
        base_delay = 10  # 10 saniye base delay
        
        for attempt in range(max_retries):
            try:
                import aiohttp
                
                # Google Custom Search API endpoint
                url = "https://www.googleapis.com/customsearch/v1"
                
                params = {
                    'key': api_key,
                    'cx': search_engine_id,
                    'q': query,
                    'num': min(max_results, 10),  # Google API maksimum 10 sonuç
                    'dateRestrict': 'd7',  # Son 7 gün
                    'sort': 'date'  # Tarihe göre sırala
                }
                
                # Her denemeden önce bekle
                if attempt > 0:
                    delay = base_delay * (2 ** attempt)  # Exponential backoff
                    self.logger.info(f"Rate limit nedeniyle {delay} saniye bekleniyor...")
                    await asyncio.sleep(delay)
                
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, params=params) as response:
                        if response.status == 200:
                            data = await response.json()
                            
                            if 'items' not in data:
                                self.logger.warning(f"Google Search sonuç bulunamadı: {query}")
                                return []
                            
                            results = []
                            for item in data['items']:
                                result = {
                                    'title': item.get('title', ''),
                                    'url': item.get('link', ''),
                                    'snippet': item.get('snippet', ''),
                                    'source': 'Google Search Tool'
                                }
                                results.append(result)
                            
                            self.logger.info(f"Google Search: {query} için {len(results)} sonuç bulundu")
                            return results
                        elif response.status == 429:
                            self.logger.error(f"Google Search API hatası: 429 (Rate Limit) - Deneme {attempt + 1}/{max_retries}")
                            if attempt < max_retries - 1:
                                continue
                            else:
                                self.logger.error("Rate limit aşıldı, Google Search atlanıyor")
                                return []
                        else:
                            self.logger.error(f"Google Search API hatası: {response.status}")
                            return []
                            
            except Exception as e:
                self.logger.error(f"Google Search API hatası: {e}")
                if attempt < max_retries - 1:
                    continue
                return []
        
        return []
    
    async def _create_article_from_search_result(self, result: Dict[str, Any], query: str) -> Optional[Article]:
        """Search result'tan makale oluştur"""
        try:
            title = result.get('title', '')
            url = result.get('url', '')
            snippet = result.get('snippet', '')
            source_name = result.get('source', 'Google Search')
            
            # Geçerlilik kontrolü - daha esnek
            if not title:
                title = f"Search result for: {query}"
            if not url:
                return None
            
            # Makale içeriğini al (URL'den scrape et)
            content = await self._scrape_article_content(url)
            if not content:
                content = snippet  # Fallback olarak snippet kullan
            if not content:
                content = f"Search result for query: {query}. Title: {title}"
            
            # Source oluştur
            try:
                source = Source(
                    name=source_name,
                    url=url,
                    type=ContentType.WEB,
                    language='en',
                    reliability=0.7
                )
            except Exception as source_error:
                self.logger.error(f"Source oluşturma hatası: {source_error}")
                # Fallback source
                source = Source(
                    name="Google Search",
                    url=url,
                    type=ContentType.WEB,
                    language='en',
                    reliability=0.7
                )
            
            # Makale oluştur
            try:
                return self._create_article(
                    title=title,
                    content=content,
                    url=url,
                    source=source,
                    published_date=None,
                    author=None
                )
            except Exception as article_error:
                self.logger.error(f"Makale oluşturma hatası: {article_error}")
                return None
            
        except Exception as e:
            self.logger.error(f"Search result'tan makale oluşturma hatası: {e}")
            return None
    
    async def _scrape_article_content(self, url: str) -> Optional[str]:
        """URL'den makale içeriğini scrape et"""
        try:
            # Ayrı session kullan
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        content = await response.text()
                        return content[:1000]  # İlk 1000 karakter
                    else:
                        return None
            
        except Exception as e:
            self.logger.error(f"Article content scrape hatası: {e}")
            return None
    
    def _create_article_from_api_data(self, item: Dict[str, Any], source: Source) -> Optional[Article]:
        """API verisinden makale oluştur"""
        try:
            # Yaygın field isimlerini dene
            title = self._extract_field(item, ['title', 'name', 'headline', 'subject'])
            content = self._extract_field(item, ['content', 'body', 'text', 'description', 'summary', 'abstract'])
            url = self._extract_field(item, ['url', 'link', 'href', 'permalink'])
            published_date = self._extract_date_field(item)
            author = self._extract_field(item, ['author', 'creator', 'writer', 'byline'])
            
            # Geçerlilik kontrolü
            if not self._is_valid_api_item(title, content, url):
                return None
            
            # Makale oluştur
            article = self._create_article(
                title=title,
                content=content,
                url=url,
                source=source,
                published_date=published_date,
                author=author
            )
            
            # Metadata ekle
            article.metadata.update(self._extract_metadata(item))
            
            return article
            
        except Exception as e:
            self.logger.error(f"Error creating article from API data: {e}")
            return None
    
    def _extract_field(self, item: Dict[str, Any], field_names: List[str]) -> str:
        """Farklı field isimlerini dene"""
        for field_name in field_names:
            if field_name in item and item[field_name]:
                value = item[field_name]
                if isinstance(value, str):
                    return value.strip()
                elif isinstance(value, dict) and 'value' in value:
                    return str(value['value']).strip()
        
        return ""
    
    def _extract_date_field(self, item: Dict[str, Any]) -> Optional[datetime]:
        """Tarih field'ını çıkar"""
        date_fields = [
            'published_date', 'published_at', 'created_at', 'created_date',
            'updated_at', 'updated_date', 'date', 'timestamp', 'pub_date',
            'publish_date', 'publication_date', 'release_date'
        ]
        
        for field_name in date_fields:
            if field_name in item and item[field_name]:
                date_value = item[field_name]
                
                if isinstance(date_value, str):
                    try:
                        from dateutil import parser
                        return parser.parse(date_value)
                    except:
                        continue
                
                elif isinstance(date_value, (int, float)):
                    try:
                        return datetime.fromtimestamp(date_value)
                    except:
                        continue
        
        return None
    
    def _is_valid_api_item(self, title: str, content: str, url: str) -> bool:
        """API item'ı geçerli mi kontrol et"""
        # Başlık kontrolü
        if not title or len(title.strip()) < self.min_title_length:
            return False
        
        # İçerik kontrolü
        if not content or len(content.strip()) < self.min_content_length:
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
    
    def _extract_metadata(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """API item'ından metadata çıkar"""
        metadata = {}
        
        # Tags/categories
        for field in ['tags', 'categories', 'keywords', 'topics']:
            if field in item and item[field]:
                metadata[field] = item[field]
        
        # ID fields
        for field in ['id', 'uuid', 'guid', 'article_id']:
            if field in item and item[field]:
                metadata[field] = item[field]
        
        # Statistics
        for field in ['views', 'read_count', 'view_count', 'likes', 'comments']:
            if field in item and item[field]:
                metadata[field] = item[field]
        
        # Language
        if 'language' in item:
            metadata['language'] = item['language']
        
        # Source specific fields
        if 'source' in item:
            metadata['source_name'] = item['source']
        
        return metadata
    
    async def _make_authenticated_request(self, url: str, headers: Dict[str, str] = None) -> Optional[str]:
        """Kimlik doğrulamalı API isteği yap"""
        # API key varsa ekle
        api_key = self.config.get_openai_api_key()  # Örnek olarak OpenAI key kullanıyoruz
        if api_key:
            if not headers:
                headers = {}
            headers['Authorization'] = f'Bearer {api_key}'
        
        return await self._make_request(url, headers)
    
    def _handle_pagination(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Sayfalama bilgisini işle"""
        items = []
        
        # İlk sayfa verilerini al
        if 'items' in data:
            items.extend(data['items'])
        elif 'results' in data:
            items.extend(data['results'])
        
        # Sonraki sayfa var mı kontrol et
        next_page = data.get('next_page', data.get('next', None))
        if next_page:
            # Burada recursive olarak sonraki sayfaları alabiliriz
            # Şimdilik sadece ilk sayfayı döndürüyoruz
            pass
        
        return items 