"""
İçerik Doğrulama Modülü
"""

import re
from typing import List, Dict, Any
from utils import Config, Logger, Article

class ContentValidator:
    """İçerik doğrulama sınıfı"""
    
    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        
        # Minimum gereksinimler
        self.min_title_length = config.get_setting('data_collection.min_title_length', 10)
        self.min_content_length = config.get_setting('data_collection.min_content_length', 300)
        
        # Spam/ads göstergeleri
        self.spam_indicators = [
            'click here', 'subscribe now', 'buy now', 'limited time',
            'special offer', 'discount', 'sale', 'free trial',
            'sponsored', 'advertisement', 'promoted', 'ad',
            'satılık', 'fiyat', 'indirim', 'kampanya', 'reklam'
        ]
        
        # Yasaklı kelimeler
        self.forbidden_words = [
            'porn', 'sex', 'adult', 'xxx', 'erotik', 'müstehcen'
        ]
    
    async def validate_article(self, article: Article) -> bool:
        """Makaleyi doğrula"""
        try:
            # Temel kontroller
            if not self._validate_basic_requirements(article):
                return False
            
            # Spam kontrolü
            if self._is_spam(article):
                return False
            
            # Yasaklı içerik kontrolü
            if self._has_forbidden_content(article):
                return False
            
            # İçerik kalitesi kontrolü
            if not self._validate_content_quality(article):
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"İçerik doğrulama hatası: {e}")
            return False
    
    def _validate_basic_requirements(self, article: Article) -> bool:
        """Temel gereksinimleri kontrol et"""
        # Başlık kontrolü
        if not article.title or len(article.title.strip()) < self.min_title_length:
            return False
        
        # İçerik kontrolü
        if not article.content or len(article.content.strip()) < self.min_content_length:
            return False
        
        # URL kontrolü
        if not article.url or not article.url.startswith('http'):
            return False
        
        return True
    
    def _is_spam(self, article: Article) -> bool:
        """Spam içerik kontrolü"""
        text_lower = (article.title + ' ' + article.content).lower()
        
        # Spam göstergelerini kontrol et
        spam_count = sum(1 for indicator in self.spam_indicators 
                        if indicator in text_lower)
        
        # Eğer çok fazla spam göstergesi varsa reddet
        if spam_count >= 3:
            return True
        
        # Çok kısa içerik + spam göstergesi kombinasyonu
        if len(article.content) < 500 and spam_count >= 1:
            return True
        
        return False
    
    def _has_forbidden_content(self, article: Article) -> bool:
        """Yasaklı içerik kontrolü"""
        text_lower = (article.title + ' ' + article.content).lower()
        
        for word in self.forbidden_words:
            if word in text_lower:
                return True
        
        return False
    
    def _validate_content_quality(self, article: Article) -> bool:
        """İçerik kalitesi kontrolü"""
        # Çok fazla tekrarlanan kelime kontrolü
        if self._has_repetitive_content(article.content):
            return False
        
        # Çok fazla link kontrolü
        if self._has_too_many_links(article.content):
            return False
        
        # Çok fazla büyük harf kontrolü
        if self._has_too_many_caps(article.title):
            return False
        
        return True
    
    def _has_repetitive_content(self, content: str) -> bool:
        """Tekrarlanan içerik kontrolü"""
        words = content.lower().split()
        if len(words) < 10:
            return False
        
        # En sık kullanılan kelimeleri bul
        word_count = {}
        for word in words:
            if len(word) > 3:  # Kısa kelimeleri sayma
                word_count[word] = word_count.get(word, 0) + 1
        
        # En sık kullanılan kelimenin oranını kontrol et
        if word_count:
            max_count = max(word_count.values())
            total_words = len(words)
            ratio = max_count / total_words
            
            # Eğer bir kelime %20'den fazla kullanılmışsa tekrarlı kabul et
            if ratio > 0.2:
                return True
        
        return False
    
    def _has_too_many_links(self, content: str) -> bool:
        """Çok fazla link kontrolü"""
        # HTTP link sayısını say
        http_links = len(re.findall(r'https?://', content))
        
        # İçerik uzunluğuna göre oran hesapla
        content_length = len(content)
        link_ratio = http_links / content_length if content_length > 0 else 0
        
        # Eğer her 100 karakterde 1'den fazla link varsa çok fazla kabul et
        if link_ratio > 0.01:
            return True
        
        return False
    
    def _has_too_many_caps(self, title: str) -> bool:
        """Çok fazla büyük harf kontrolü"""
        if not title:
            return False
        
        # Büyük harf sayısını say
        caps_count = sum(1 for char in title if char.isupper())
        total_chars = len([char for char in title if char.isalpha()])
        
        if total_chars == 0:
            return False
        
        caps_ratio = caps_count / total_chars
        
        # Eğer %70'den fazla büyük harf varsa çok fazla kabul et
        if caps_ratio > 0.7:
            return True
        
        return False
    
    def get_validation_score(self, article: Article) -> float:
        """Doğrulama skoru hesapla (0.0-1.0)"""
        score = 0.0
        
        # Başlık kalitesi (0.2)
        if article.title and len(article.title.strip()) >= self.min_title_length:
            score += 0.2
        
        # İçerik kalitesi (0.3)
        if article.content and len(article.content.strip()) >= self.min_content_length:
            score += 0.3
        
        # Spam kontrolü (0.3)
        if not self._is_spam(article):
            score += 0.3
        
        # İçerik kalitesi (0.2)
        if self._validate_content_quality(article):
            score += 0.2
        
        return score
    
    def get_validation_details(self, article: Article) -> Dict[str, Any]:
        """Detaylı doğrulama bilgileri"""
        return {
            'title_length': len(article.title) if article.title else 0,
            'content_length': len(article.content) if article.content else 0,
            'has_valid_url': article.url.startswith('http') if article.url else False,
            'is_spam': self._is_spam(article),
            'has_forbidden_content': self._has_forbidden_content(article),
            'has_repetitive_content': self._has_repetitive_content(article.content),
            'has_too_many_links': self._has_too_many_links(article.content),
            'has_too_many_caps': self._has_too_many_caps(article.title),
            'validation_score': self.get_validation_score(article)
        } 