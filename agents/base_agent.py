import asyncio
from abc import ABC, abstractmethod
from typing import List, Dict, Any
from datetime import datetime

from utils import Config, Logger, DomainType, DomainData, ProcessingResult
from data_collectors import WebScraper, RSSCollector, YouTubeCollector, APICollector
from validators import ContentValidator, ReliabilityChecker, DuplicateDetector
from processors import ContentCleaner

class BaseAgent(ABC):
    
    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        self.domain = self.get_domain_type()
        
        # Collectors
        self.web_scraper = WebScraper(config, logger, self.domain)
        self.rss_collector = RSSCollector(config, logger, self.domain)
        self.youtube_collector = YouTubeCollector(config, logger, self.domain)
        self.api_collector = APICollector(config, logger, self.domain)
        
        # Validators
        self.content_validator = ContentValidator(config, logger)
        self.reliability_checker = ReliabilityChecker(config, logger)
        self.duplicate_detector = DuplicateDetector(config, logger)
        
        # Processors
        self.content_cleaner = ContentCleaner(logger)
        
        # Results
        self.domain_data = DomainData(domain=self.domain)
    
    @abstractmethod
    def get_domain_type(self) -> DomainType:
        """Domain türünü döndür - alt sınıflar implement etmeli"""
        pass
    
    async def collect_and_process(self) -> DomainData:
        """Veri topla ve işle"""
        start_time = datetime.now()
        
        try:
            self.logger.info(f"🔄 {self.domain.value.title()} agent başlatılıyor...")
            
            # 1. Veri toplama
            articles = await self._collect_data()
            
            # 2. İçerik temizleme
            cleaned_articles = await self._clean_content(articles)
            
            # 3. Doğrulama
            validated_articles = await self._validate_articles(cleaned_articles)
            
            # 4. Duplikasyon kontrolü
            final_articles = await self._remove_duplicates(validated_articles)
            
            # 5. Sonuçları kaydet
            processing_time = (datetime.now() - start_time).total_seconds()
            
            self.domain_data.articles = final_articles
            self.domain_data.processing_result = ProcessingResult(
                domain=self.domain,
                total_articles=len(articles),
                valid_articles=len(final_articles),
                processed_articles=len(final_articles),
                processing_time=processing_time
            )
            
            self.logger.success(f"✅ {self.domain.value.title()} agent tamamlandı: {len(final_articles)} geçerli makale")
            
            return self.domain_data
            
        except Exception as e:
            self.logger.error(f"❌ {self.domain.value.title()} agent hatası: {e}")
            
            # Hata durumunda boş sonuç döndür
            processing_time = (datetime.now() - start_time).total_seconds()
            self.domain_data.processing_result = ProcessingResult(
                domain=self.domain,
                total_articles=0,
                valid_articles=0,
                processed_articles=0,
                processing_time=processing_time,
                errors=[str(e)]
            )
            
            return self.domain_data
    
    async def _collect_data(self) -> List:
        """Tüm kaynaklardan veri topla"""
        all_articles = []
        
        # Web scraping
        if self.config.get_setting('data_collection.enable_web_scraping', True):
            try:
                async with self.web_scraper as scraper:
                    articles = await scraper.collect_all()
                    all_articles.extend(articles)
                    self.logger.info(f"🌐 Web scraping: {len(articles)} makale")
            except Exception as e:
                self.logger.error(f"Web scraping hatası: {e}")
        
        # RSS feeds
        if self.config.get_setting('data_collection.enable_rss', True):
            try:
                async with self.rss_collector as collector:
                    articles = await collector.collect_all()
                    all_articles.extend(articles)
                    self.logger.info(f"📡 RSS feeds: {len(articles)} makale")
            except Exception as e:
                self.logger.error(f"RSS collection hatası: {e}")
        
        # YouTube - Zorla topla
        if self.config.get_setting('data_collection.enable_youtube', True):
            try:
                self.logger.info("🎬 YouTube veri toplama başlıyor...")
                async with self.youtube_collector as collector:
                    articles = await collector.collect_all()
                    all_articles.extend(articles)
                    self.logger.info(f"📺 YouTube: {len(articles)} makale toplandı")
                    
                    # Detaylı YouTube log'u
                    if len(articles) == 0:
                        self.logger.warning("⚠️ YouTube'dan hiç makale toplanamadı!")
                        self.logger.info("🔍 YouTube kaynakları kontrol ediliyor...")
                        
                        # YouTube kaynaklarını listele
                        youtube_sources = self.config.get_source(self.domain.value, 'youtube_channels')
                        if youtube_sources:
                            self.logger.info(f"📋 {len(youtube_sources)} YouTube kanalı bulundu")
                            for source in youtube_sources[:3]:  # İlk 3'ünü göster
                                self.logger.info(f"   - {source.get('name', 'Unknown')}: {source.get('url', 'No URL')}")
                        else:
                            self.logger.warning("❌ Hiç YouTube kanalı bulunamadı!")
            except Exception as e:
                self.logger.error(f"YouTube collection hatası: {e}")
                self.logger.error(f"Detaylı hata: {str(e)}")
                import traceback
                self.logger.error(f"Traceback: {traceback.format_exc()}")
        
        # API sources
        try:
            async with self.api_collector as collector:
                articles = await collector.collect_all()
                all_articles.extend(articles)
                self.logger.info(f"🔌 API sources: {len(articles)} makale")
        except Exception as e:
            self.logger.error(f"API collection hatası: {e}")
        
        # Google Search Tool
        if self.config.get_setting('data_collection.enable_google_search_tool', True):
            try:
                # Alt sınıfların Google Search Tool metodunu çağır
                if hasattr(self, 'collect_from_google_search'):
                    tool_articles = await self.collect_from_google_search()
                    all_articles.extend(tool_articles)
                    self.logger.info(f"🔧 Google Search Tool: {len(tool_articles)} makale")
            except Exception as e:
                self.logger.error(f"Google Search Tool hatası: {e}")
        

        
        self.logger.info(f"📊 Toplam toplanan makale: {len(all_articles)}")
        return all_articles
    
    async def _clean_content(self, articles: List) -> List:
        """İçerikleri temizle"""
        cleaned_articles = []
        
        for article in articles:
            try:
                cleaned_article = await self.content_cleaner.clean_article(article)
                if cleaned_article:
                    cleaned_articles.append(cleaned_article)
            except Exception as e:
                self.logger.error(f"İçerik temizleme hatası: {e}")
                continue
        
        self.logger.info(f"🧹 Temizlenen makale: {len(cleaned_articles)}")
        return cleaned_articles
    
    async def _validate_articles(self, articles: List) -> List:
        """Makaleleri doğrula"""
        validated_articles = []
        
        for article in articles:
            try:
                # İçerik doğrulama
                is_valid = await self.content_validator.validate_article(article)
                if not is_valid:
                    continue
                
                # Güvenilirlik kontrolü
                reliability_score = await self.reliability_checker.check_reliability(article)
                article.reliability_score = reliability_score
                
                # Minimum güvenilirlik skoru kontrolü
                min_score = self.config.get_setting('validation.min_reliability_score', 0.6)
                if reliability_score < min_score:
                    continue
                
                article.is_validated = True
                validated_articles.append(article)
                
            except Exception as e:
                self.logger.error(f"Doğrulama hatası: {e}")
                continue
        
        self.logger.info(f"✅ Doğrulanan makale: {len(validated_articles)}")
        return validated_articles
    
    async def _remove_duplicates(self, articles: List) -> List:
        """Duplikasyonları kaldır"""
        try:
            unique_articles = await self.duplicate_detector.remove_duplicates(articles)
            self.logger.info(f"🔄 Duplikasyon kaldırıldı: {len(articles)} -> {len(unique_articles)}")
            return unique_articles
        except Exception as e:
            self.logger.error(f"Duplikasyon kontrolü hatası: {e}")
            return articles
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Toplama istatistiklerini döndür"""
        if not self.domain_data.processing_result:
            return {}
        
        return {
            'domain': self.domain.value,
            'total_articles': self.domain_data.processing_result.total_articles,
            'valid_articles': self.domain_data.processing_result.valid_articles,
            'processing_time': self.domain_data.processing_result.processing_time,
            'success_rate': self.domain_data.processing_result.success_rate,
            'errors': self.domain_data.processing_result.errors
        }
    
    def get_top_articles(self, limit: int = 10) -> List:
        """En iyi makaleleri döndür"""
        return self.domain_data.top_articles(limit)
    
    def get_articles_by_source(self, source_name: str) -> List:
        """Belirli kaynaktan makaleleri döndür"""
        return [
            article for article in self.domain_data.valid_articles
            if article.source.name.lower() == source_name.lower()
        ]
    
    def get_articles_by_date_range(self, start_date: datetime, end_date: datetime) -> List:
        """Tarih aralığındaki makaleleri döndür"""
        return [
            article for article in self.domain_data.valid_articles
            if article.published_date and start_date <= article.published_date <= end_date
        ] 