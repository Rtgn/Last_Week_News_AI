from typing import List
from .base_agent import BaseAgent
from utils import DomainType

class LiteratureAgent(BaseAgent):
    """Edebiyat alanı için özelleştirilmiş agent"""
    
    def get_domain_type(self) -> DomainType:
        return DomainType.LITERATURE
    
    def get_specialized_keywords(self) -> list:
        """Edebiyat alanına özel anahtar kelimeler"""
        return [
            # Türkçe
            "kitap", "roman", "şiir", "edebiyat", "yazar", "yayınevi", "öykü", "deneme",
            "eleştiri", "çeviri", "antoloji", "bestseller", "kitap ödülü", "edebiyat ödülü",
            "kitap fuarı", "imza günü", "röportaj", "biyografi", "otobiyografi",
            
            # İngilizce
            "book", "novel", "poetry", "literature", "author", "publisher", "story",
            "essay", "criticism", "translation", "anthology", "bestseller", "book award",
            "literary award", "book fair", "book signing", "interview", "biography",
            "autobiography", "fiction", "non-fiction", "poet", "writer", "novelist"
        ]
        
    def get_exclude_keywords(self) -> list:
        """Hariç tutulacak kelimeler"""
        return [
            "eski", "geçmiş", "tarih", "antik", "klasik", "old", "past", "history",
            "ancient", "classic", "outdated", "obsolete"
        ]
    
    def get_priority_sources(self) -> list:
        """Öncelikli kaynaklar"""
        return [
            "BBC Culture",
            "The Guardian Books", 
            "New York Times Books",
            "Milliyet Kitap",
            "Hürriyet Kitap",
            "Goodreads Blog",
            "Literary Hub"
        ]
    
    def validate_literature_content(self, article) -> bool:
        """Edebiyat içeriği özel doğrulama"""
        # Edebiyat alanına özel kontroller
        title_lower = article.title.lower()
        content_lower = article.content.lower()
        
        # Edebiyat terimleri kontrolü
        literature_terms = [
            "kitap", "roman", "şiir", "yazar", "edebiyat", "book", "novel", "poetry",
            "author", "literature", "publisher", "yayınevi"
        ]
        
        has_literature_term = any(term in title_lower or term in content_lower 
                                for term in literature_terms)
        
        if not has_literature_term:
            return False
        
        # Spam/ads kontrolü
        spam_indicators = [
            "satılık", "fiyat", "indirim", "kampanya", "sale", "discount", "price",
            "buy now", "limited offer", "special deal"
        ]
        
        has_spam = any(indicator in title_lower or indicator in content_lower 
                      for indicator in spam_indicators)
        
        if has_spam:
            return False
        
        return True
    
    async def collect_from_google_search(self) -> List:
        """Google Search Tool ile edebiyat aramaları yap"""
        try:
            articles = []
            
            # Edebiyat ile ilgili arama terimleri
            search_queries = [
                # İngilizce sorgular
                "latest book releases 2025",
                "summer reading list 2025",
                "best books this week",
                "new literature releases",
                "book reviews this week",
                "literary awards 2025",
                "author interviews recent",
                "publishing industry news",
                "bookstore news",
                "literary events this week",
                "Nobel Prize literature 2025",
                "Booker Prize 2025",
                "Pulitzer Prize fiction 2025",
                "National Book Awards 2025",
                "Penguin Random House new releases",
                "HarperCollins new books",
                "Kirkus Reviews latest",
                "New York Times Book Review",
                "Literary Hub latest",
                "BookTube new releases",
                
                # Türkçe sorgular
                "yeni çıkan kitaplar 2025",
                "yaz okuma listesi 2025",
                "bu haftanın en iyi kitapları",
                "yeni edebiyat eserleri",
                "kitap eleştirileri bu hafta",
                "edebiyat ödülleri 2025",
                "yazar röportajları son",
                "yayıncılık sektörü haberleri",
                "kitapçı haberleri",
                "edebiyat etkinlikleri bu hafta",
                "Orhan Kemal Roman Armağanı 2025",
                "Sedat Simavi Edebiyat Ödülü 2025",
                "Yapı Kredi Yayınları yeni kitaplar",
                "Can Yayınları yeni çıkanlar",
                "İletişim Yayınları yeni kitaplar",
                "Everest Yayınları yeni çıkanlar",
                "Varlık Dergisi yeni sayı",
                "Notos Edebiyat yeni içerik",
                "K24 edebiyat haberleri",
                "Edebiyat Haber son gelişmeler",
                # YouTube kanalları
                "Kitaplık Kedisi yeni kitaplar",
                "Kafamdaki Okur kitap önerileri",
                "Birgün Kitap dergi dünyası",
                "Edebiyat Burada röportajlar",
                "Edebiyat Atölyesi yazar analizleri",
                "BookRiot kitap eleştirileri",
                "Books and Lala kitap özetleri",
                "The Bookish Report kitap lansmanları"
            ]
            
            # Her sorgu için Google Search yap
            for query in search_queries:
                try:
                    search_articles = await self.api_collector.collect_from_google_search(query, max_results=5)
                    articles.extend(search_articles)
                    self.logger.debug(f"Google Search: '{query}' için {len(search_articles)} makale bulundu")
                except Exception as e:
                    self.logger.error(f"Google Search hatası '{query}': {e}")
                    continue
            
            self.logger.info(f"🔍 Google Search Tool: {len(articles)} makale toplandı")
            return articles
            
        except Exception as e:
            self.logger.error(f"Google Search Tool genel hatası: {e}")
            return []
    
 