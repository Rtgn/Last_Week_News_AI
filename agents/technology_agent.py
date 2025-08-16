"""
Teknoloji Agent
"""

from typing import List
from .base_agent import BaseAgent
from utils import DomainType

class TechnologyAgent(BaseAgent):
    """Teknoloji alanı için özelleştirilmiş agent"""
    
    def get_domain_type(self) -> DomainType:
        return DomainType.TECHNOLOGY
    
    def get_specialized_keywords(self) -> list:
        """Teknoloji alanına özel anahtar kelimeler"""
        return [
            # Genel Teknoloji Terimleri (Türkçe)
            "teknoloji", "yazılım", "donanım", "uygulama", "platform", "startup",
            "girişim", "inovasyon", "ürün", "hizmet", "API", "cloud", "mobil",
            "web", "sistem", "altyapı", "geliştirme", "lansman", "güncelleme",
            "versiyon", "beta", "alpha", "preview", "duyuru", "tanıtım",
            
            # Yapay Zeka ve Makine Öğrenmesi
            "yapay zeka", "artificial intelligence", "AI", "machine learning",
            "makine öğrenmesi", "deep learning", "derin öğrenme", "neural network",
            "sinir ağı", "chatbot", "GPT", "OpenAI", "ChatGPT",
            
            # Mobil ve Akıllı Telefon
            "akıllı telefon", "smartphone", "iPhone", "Android", "Samsung",
            "Xiaomi", "Huawei", "OnePlus", "Google Pixel", "mobil uygulama",
            
            # Bilgisayar ve Donanım
            "bilgisayar", "computer", "laptop", "dizüstü", "desktop", "masaüstü",
            "işlemci", "processor", "CPU", "GPU", "grafik kartı", "RAM", "SSD",
            
            # Oyun ve Eğlence
            "oyun", "game", "gaming", "PlayStation", "Xbox", "Nintendo",
            "Steam", "Epic Games", "esports", "e-spor",
            
            # Sosyal Medya ve İnternet
            "sosyal medya", "social media", "Facebook", "Instagram", "Twitter",
            "LinkedIn", "TikTok", "YouTube", "WhatsApp", "Telegram",
            
            # E-ticaret ve Finans
            "e-ticaret", "e-commerce", "online alışveriş", "fintech",
            "kripto", "cryptocurrency", "Bitcoin", "Ethereum", "blockchain",
            
            # Otomotiv ve Ulaşım
            "elektrikli araç", "electric vehicle", "Tesla", "autonomous",
            "otonom", "self-driving", "drone", "İHA", "UAV",
            
            # Güvenlik ve Siber
            "siber güvenlik", "cybersecurity", "hack", "güvenlik açığı",
            "security", "privacy", "gizlilik", "veri koruma",
            
            # İngilizce Genel Teknoloji Terimleri
            "technology", "software", "hardware", "app", "application",
            "platform", "startup", "innovation", "product", "service",
            "API", "cloud", "mobile", "web", "system", "infrastructure",
            "development", "launch", "release", "update", "version",
            "beta", "alpha", "preview", "announcement", "partnership",
            "acquisition", "investment", "funding", "round",
            
            # Türk Teknoloji Şirketleri
            "Trendyol", "Hepsiburada", "N11", "GittiGidiyor", "Getir",
            "Yemeksepeti", "Biletix", "Enuygun", "Sahibinden", "Netsis",
            "Logo", "Turkcell", "Vodafone", "Turk Telekom"
        ]
    
    def get_exclude_keywords(self) -> list:
        """Hariç tutulacak kelimeler"""
        return [
            # Eski ve Geçmiş
            "eski", "geçmiş", "tarih", "legacy", "old", "past", "history",
            "outdated", "obsolete", "deprecated", "discontinued",
            
            # Spor ve Eğlence
            "futbol", "football", "basketbol", "basketball", "tenis", "tennis",
            "müzik", "music", "film", "movie", "dizi", "series",
            
            # Sağlık ve Tıp
            "sağlık", "health", "tıp", "medicine", "hastane", "hospital",
            "doktor", "doctor", "ilaç", "drug",
            
            # Siyaset ve Haber
            "siyaset", "politics", "hükümet", "government", "seçim", "election",
            "parti", "party", "bakan", "minister",
            
            # Yemek ve Mutfak
            "yemek", "food", "mutfak", "kitchen", "tarif", "recipe",
            "restoran", "restaurant"
        ]
    
    def get_priority_sources(self) -> list:
        """Öncelikli kaynaklar"""
        return [
            # İngilizce Öncelikli Kaynaklar
            "The Verge",
            "Wired",
            "Ars Technica", 
            "TechRadar",
            "Engadget",
            "Gizmodo",
            "TechCrunch",
            "CNET",
            "VentureBeat",
            "AnandTech",
            "Marques Brownlee (MKBHD)",
            "Linus Tech Tips",
            "The Verge",
            "CNET",
            "Engadget",
            "Ars Technica",
            "TechCrunch",
            "Google Developers",
            "Microsoft Developer",
            "Apple (Official)",
            # Türkçe Öncelikli Kaynaklar
            "Webrazzi",
            "ShiftDelete.Net",
            "DonanımHaber",
            "Technopat",
            "CHIP Online Türkiye",
            "LOG.com.tr",
            "Teknoloji Oku",
            "Webrazzi TV",
            "ShiftDelete.Net",
            "DonanımHaber",
            "Hardware Plus",
            "Technopat",
            "Barış Özcan",
            "Erdal Kaplanseren",
            "Tolga Cem Küçükyılmaz"
        ]
    
    def validate_technology_content(self, article) -> bool:
        """Teknoloji içeriği özel doğrulama"""
        # Teknoloji alanına özel kontroller
        title_lower = article.title.lower()
        content_lower = article.content.lower()
        
        # Genişletilmiş teknoloji terimleri kontrolü
        tech_terms = [
            # Genel Teknoloji
            "tech", "technology", "software", "hardware", "app", "platform",
            "startup", "innovation", "product", "service", "API", "cloud",
            "teknoloji", "yazılım", "donanım", "uygulama", "platform", "girişim",
            
            # Yapay Zeka
            "ai", "artificial intelligence", "machine learning", "deep learning",
            "yapay zeka", "makine öğrenmesi", "derin öğrenme", "gpt", "openai",
            "chatbot", "neural network", "sinir ağı",
            
            # Mobil ve Telefon
            "smartphone", "iphone", "android", "samsung", "xiaomi", "huawei",
            "akıllı telefon", "mobil uygulama", "mobile app",
            
            # Bilgisayar ve Donanım
            "computer", "laptop", "desktop", "processor", "cpu", "gpu",
            "bilgisayar", "dizüstü", "masaüstü", "işlemci", "grafik kartı",
            
            # Oyun
            "game", "gaming", "playstation", "xbox", "nintendo", "steam",
            "oyun", "esports", "e-spor",
            
            # Sosyal Medya
            "facebook", "instagram", "twitter", "linkedin", "tiktok",
            "youtube", "whatsapp", "telegram", "sosyal medya", "social media",
            
            # E-ticaret ve Finans
            "e-commerce", "e-ticaret", "fintech", "cryptocurrency", "bitcoin",
            "ethereum", "blockchain", "kripto",
            
            # Otomotiv
            "tesla", "electric vehicle", "autonomous", "self-driving",
            "elektrikli araç", "otonom", "sürücüsüz", "drone", "iha", "uav",
            
            # Güvenlik
            "cybersecurity", "security", "hack", "privacy", "siber güvenlik",
            "güvenlik açığı", "gizlilik", "veri koruma",
            
            # Türk Şirketler
            "trendyol", "hepsiburada", "n11", "gittigidiyor", "getir",
            "yemeksepeti", "biletix", "enuygun", "sahibinden", "netsis",
            "logo", "turkcell", "vodafone", "turk telekom"
        ]
        
        has_tech_term = any(term in title_lower or term in content_lower 
                           for term in tech_terms)
        
        if not has_tech_term:
            return False
        
        # Spam/ads kontrolü
        spam_indicators = [
            "click here", "subscribe now", "buy now", "limited time",
            "special offer", "discount", "sale", "free trial",
            "sponsored", "advertisement", "promoted", "ad",
            "tıkla", "abone ol", "sınırlı süre", "özel teklif", "indirim",
            "satış", "ücretsiz deneme", "sponsorlu", "reklam", "tanıtım"
        ]
        
        has_spam = any(indicator in title_lower or indicator in content_lower 
                      for indicator in spam_indicators)
        
        if has_spam:
            return False
        
        # Çok genel terimler kontrolü
        too_general_terms = [
            "news", "update", "information", "haber", "güncelleme", "bilgi"
        ]
        
        # Eğer sadece genel terimler varsa ve teknoloji terimi yoksa reddet
        has_general_only = any(term in title_lower or term in content_lower 
                              for term in too_general_terms)
        
        if has_general_only and not has_tech_term:
            return False
        
        return True
    
    def get_tech_specific_metrics(self, article) -> dict:
        """Teknoloji içeriği için özel metrikler"""
        content_lower = article.content.lower()
        
        metrics = {
            'has_product_launch': any(term in content_lower for term in ['launch', 'release', 'announcement', 'lansman', 'duyuru']),
            'has_company_news': any(term in content_lower for term in ['company', 'startup', 'funding', 'acquisition', 'partnership', 'şirket', 'girişim']),
            'has_technical_details': any(term in content_lower for term in ['specs', 'specifications', 'features', 'özellik', 'teknik']),
            'has_review': any(term in content_lower for term in ['review', 'test', 'evaluation', 'değerlendirme', 'test']),
            'has_update': any(term in content_lower for term in ['update', 'upgrade', 'güncelleme', 'yükseltme'])
        }
        
        return metrics
    
    async def collect_from_google_search(self) -> List:
        """Google Search Tool ile teknoloji aramaları yap"""
        try:
            from typing import List
            articles = []
            
            # İngilizce Teknoloji Arama Terimleri
            english_queries = [
                "latest technology news 2025",
                "new tech products this week",
                "technology startup news",
                "latest software releases",
                "tech industry updates",
                "new technology innovations",
                "latest tech announcements",
                "technology trends 2025",
                "new tech companies",
                "latest tech reviews",
                "artificial intelligence news",
                "AI technology updates",
                "machine learning developments",
                "cybersecurity news",
                "cloud computing trends",
                "mobile app development",
                "gaming technology news",
                "electric vehicle technology",
                "blockchain cryptocurrency news",
                "social media technology"
            ]
            
            # Türkçe Teknoloji Arama Terimleri
            turkish_queries = [
                "teknoloji haberleri 2025",
                "yeni teknoloji ürünleri",
                "teknoloji girişim haberleri",
                "yazılım güncellemeleri",
                "teknoloji sektörü haberleri",
                "yeni teknoloji inovasyonları",
                "teknoloji duyuruları",
                "teknoloji trendleri 2025",
                "yeni teknoloji şirketleri",
                "teknoloji incelemeleri",
                "yapay zeka haberleri",
                "AI teknoloji güncellemeleri",
                "makine öğrenmesi gelişmeleri",
                "siber güvenlik haberleri",
                "bulut bilişim trendleri",
                "mobil uygulama geliştirme",
                "oyun teknolojisi haberleri",
                "elektrikli araç teknolojisi",
                "blockchain kripto haberleri",
                "sosyal medya teknolojisi",
                "akıllı telefon haberleri",
                "bilgisayar donanım haberleri",
                "e-ticaret teknolojisi",
                "fintech haberleri",
                "drone teknolojisi",
                "IoT haberleri",
                "5G teknolojisi",
                "yapay zeka uygulamaları",
                "robotik teknolojisi"
            ]
            
            # Tüm sorguları birleştir
            all_queries = english_queries + turkish_queries
            
            # Her sorgu için Google Search yap
            for query in all_queries:
                try:
                    search_articles = await self.api_collector.collect_from_google_search(query, max_results=3)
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