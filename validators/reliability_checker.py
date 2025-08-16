"""
Güvenilirlik Kontrol Modülü
"""

from typing import List, Dict, Any
from utils import Config, Logger, Article

class ReliabilityChecker:
    """Güvenilirlik kontrol sınıfı"""
    
    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        
        # Güvenilir kaynaklar
        self.reliable_sources = {
            'bbc.com': 0.9,
            'theguardian.com': 0.85,
            'nytimes.com': 0.9,
            'nature.com': 0.95,
            'science.org': 0.95,
            'mit.edu': 0.9,
            'stanford.edu': 0.9,
            'harvard.edu': 0.9,
            'arxiv.org': 0.95,
            'techcrunch.com': 0.8,
            'venturebeat.com': 0.8,
            'wired.com': 0.85,
            'theverge.com': 0.8,
            'milliyet.com.tr': 0.8,
            'hurriyet.com.tr': 0.8
        }
        
        # Güvenilir domain pattern'leri
        self.reliable_patterns = [
            r'\.edu$',  # Eğitim kurumları
            r'\.gov$',  # Devlet kurumları
            r'\.org$',  # Organizasyonlar
            r'\.ac\.',  # Akademik kurumlar
            r'university',  # Üniversiteler
            r'research',  # Araştırma kurumları
            r'journal',  # Akademik dergiler
        ]
    
    async def check_reliability(self, article: Article) -> float:
        """Makalenin güvenilirlik skorunu hesapla"""
        try:
            score = 0.0
            
            # 1. Kaynak güvenilirliği (0.4)
            source_score = self._check_source_reliability(article)
            score += source_score * 0.4
            
            # 2. İçerik kalitesi (0.3)
            content_score = self._check_content_quality(article)
            score += content_score * 0.3
            
            # 3. Yazar bilgisi (0.2)
            author_score = self._check_author_credibility(article)
            score += author_score * 0.2
            
            # 4. Tarih güncelliği (0.1)
            date_score = self._check_date_freshness(article)
            score += date_score * 0.1
            
            return min(score, 1.0)  # Maksimum 1.0
            
        except Exception as e:
            self.logger.error(f"Güvenilirlik kontrolü hatası: {e}")
            return 0.5  # Varsayılan orta skor
    
    def _check_source_reliability(self, article: Article) -> float:
        """Kaynak güvenilirliğini kontrol et"""
        url = article.url.lower()
        
        # Bilinen güvenilir kaynakları kontrol et
        for domain, score in self.reliable_sources.items():
            if domain in url:
                return score
        
        # Domain pattern'lerini kontrol et
        import re
        for pattern in self.reliable_patterns:
            if re.search(pattern, url):
                return 0.8  # Güvenilir pattern için yüksek skor
        
        # Bilinmeyen kaynaklar için orta skor
        return 0.6
    
    def _check_content_quality(self, article: Article) -> float:
        """İçerik kalitesini kontrol et"""
        score = 0.0
        
        # İçerik uzunluğu
        content_length = len(article.content)
        if content_length > 1000:
            score += 0.3
        elif content_length > 500:
            score += 0.2
        elif content_length > 200:
            score += 0.1
        
        # Başlık kalitesi
        title_length = len(article.title)
        if 10 <= title_length <= 100:
            score += 0.2
        elif title_length > 100:
            score += 0.1
        
        # Yapısal kalite
        if self._has_good_structure(article.content):
            score += 0.3
        
        # Referans kontrolü
        if self._has_references(article.content):
            score += 0.2
        
        return min(score, 1.0)
    
    def _check_author_credibility(self, article: Article) -> float:
        """Yazar güvenilirliğini kontrol et"""
        if not article.author:
            return 0.5  # Yazar bilgisi yoksa orta skor
        
        author = article.author.lower()
        
        # Güvenilir yazar göstergeleri
        credible_indicators = [
            'dr.', 'professor', 'prof.', 'phd', 'researcher', 'scientist',
            'editor', 'journalist', 'reporter', 'correspondent'
        ]
        
        for indicator in credible_indicators:
            if indicator in author:
                return 0.8
        
        # Akademik email kontrolü
        if '@' in author and any(domain in author for domain in ['.edu', '.ac.', 'university']):
            return 0.9
        
        return 0.6  # Varsayılan skor
    
    def _check_date_freshness(self, article: Article) -> float:
        """Tarih güncelliğini kontrol et"""
        if not article.published_date:
            return 0.5  # Tarih bilgisi yoksa orta skor
        
        from datetime import datetime, timedelta
        import pytz
        
        # Timezone-aware datetime oluştur
        now = datetime.now(pytz.UTC)
        
        # Article tarihini timezone-aware yap
        if article.published_date.tzinfo is None:
            # Timezone bilgisi yoksa UTC olarak varsay
            article_date = pytz.UTC.localize(article.published_date)
        else:
            article_date = article.published_date
        
        age = now - article_date
        
        # Son 7 gün içindeyse yüksek skor
        if age <= timedelta(days=7):
            return 1.0
        elif age <= timedelta(days=30):
            return 0.8
        elif age <= timedelta(days=90):
            return 0.6
        else:
            return 0.3
    
    def _has_good_structure(self, content: str) -> bool:
        """İçeriğin iyi yapıda olup olmadığını kontrol et"""
        # Paragraf sayısı
        paragraphs = content.split('\n\n')
        if len(paragraphs) < 2:
            return False
        
        # Cümle uzunluğu kontrolü
        sentences = content.split('.')
        avg_sentence_length = sum(len(s.split()) for s in sentences) / len(sentences)
        
        # Çok kısa veya çok uzun cümleler yoksa iyi yapı
        return 5 <= avg_sentence_length <= 25
    
    def _has_references(self, content: str) -> bool:
        """İçerikte referans olup olmadığını kontrol et"""
        reference_indicators = [
            'according to', 'study shows', 'research indicates', 'says',
            'göre', 'araştırmaya göre', 'çalışmaya göre', 'diyor'
        ]
        
        content_lower = content.lower()
        return any(indicator in content_lower for indicator in reference_indicators)
    
    async def get_reliability_details(self, article: Article) -> Dict[str, Any]:
        """Detaylı güvenilirlik bilgileri"""
        return {
            'source_reliability': self._check_source_reliability(article),
            'content_quality': self._check_content_quality(article),
            'author_credibility': self._check_author_credibility(article),
            'date_freshness': self._check_date_freshness(article),
            'overall_reliability': await self.check_reliability(article)
        } 