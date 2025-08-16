import re
import asyncio
from typing import List, Optional, Dict, Any, Set
from datetime import datetime
from pathlib import Path
from bs4 import BeautifulSoup
import newspaper
from urllib.parse import urljoin, urlparse, parse_qs
import hashlib
from dataclasses import dataclass

from .base_collector import BaseCollector
from utils import Source, Article, ContentType

@dataclass
class LinkInfo:
    """Link bilgilerini tutmak için"""
    url: str
    text: str
    title: str
    score: float
    is_article: bool
    depth: int

class WebScraper(BaseCollector):
    """Akıllı web scraping için geliştirilmiş collector"""
    
    def __init__(self, config, logger, domain):
        super().__init__(config, logger, domain)
        self.min_content_length = config.get_setting('data_collection.min_content_length', 100)
        self.min_title_length = config.get_setting('data_collection.min_title_length', 5)
        self.max_depth = config.get_setting('data_collection.max_depth', 3)
        self.max_links_per_page = config.get_setting('data_collection.max_links_per_page', 50)
        self.visited_urls: Set[str] = set()
        self.article_cache: Dict[str, Optional[Article]] = {}
        
    async def collect_from_source(self, source: Source) -> List[Article]:
        """Akıllı makale toplama - Çok seviyeli ve esnek"""
        if source.type.value != 'news':
            return []
        
        self.logger.info(f"🔍 Akıllı scraping başlatılıyor: {source.name} ({source.url})")
        
        try:
            # Ana sayfayı analiz et
            initial_links = await self._analyze_page_for_links(source.url, source, depth=0)
            self.logger.info(f"📊 Ana sayfada {len(initial_links)} potansiyel link bulundu")
            
            # Tüm linkleri topla (recursive)
            all_links = await self._collect_all_links_recursively(initial_links, source)
            self.logger.info(f"📈 Toplam {len(all_links)} benzersiz link toplandı")
            
            # Makaleleri çıkar
            articles = await self._extract_articles_from_links(all_links, source)
            
            # Filtreleme
            articles = self._filter_recent_content(articles, max_days=30)
            articles = self._filter_by_keywords(articles)
            
            self.logger.info(f"✅ {source.name} için {len(articles)} makale başarıyla toplandı")
            return articles
            
        except Exception as e:
            self.logger.error(f"❌ {source.name} scraping hatası: {e}")
            return []
    
    async def _analyze_page_for_links(self, url: str, source: Source, depth: int = 0) -> List[LinkInfo]:
        """Sayfayı analiz ederek akıllı link tespiti yap"""
        try:
            html_content = await self._make_request(url)
            if not html_content:
                return []
            
            soup = BeautifulSoup(html_content, 'html.parser')
            links = []
            
            # Tüm linkleri bul
            all_links = soup.find_all('a', href=True)
            
            for link in all_links:
                href = link.get('href', '').strip()
                if not href:
                    continue
                
                # URL'yi normalize et
                full_url = urljoin(url, href)
                
                # Aynı domain kontrolü
                if not self._is_same_domain(full_url, source.url):
                    continue
                
                # Zaten ziyaret edilmiş mi?
                if full_url in self.visited_urls:
                    continue
                
                # Link bilgilerini çıkar
                link_text = link.get_text().strip()
                link_title = link.get('title', '').strip()
                
                # Link skorunu hesapla
                score = self._calculate_link_score(link, link_text, link_title, full_url, depth)
                
                # Makale olup olmadığını tahmin et
                is_article = self._predict_if_article(link, link_text, link_title, full_url, score)
                
                link_info = LinkInfo(
                    url=full_url,
                    text=link_text,
                    title=link_title,
                    score=score,
                    is_article=is_article,
                    depth=depth
                )
                
                links.append(link_info)
            
            # Skora göre sırala ve limit uygula
            links.sort(key=lambda x: x.score, reverse=True)
            return links[:self.max_links_per_page]
            
        except Exception as e:
            self.logger.error(f"Sayfa analiz hatası {url}: {e}")
            return []
    
    def _calculate_link_score(self, link_element, link_text: str, link_title: str, url: str, depth: int) -> float:
        """Link'in makale olma olasılığını hesapla"""
        score = 0.0
        
        # URL analizi
        parsed_url = urlparse(url)
        path = parsed_url.path.lower()
        
        # URL pattern skorları
        url_patterns = {
            # Yüksek skor - Kesin makale
            r'/article/': 10.0,
            r'/news/': 9.0,
            r'/story/': 9.0,
            r'/post/': 8.0,
            r'/blog/': 8.0,
            r'/content/': 7.0,
            r'/books/': 9.0,
            r'/book/': 9.0,
            r'/review/': 8.0,
            r'/literature/': 9.0,
            r'/culture/': 7.0,
            r'/arts/': 7.0,
            r'/publishing/': 8.0,
            r'/author/': 7.0,
            r'/writer/': 7.0,
            r'/interview/': 8.0,
            r'/feature/': 8.0,
            r'/analysis/': 8.0,
            r'/commentary/': 8.0,
            r'/opinion/': 8.0,
            r'/editorial/': 8.0,
            r'/column/': 8.0,
            r'/essay/': 8.0,
            r'/criticism/': 8.0,
            r'/discussion/': 7.0,
            r'/debate/': 7.0,
            r'/perspective/': 7.0,
            r'/insight/': 7.0,
            r'/viewpoint/': 7.0,
            r'/thoughts/': 6.0,
            r'/reflection/': 6.0,
            r'/examination/': 7.0,
            r'/exploration/': 7.0,
            r'/investigation/': 7.0,
            r'/study/': 7.0,
            r'/research/': 7.0,
            r'/report/': 7.0,
            r'/coverage/': 7.0,
            r'/update/': 6.0,
            r'/announcement/': 6.0,
            r'/release/': 6.0,
            r'/publication/': 7.0,
            r'/excerpt/': 7.0,
            r'/preview/': 6.0,
            r'/summary/': 6.0,
            r'/overview/': 6.0,
            r'/introduction/': 6.0,
            r'/conclusion/': 6.0,
            r'/epilogue/': 6.0,
            r'/prologue/': 6.0,
            r'/chapter/': 7.0,
            r'/section/': 6.0,
            r'/part/': 6.0,
            r'/volume/': 6.0,
            r'/issue/': 6.0,
            r'/edition/': 6.0,
            r'/version/': 5.0,
            
            # Tarih pattern'leri
            r'/\d{4}/\d{2}/\d{2}/': 8.0,
            r'/\d{4}/\d{2}/': 7.0,
            r'/\d{4}/': 6.0,
            
            # Düşük skor - Muhtemelen kategori
            r'/category/': 2.0,
            r'/tag/': 2.0,
            r'/tags/': 2.0,
            r'/page/': 1.0,
            r'/search/': 1.0,
            r'/about/': 1.0,
            r'/contact/': 1.0,
            r'/privacy/': 1.0,
            r'/terms/': 1.0,
            r'/advertise/': 1.0,
            r'/subscribe/': 1.0,
            r'/newsletter/': 1.0,
            r'/rss/': 1.0,
            r'/feed/': 1.0,
            r'/sitemap/': 1.0,
            r'/login': 1.0,
            r'/register': 1.0,
            r'/cart/': 1.0,
            r'/checkout/': 1.0,
            r'/account/': 1.0,
            r'/profile/': 1.0,
            r'/settings/': 1.0,
            r'/admin/': 1.0,
            r'/wp-admin/': 1.0,
            r'/wp-login/': 1.0,
            r'/dashboard/': 1.0,
            r'/backend/': 1.0,
            r'/cpanel/': 1.0,
            r'/phpmyadmin/': 1.0,
            r'/webmail/': 1.0,
            r'/ftp/': 1.0,
            r'/api/': 1.0,
            r'/ajax/': 1.0,
            r'/json/': 1.0,
            r'/xml/': 1.0,
            r'/rdf/': 1.0,
            r'/atom/': 1.0,
            r'/robots.txt': 0.0,
            r'/.htaccess': 0.0,
            r'/.env': 0.0,
            r'/favicon.ico': 0.0,
            r'/apple-touch-icon': 0.0,
            r'/manifest.json': 0.0,
            r'/sitemap.xml': 0.0,
            r'/404': 0.0,
            r'/500': 0.0,
            r'/error': 0.0,
            r'/maintenance': 0.0,
            r'/under-construction': 0.0,
        }
        
        # URL pattern skorlarını uygula
        for pattern, pattern_score in url_patterns.items():
            if re.search(pattern, path, re.IGNORECASE):
                score += pattern_score
                break
        
        # Link metni analizi
        if link_text:
            # Uzunluk skoru
            if len(link_text) > 20:
                score += 3.0
            elif len(link_text) > 10:
                score += 2.0
            elif len(link_text) > 5:
                score += 1.0
            
            # Makale göstergeleri
            article_indicators = [
                'read more', 'continue reading', 'full story', 'full article',
                'read full', 'read complete', 'read entire', 'read whole',
                'devamını oku', 'tam metin', 'tam makale', 'tam hikaye',
                'tümünü oku', 'devamı', 'daha fazla', 'detaylar'
            ]
            
            for indicator in article_indicators:
                if indicator.lower() in link_text.lower():
                    score += 2.0
        
        # Link title analizi
        if link_title:
            if len(link_title) > 10:
                score += 1.0
        
        # HTML class/id analizi
        classes = link_element.get('class', [])
        element_id = link_element.get('id', '')
        
        article_classes = [
            'article', 'post', 'entry', 'story', 'news', 'blog', 'content',
            'read-more', 'continue', 'full-story', 'full-article',
            'read-full', 'read-complete', 'read-entire', 'read-whole'
        ]
        
        for class_name in classes:
            if any(art_class in class_name.lower() for art_class in article_classes):
                score += 2.0
        
        if element_id:
            if any(art_class in element_id.lower() for art_class in article_classes):
                score += 2.0
        
        # Derinlik cezası
        score -= depth * 0.5
        
        # Query parametreleri cezası
        if '?' in url:
            score -= 1.0
        
        # Anchor cezası
        if '#' in url:
            score -= 0.5
        
        return max(0.0, score)
    
    def _predict_if_article(self, link_element, link_text: str, link_title: str, url: str, score: float) -> bool:
        """Link'in makale olup olmadığını tahmin et"""
        # Yüksek skorlu linkler muhtemelen makale
        if score >= 7.0:
            return True
        
        # Orta skorlu linkler - ek kontroller
        if score >= 4.0:
            # Link metni anlamlı mı?
            if link_text and len(link_text) > 10:
                return True
            
            # URL path'i anlamlı mı?
            parsed_url = urlparse(url)
            if parsed_url.path and len(parsed_url.path) > 3:
                return True
        
        # Düşük skorlu linkler muhtemelen kategori
        return False
    
    async def _collect_all_links_recursively(self, initial_links: List[LinkInfo], source: Source) -> List[LinkInfo]:
        """Tüm linkleri recursive olarak topla"""
        all_links = initial_links.copy()
        self.visited_urls.add(source.url)
        
        # İlk seviye linkleri işle
        for link_info in initial_links:
            self.visited_urls.add(link_info.url)
            
            # Eğer makale değilse ve derinlik limiti aşılmamışsa, recursive olarak ara
            if not link_info.is_article and link_info.depth < self.max_depth:
                try:
                    sub_links = await self._analyze_page_for_links(link_info.url, source, link_info.depth + 1)
                    
                    # Yeni linkleri ekle
                    for sub_link in sub_links:
                        if sub_link.url not in self.visited_urls:
                            all_links.append(sub_link)
                            self.visited_urls.add(sub_link.url)
                    
                    self.logger.debug(f"📂 {link_info.url} sayfasından {len(sub_links)} alt link bulundu")
                    
                    # Rate limiting
                    await asyncio.sleep(1)
                    
                except Exception as e:
                    self.logger.error(f"Alt sayfa analiz hatası {link_info.url}: {e}")
                    continue
        
        # Duplikasyonları kaldır
        unique_links = []
        seen_urls = set()
        
        for link_info in all_links:
            if link_info.url not in seen_urls:
                unique_links.append(link_info)
                seen_urls.add(link_info.url)
        
        return unique_links
    
    async def _extract_articles_from_links(self, links: List[LinkInfo], source: Source) -> List[Article]:
        """Link'lerden makaleleri çıkar"""
        articles = []
        successful_scrapes = 0
        failed_scrapes = 0
        
        # Sadece makale olabilecek linkleri işle
        article_links = [link for link in links if link.is_article]
        
        self.logger.info(f"📄 {len(article_links)} potansiyel makale linki işlenecek")
        
        for i, link_info in enumerate(article_links[:self.max_articles]):
            self.logger.debug(f"🔍 Makale {i+1}/{min(len(article_links), self.max_articles)}: {link_info.url}")
            
            try:
                # Cache kontrolü
                if link_info.url in self.article_cache:
                    article = self.article_cache[link_info.url]
                    if article:
                        articles.append(article)
                        successful_scrapes += 1
                    continue
                
                # Makaleyi çıkar
                article = await self._scrape_article_intelligent(link_info, source)
                
                # Cache'e kaydet
                self.article_cache[link_info.url] = article
                
                if article:
                    articles.append(article)
                    successful_scrapes += 1
                    self.logger.debug(f"✅ Başarılı: {article.title[:50]}...")
                else:
                    failed_scrapes += 1
                    self.logger.debug(f"❌ Başarısız: {link_info.url}")
                
                # Rate limiting
                await asyncio.sleep(1)
                
            except Exception as e:
                failed_scrapes += 1
                self.logger.error(f"Makale çıkarma hatası {link_info.url}: {e}")
                continue
        
        self.logger.info(f"📊 Makale çıkarma özeti:")
        self.logger.info(f"   - İşlenen: {min(len(article_links), self.max_articles)}")
        self.logger.info(f"   - Başarılı: {successful_scrapes}")
        self.logger.info(f"   - Başarısız: {failed_scrapes}")
        self.logger.info(f"   - Başarı oranı: {(successful_scrapes / max(min(len(article_links), self.max_articles), 1)) * 100:.1f}%")
        
        return articles
    
    async def _scrape_article_intelligent(self, link_info: LinkInfo, source: Source) -> Optional[Article]:
        """Akıllı makale çıkarma"""
        try:
            self.logger.debug(f"🔍 Makale çıkarma başlatılıyor: {link_info.url}")
            
            # Önce Newspaper3k ile dene
            try:
                self.logger.debug(f"📰 Newspaper3k deneniyor: {link_info.url}")
                article = newspaper.Article(link_info.url)
                article.download()
                article.parse()
                
                if article.title and article.text:
                    self.logger.debug(f"✅ Newspaper3k başarılı - Başlık: {article.title[:50]}...")
                    
                    # Temel kontroller
                    if len(article.title.strip()) < self.min_title_length:
                        self.logger.debug(f"❌ Başlık çok kısa: {len(article.title.strip())} < {self.min_title_length}")
                        return None
                    
                    if len(article.text.strip()) < self.min_content_length:
                        self.logger.debug(f"❌ İçerik çok kısa: {len(article.text.strip())} < {self.min_content_length}")
                        return None
                    
                    # Domain uygunluğu kontrolü
                    if not self._is_domain_relevant(article.title, article.text):
                        self.logger.debug(f"❌ Domain uygun değil: {article.title[:50]}...")
                        return None
                    
                    # Makale oluştur
                    return self._create_article(
                        title=article.title.strip(),
                        content=article.text.strip(),
                        url=link_info.url,
                        source=source,
                        published_date=article.publish_date,
                        author=article.authors[0] if article.authors else None
                    )
                else:
                    self.logger.debug(f"❌ Newspaper3k başlık veya içerik bulamadı")
            except Exception as e:
                self.logger.warning(f"Newspaper3k başarısız {link_info.url}: {e}")
            
            # BeautifulSoup ile dene
            self.logger.debug(f"🌐 BeautifulSoup deneniyor: {link_info.url}")
            return await self._scrape_with_beautifulsoup_intelligent(link_info, source)
            
        except Exception as e:
            self.logger.error(f"Akıllı makale çıkarma hatası {link_info.url}: {e}")
            return None
    
    async def _scrape_with_beautifulsoup_intelligent(self, link_info: LinkInfo, source: Source) -> Optional[Article]:
        """BeautifulSoup ile akıllı makale çıkarma"""
        try:
            self.logger.debug(f"📡 HTML içeriği alınıyor: {link_info.url}")
            html_content = await self._make_request(link_info.url)
            if not html_content:
                self.logger.debug(f"❌ HTML içeriği alınamadı: {link_info.url}")
                return None
            
            self.logger.debug(f"✅ HTML içeriği alındı ({len(html_content)} karakter): {link_info.url}")
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Akıllı başlık çıkarma
            self.logger.debug(f"🔍 Başlık çıkarılıyor: {link_info.url}")
            title = self._extract_title_intelligent(soup)
            if not title or len(title.strip()) < self.min_title_length:
                self.logger.debug(f"❌ Başlık bulunamadı veya çok kısa: '{title}' ({len(title.strip()) if title else 0} < {self.min_title_length})")
                return None
            
            self.logger.debug(f"✅ Başlık bulundu: {title[:50]}...")
            
            # Akıllı içerik çıkarma
            self.logger.debug(f"📄 İçerik çıkarılıyor: {link_info.url}")
            content = self._extract_content_intelligent(soup)
            if not content or len(content.strip()) < self.min_content_length:
                self.logger.debug(f"❌ İçerik bulunamadı veya çok kısa: {len(content.strip()) if content else 0} < {self.min_content_length}")
                return None
            
            self.logger.debug(f"✅ İçerik bulundu ({len(content.strip())} karakter)")
            
            # Domain uygunluğu kontrolü
            self.logger.debug(f"🎯 Domain uygunluğu kontrol ediliyor: {link_info.url}")
            if not self._is_domain_relevant(title, content):
                self.logger.debug(f"❌ Domain uygun değil: {title[:50]}...")
                return None
            
            self.logger.debug(f"✅ Domain uygun")
            
            # Yazar ve tarih çıkarma
            author = self._extract_author_intelligent(soup)
            published_date = self._extract_published_date_intelligent(soup)
            
            self.logger.debug(f"✅ Makale başarıyla çıkarıldı: {title[:50]}...")
            
            # Makale oluştur
            return self._create_article(
                title=title.strip(),
                content=content.strip(),
                url=link_info.url,
                source=source,
                published_date=published_date,
                author=author
            )
            
        except Exception as e:
            self.logger.error(f"BeautifulSoup akıllı çıkarma hatası {link_info.url}: {e}")
            return None
    
    def _extract_title_intelligent(self, soup: BeautifulSoup) -> str:
        """Akıllı başlık çıkarma"""
        # Öncelik sırasına göre başlık selector'ları
        title_selectors = [
            # Meta tag'ler (en güvenilir)
            'meta[property="og:title"]',
            'meta[name="twitter:title"]',
            'meta[property="article:title"]',
            
            # Ana başlık tag'leri
            'h1',
            'h1.entry-title',
            'h1.post-title',
            'h1.article-title',
            'h1.story-title',
            'h1.book-title',
            'h1.review-title',
            'h1.headline',
            'h1.title',
            
            # Class selector'ları
            '.entry-title',
            '.post-title',
            '.article-title',
            '.story-title',
            '.book-title',
            '.review-title',
            '.headline',
            '.title',
            '.main-title',
            '.content-title',
            '.page-title',
            
            # ID selector'ları
            '#title',
            '#headline',
            '#main-title',
            '#content-title',
            '#page-title',
            '#entry-title',
            '#post-title',
            '#article-title',
            '#story-title',
            '#book-title',
            '#review-title',
        ]
        
        for i, selector in enumerate(title_selectors):
            element = soup.select_one(selector)
            if element:
                title = element.get_text().strip()
                if title and len(title) > 3:  # Daha esnek minimum uzunluk
                    self.logger.debug(f"✅ Başlık bulundu - Selector: {selector}")
                    return title
                else:
                    self.logger.debug(f"❌ Başlık çok kısa - Selector: {selector}, Title: '{title}'")
            else:
                self.logger.debug(f"❌ Başlık selector bulunamadı: {selector}")
        
        # Meta tag'lerden dene
        meta_title = soup.find('meta', property='og:title')
        if meta_title and meta_title.get('content'):
            return meta_title['content']
        
        # Title tag'den dene
        title_tag = soup.find('title')
        if title_tag and title_tag.get_text():
            title_text = title_tag.get_text().strip()
            if title_text and len(title_text) > 5:
                return title_text
        
        return ""
    
    def _extract_content_intelligent(self, soup: BeautifulSoup) -> str:
        """Akıllı içerik çıkarma"""
        # Öncelik sırasına göre içerik selector'ları
        content_selectors = [
            # Ana içerik alanları
            'article',
            'main',
            '.content',
            '.post-content',
            '.entry-content',
            '.article-content',
            '.story-content',
            '.book-content',
            '.review-content',
            '.literary-content',
            '.publishing-content',
            '.author-content',
            
            # Body alanları
            '.post-body',
            '.entry-body',
            '.article-body',
            '.story-body',
            '.book-body',
            '.review-body',
            '.literary-body',
            '.publishing-body',
            '.author-body',
            '.content-body',
            '.main-body',
            
            # Text alanları
            '.post-text',
            '.entry-text',
            '.article-text',
            '.story-text',
            '.book-text',
            '.review-text',
            '.literary-text',
            '.publishing-text',
            '.author-text',
            '.content-text',
            '.main-text',
            '.body-text',
            
            # Genel alanlar
            '.post',
            '.entry',
            '.story',
            '.news',
            '.blog',
            '.feature',
            '.column',
            '.editorial',
            '.opinion',
            '.commentary',
            '.analysis',
            '.interview',
            '.review',
            '.criticism',
            '.essay',
            '.article',
            '.book',
            '.literary',
            '.publishing',
            '.author',
            '.writer',
            '.content',
            '.main',
            '.body',
            
            # ID selector'ları
            '#content',
            '#main',
            '#post',
            '#article',
            '#entry',
            '#story',
            '#news',
            '#blog',
            '#main-content',
            '#post-content',
            '#article-content',
            '#entry-content',
            '#story-content',
            '#news-content',
            '#blog-content',
        ]
        
        # Her selector'ı dene ve debug bilgisi ver
        for i, selector in enumerate(content_selectors):
            element = soup.select_one(selector)
            if element:
                self.logger.debug(f"🎯 Selector {i+1}/{len(content_selectors)} başarılı: {selector}")
                
                # Gereksiz elementleri kaldır
                for unwanted in element(["script", "style", "nav", "header", "footer", "aside", "form", "button", "menu", "advertisement", "ads", "sidebar"]):
                    unwanted.decompose()
                
                content = element.get_text()
                if content and len(content.strip()) > 50:
                    cleaned_content = self._clean_text_intelligent(content)
                    self.logger.debug(f"✅ İçerik başarıyla çıkarıldı ({len(cleaned_content)} karakter) - Selector: {selector}")
                    return cleaned_content
                else:
                    self.logger.debug(f"❌ İçerik çok kısa ({len(content.strip()) if content else 0} karakter) - Selector: {selector}")
            else:
                self.logger.debug(f"❌ Selector bulunamadı: {selector}")
        
        # Body'den dene
        self.logger.debug(f"🌐 Body elementinden içerik çıkarılmaya çalışılıyor")
        body = soup.find('body')
        if body:
            # Gereksiz elementleri kaldır
            for unwanted in body(["script", "style", "nav", "header", "footer", "aside", "form", "button", "menu", "advertisement", "ads", "sidebar"]):
                unwanted.decompose()
            
            content = body.get_text()
            if content and len(content.strip()) > 50:
                cleaned_content = self._clean_text_intelligent(content)
                self.logger.debug(f"✅ Body'den içerik başarıyla çıkarıldı ({len(cleaned_content)} karakter)")
                return cleaned_content
            else:
                self.logger.debug(f"❌ Body'den içerik çok kısa ({len(content.strip()) if content else 0} karakter)")
        else:
            self.logger.debug(f"❌ Body elementi bulunamadı")
        
        self.logger.debug(f"❌ Hiçbir selector'dan içerik çıkarılamadı")
        return ""
    
    def _extract_author_intelligent(self, soup: BeautifulSoup) -> str:
        """Akıllı yazar çıkarma"""
        author_selectors = [
            '.author',
            '.byline',
            '.post-author',
            '.entry-author',
            '.article-author',
            '.story-author',
            '.book-author',
            '.review-author',
            '.literary-author',
            '.publishing-author',
            '[rel="author"]',
            '.author-name',
            '.writer',
            '.contributor',
            '.reporter',
            '.journalist',
            '.columnist',
            '.editor',
        ]
        
        for selector in author_selectors:
            element = soup.select_one(selector)
            if element:
                author = element.get_text().strip()
                if author and len(author) > 2:
                    return author
        
        # Meta tag'lerden dene
        meta_author = soup.find('meta', attrs={'name': 'author'})
        if meta_author and meta_author.get('content'):
            return meta_author['content']
        
        return None
    
    def _extract_published_date_intelligent(self, soup: BeautifulSoup) -> Optional[datetime]:
        """Akıllı yayın tarihi çıkarma"""
        date_selectors = [
            '.published',
            '.post-date',
            '.entry-date',
            '.article-date',
            '.story-date',
            '.book-date',
            '.review-date',
            '.literary-date',
            '.publishing-date',
            '.author-date',
            '.date',
            '.time',
            '.timestamp',
            '.publish-date',
            '.publication-date',
            '.release-date',
            '.created-date',
            '.posted-date',
            '.written-date',
            '.authored-date',
            'time',
            '[property="article:published_time"]',
            '[property="og:article:published_time"]',
        ]
        
        for selector in date_selectors:
            element = soup.select_one(selector)
            if element:
                # datetime attribute'u kontrol et
                datetime_attr = element.get('datetime')
                if datetime_attr:
                    try:
                        from dateutil import parser
                        return parser.parse(datetime_attr)
                    except:
                        pass
                
                # Text içeriğini kontrol et
                date_text = element.get_text().strip()
                if date_text:
                    try:
                        from dateutil import parser
                        return parser.parse(date_text)
                    except:
                        continue
        
        # Meta tag'lerden dene
        meta_date = soup.find('meta', property='article:published_time')
        if meta_date and meta_date.get('content'):
            try:
                from dateutil import parser
                return parser.parse(meta_date['content'])
            except:
                pass
        
        return None
    
    def _clean_text_intelligent(self, text: str) -> str:
        """Akıllı metin temizleme"""
        if not text:
            return ""
        
        # HTML tag'lerini kaldır
        text = re.sub(r'<[^>]+>', '', text)
        
        # Fazla boşlukları temizle
        text = re.sub(r'\s+', ' ', text)
        
        # Özel karakterleri temizle (daha esnek)
        text = re.sub(r'[^\w\s\.,!?;:()\-"\']', '', text)
        
        # Satır sonlarını temizle
        text = re.sub(r'\n+', '\n', text)
        
        # Başındaki ve sonundaki boşlukları temizle
        text = text.strip()
        
        return text
    
    def _is_domain_relevant(self, title: str, content: str) -> bool:
        """Makale domain'e uygun mu kontrol et - Çok esnek"""
        text_lower = (title + ' ' + content).lower()
        
        # Domain'e özel anahtar kelimeleri al
        keywords_config = self.config.get_keywords(self.domain.value)
        if not keywords_config:
            return True  # Konfigürasyon yoksa geçerli say
        
        # Literature için çok esnek filtreleme
        if self.domain.value == 'literature':
            # Sadece çok açık olmayan içerikleri filtrele
            non_literature_indicators = [
                'futbol', 'football', 'spor', 'sport', 'teknoloji', 'technology',
                'yazılım', 'software', 'donanım', 'hardware', 'oyun', 'game',
                'sağlık', 'health', 'tıp', 'medicine', 'hastane', 'hospital',
                'siyaset', 'politics', 'hükümet', 'government', 'seçim', 'election',
                'yemek', 'food', 'mutfak', 'kitchen', 'tarif', 'recipe'
            ]
            
            has_non_literature = any(indicator in text_lower for indicator in non_literature_indicators)
            if has_non_literature:
                return False
            
            # Literature kaynaklarından gelen içerikleri varsayılan olarak kabul et
            return True
        
        # AI için daha esnek filtreleme
        elif self.domain.value == 'ai':
            # Exclude keywords kontrolü
            exclude_keywords = keywords_config.get('exclude_keywords', [])
            if exclude_keywords:
                has_exclude = any(keyword.lower() in text_lower for keyword in exclude_keywords)
                if has_exclude:
                    return False
            
            # AI kaynaklarından gelen içerikleri daha esnek kabul et
            return True
        
        # Diğer domain'ler için daha esnek filtreleme
        primary_keywords = keywords_config.get('primary_keywords', [])
        secondary_keywords = keywords_config.get('secondary_keywords', [])
        
        # Primary keywords varsa kontrol et (ama zorunlu değil)
        if primary_keywords:
            has_primary = any(keyword.lower() in text_lower for keyword in primary_keywords)
            if has_primary:
                # Primary keyword varsa kesinlikle kabul et
                pass
            else:
                # Primary keyword yoksa secondary keywords'e bak
                if secondary_keywords:
                    has_secondary = any(keyword.lower() in text_lower for keyword in secondary_keywords)
                    if has_secondary:
                        # Secondary keyword varsa da kabul et
                        pass
                    else:
                        # Hiçbir keyword yoksa, domain'e göre karar ver
                        if self.domain.value in ['literature', 'ai']:
                            # Literature ve AI için daha esnek
                            pass
                        else:
                            # Diğer domain'ler için biraz daha katı
                            return False
        
        # Exclude keywords kontrolü (her zaman aktif)
        exclude_keywords = keywords_config.get('exclude_keywords', [])
        if exclude_keywords:
            has_exclude = any(keyword.lower() in text_lower for keyword in exclude_keywords)
            if has_exclude:
                return False
        
        return True
    
    def _is_same_domain(self, url1: str, url2: str) -> bool:
        """URL'lerin aynı domain'de olup olmadığını kontrol et"""
        try:
            domain1 = urlparse(url1).netloc
            domain2 = urlparse(url2).netloc
            return domain1 == domain2
        except:
            return False 