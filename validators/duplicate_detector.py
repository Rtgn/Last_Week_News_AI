"""
Duplikasyon Tespit Modülü
"""

import re
from typing import List, Dict, Any, Tuple
from fuzzywuzzy import fuzz
from utils import Config, Logger, Article

class DuplicateDetector:
    """Duplikasyon tespit sınıfı"""
    
    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        
        # Benzerlik eşiği
        self.similarity_threshold = config.get_setting('validation.max_similarity_threshold', 0.8)
        
        # URL normalizasyon pattern'leri
        self.url_patterns = [
            r'https?://(www\.)?([^/]+)',  # Domain çıkar
            r'[?#].*$',  # Query parametrelerini kaldır
            r'/$',  # Sondaki slash'i kaldır
        ]
    
    async def remove_duplicates(self, articles: List[Article]) -> List[Article]:
        """Duplikasyonları kaldır"""
        try:
            if not articles:
                return []
            
            # URL bazlı duplikasyon kontrolü
            unique_articles = self._remove_url_duplicates(articles)
            
            # İçerik bazlı duplikasyon kontrolü
            final_articles = self._remove_content_duplicates(unique_articles)
            
            self.logger.info(f"Duplikasyon kaldırıldı: {len(articles)} -> {len(final_articles)}")
            return final_articles
            
        except Exception as e:
            self.logger.error(f"Duplikasyon kontrolü hatası: {e}")
            return articles
    
    def _remove_url_duplicates(self, articles: List[Article]) -> List[Article]:
        """URL bazlı duplikasyonları kaldır"""
        seen_urls = set()
        unique_articles = []
        
        for article in articles:
            normalized_url = self._normalize_url(article.url)
            
            if normalized_url not in seen_urls:
                seen_urls.add(normalized_url)
                unique_articles.append(article)
        
        return unique_articles
    
    def _remove_content_duplicates(self, articles: List[Article]) -> List[Article]:
        """İçerik bazlı duplikasyonları kaldır"""
        if len(articles) <= 1:
            return articles
        
        # Benzerlik matrisi oluştur
        similarity_matrix = self._calculate_similarity_matrix(articles)
        
        # Duplikasyonları işaretle
        duplicates = set()
        
        for i in range(len(articles)):
            if i in duplicates:
                continue
                
            for j in range(i + 1, len(articles)):
                if j in duplicates:
                    continue
                
                similarity = similarity_matrix[i][j]
                if similarity >= self.similarity_threshold:
                    # Daha düşük skorlu olanı duplikasyon olarak işaretle
                    if articles[i].overall_score >= articles[j].overall_score:
                        duplicates.add(j)
                    else:
                        duplicates.add(i)
                        break
        
        # Duplikasyon olmayan makaleleri döndür
        return [article for i, article in enumerate(articles) if i not in duplicates]
    
    def _normalize_url(self, url: str) -> str:
        """URL'yi normalize et"""
        normalized = url.lower()
        
        # Pattern'leri uygula
        for pattern in self.url_patterns:
            normalized = re.sub(pattern, '', normalized)
        
        return normalized.strip()
    
    def _calculate_similarity_matrix(self, articles: List[Article]) -> List[List[float]]:
        """Benzerlik matrisi hesapla"""
        n = len(articles)
        matrix = [[0.0 for _ in range(n)] for _ in range(n)]
        
        for i in range(n):
            for j in range(i + 1, n):
                similarity = self._calculate_article_similarity(articles[i], articles[j])
                matrix[i][j] = similarity
                matrix[j][i] = similarity
        
        return matrix
    
    def _calculate_article_similarity(self, article1: Article, article2: Article) -> float:
        """İki makale arasındaki benzerliği hesapla"""
        # Başlık benzerliği (0.4 ağırlık)
        title_similarity = fuzz.ratio(article1.title.lower(), article2.title.lower()) / 100.0
        
        # İçerik benzerliği (0.6 ağırlık)
        content_similarity = fuzz.ratio(article1.content.lower(), article2.content.lower()) / 100.0
        
        # Ağırlıklı ortalama
        weighted_similarity = (title_similarity * 0.4) + (content_similarity * 0.6)
        
        return weighted_similarity
    
    def find_similar_articles(self, target_article: Article, articles: List[Article], 
                            threshold: float = None) -> List[Tuple[Article, float]]:
        """Belirli bir makaleye benzer makaleleri bul"""
        if threshold is None:
            threshold = self.similarity_threshold
        
        similar_articles = []
        
        for article in articles:
            if article.id == target_article.id:
                continue
            
            similarity = self._calculate_article_similarity(target_article, article)
            
            if similarity >= threshold:
                similar_articles.append((article, similarity))
        
        # Benzerlik skoruna göre sırala
        similar_articles.sort(key=lambda x: x[1], reverse=True)
        
        return similar_articles
    
    def get_duplicate_groups(self, articles: List[Article]) -> List[List[Article]]:
        """Duplikasyon gruplarını bul"""
        if len(articles) <= 1:
            return []
        
        # Benzerlik matrisi hesapla
        similarity_matrix = self._calculate_similarity_matrix(articles)
        
        # Grupları oluştur
        groups = []
        used_indices = set()
        
        for i in range(len(articles)):
            if i in used_indices:
                continue
            
            group = [articles[i]]
            used_indices.add(i)
            
            for j in range(i + 1, len(articles)):
                if j in used_indices:
                    continue
                
                if similarity_matrix[i][j] >= self.similarity_threshold:
                    group.append(articles[j])
                    used_indices.add(j)
            
            if len(group) > 1:  # Sadece birden fazla makale içeren grupları döndür
                groups.append(group)
        
        return groups
    
    def get_duplicate_statistics(self, articles: List[Article]) -> Dict[str, Any]:
        """Duplikasyon istatistiklerini hesapla"""
        if not articles:
            return {'total_articles': 0, 'duplicate_groups': 0, 'duplicate_count': 0}
        
        duplicate_groups = self.get_duplicate_groups(articles)
        
        total_duplicates = sum(len(group) - 1 for group in duplicate_groups)
        
        return {
            'total_articles': len(articles),
            'duplicate_groups': len(duplicate_groups),
            'duplicate_count': total_duplicates,
            'unique_articles': len(articles) - total_duplicates,
            'duplicate_ratio': total_duplicates / len(articles) if articles else 0
        } 