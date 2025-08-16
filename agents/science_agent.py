"""
Bilim Agent
"""

from typing import List
from .base_agent import BaseAgent
from utils import DomainType

class ScienceAgent(BaseAgent):
    """Bilim alanı için özelleştirilmiş agent"""
    
    def get_domain_type(self) -> DomainType:
        return DomainType.SCIENCE
    
    def get_specialized_keywords(self) -> list:
        """Bilim alanına özel anahtar kelimeler"""
        return [
            # Temel Bilim Terimleri - Türkçe
            "bilim", "araştırma", "keşif", "buluş", "deney", "laboratuvar",
            "bilimsel", "akademik", "yayın", "makale", "konferans", "sempozyum",
            "çığır açan", "inovasyon", "breakthrough",
            
            # Büyük Bilimsel Kurumlar
            "CERN", "NASA", "ESA", "JAXA", "Roscosmos", "CNSA", "ISRO", "TÜBİTAK",
            
            # Uzay ve Astronomi
            "uzay", "astronomi", "kozmos", "evren", "galaksi", "gezegen", "uydu",
            "teleskop", "Hubble", "James Webb", "ISS", "Mars", "Ay", "Dünya",
            "space", "astronomy", "cosmos", "universe", "galaxy", "planet",
            "satellite", "telescope", "International Space Station", "Earth",
            
            # Fizik ve Parçacık Fiziği
            "fizik", "parçacık fiziği", "kuantum", "görelilik", "Higgs bozonu",
            "LHC", "nükleer", "füzyon", "plazma", "physics", "particle physics",
            "quantum", "relativity", "Higgs boson", "Large Hadron Collider",
            "nuclear", "fusion", "plasma",
            
            # Kimya ve Malzeme Bilimi
            "kimya", "moleküler", "kimyasal", "malzeme", "nanoteknoloji",
            "grafen", "katalizör", "chemistry", "molecular", "chemical",
            "material", "nanotechnology", "graphene", "catalyst",
            
            # Biyoloji ve Tıp
            "biyoloji", "tıp", "tıbbi", "genetik", "hücre", "aşı", "ilaç",
            "terapi", "biology", "medicine", "medical", "genetics", "DNA",
            "RNA", "protein", "cell", "vaccine", "drug", "therapy",
            
            # Matematik ve Bilgisayar Bilimi
            "matematik", "algoritma", "hesaplama", "istatistik", "modelleme",
            "simülasyon", "mathematics", "algorithm", "computation",
            "statistics", "modeling", "simulation",
            
            # Çevre ve İklim
            "çevre", "iklim", "iklim değişikliği", "küresel ısınma",
            "sürdürülebilirlik", "yenilenebilir enerji", "güneş", "rüzgar",
            "biyoçeşitlilik", "environment", "climate", "climate change",
            "global warming", "sustainability", "renewable energy", "solar",
            "wind", "biodiversity",
            
            # Enerji ve Teknoloji
            "enerji", "nükleer enerji", "güneş enerjisi", "rüzgar enerjisi",
            "pil", "elektrikli araç", "hidrojen", "energy", "nuclear energy",
            "solar energy", "wind energy", "battery", "electric vehicle",
            "hydrogen",
            
            # Bilimsel Metodoloji
            "hipotez", "teori", "metodoloji", "analiz", "gözlem", "ölçüm",
            "veri", "veri seti", "akran değerlendirmesi", "atıf", "hypothesis",
            "theory", "methodology", "analysis", "observation", "measurement",
            "data", "dataset", "peer review", "citation",
            
            # Bilimsel Etkinlikler
            "konferans", "sempozyum", "çalıştay", "işbirliği", "uluslararası",
            "ödül", "Nobel Ödülü", "conference", "symposium", "workshop",
            "collaboration", "international", "award", "Nobel Prize",
            
            # Bilimsel Kurumlar ve Projeler
            "enstitü", "üniversite", "laboratuvar", "gözlemevi", "görev",
            "proje", "deney", "deneme", "institute", "university", "laboratory",
            "observatory", "mission", "project", "experiment", "trial",
            
            # Bilimsel Yayınlar
            "dergi", "makale", "yayın", "ön baskı", "depo", "veritabanı",
            "arşiv", "journal", "article", "publication", "preprint",
            "repository", "database", "archive"
        ]
    
    def get_exclude_keywords(self) -> list:
        """Hariç tutulacak kelimeler"""
        return [
            "eski", "geçmiş", "tarih", "legacy", "old", "past", "history",
            "outdated", "obsolete", "deprecated", "disproven", "debunked"
        ]
    
    def get_priority_sources(self) -> list:
        """Öncelikli kaynaklar"""
        return [
            # Büyük Bilimsel Kurumlar
            "CERN",
            "NASA",
            "ESA",
            "JAXA",
            "Roscosmos",
            "CNSA",
            "ISRO",
            "TÜBİTAK",
            # Prestijli Bilimsel Dergiler
            "Nature",
            "Science",
            "Scientific American",
            "New Scientist",
            "Science Daily",
            "Phys.org",
            "EurekAlert!",
            "Science Alert",
            "Live Science",
            "Space.com",
            "Astronomy.com",
            "Physics World",
            "Chemistry World",
            "Biology News",
            # Türkçe Bilim Kaynakları
            "Bilim ve Teknik",
            "Bilim Genç",
            "TRT Bilim",
            "Hürriyet Bilim",
            # Popüler Bilim YouTube Kanalları
            "Kurzgesagt",
            "Veritasium",
            "Vsauce",
            "SciShow",
            "MinutePhysics",
            "Numberphile",
            "PBS Space Time",
            "CrashCourse",
            "TED-Ed",
            "ASAPScience",
            "Physics Girl",
            "SmarterEveryDay",
            "Mark Rober"
        ]
    
    def validate_science_content(self, article) -> bool:
        """Bilim içeriği özel doğrulama"""
        # Bilim alanına özel kontroller
        title_lower = article.title.lower()
        content_lower = article.content.lower()
        
        # Bilim terimleri kontrolü
        science_terms = [
            "science", "research", "study", "experiment", "discovery",
            "bilim", "araştırma", "çalışma", "deney", "keşif", "buluş"
        ]
        
        has_science_term = any(term in title_lower or term in content_lower 
                              for term in science_terms)
        
        if not has_science_term:
            return False
        
        # Spam/ads kontrolü
        spam_indicators = [
            "click here", "subscribe now", "buy now", "limited time",
            "special offer", "discount", "sale", "free trial",
            "sponsored", "advertisement", "promoted", "ad"
        ]
        
        has_spam = any(indicator in title_lower or indicator in content_lower 
                      for indicator in spam_indicators)
        
        if has_spam:
            return False
        
        # Pseudoscience kontrolü
        pseudoscience_terms = [
            "conspiracy", "hoax", "fake", "pseudoscience", "alternative medicine",
            "conspirasyon", "sahte", "yalan", "sözde bilim", "alternatif tıp"
        ]
        
        has_pseudoscience = any(term in title_lower or term in content_lower 
                               for term in pseudoscience_terms)
        
        if has_pseudoscience:
            return False
        
        return True
    
    def get_science_specific_metrics(self, article) -> dict:
        """Bilim içeriği için özel metrikler"""
        content_lower = article.content.lower()
        
        metrics = {
            'has_research_paper': any(term in content_lower for term in ['paper', 'publication', 'journal', 'study', 'research']),
            'has_experiment': any(term in content_lower for term in ['experiment', 'trial', 'test', 'deney', 'test']),
            'has_discovery': any(term in content_lower for term in ['discovery', 'finding', 'breakthrough', 'keşif', 'buluş']),
            'has_conference': any(term in content_lower for term in ['conference', 'symposium', 'meeting', 'konferans', 'toplantı']),
            'has_award': any(term in content_lower for term in ['award', 'prize', 'nobel', 'ödül', 'mükafat']),
            'has_peer_review': any(term in content_lower for term in ['peer-reviewed', 'peer review', 'academic', 'akademik']),
            'has_methodology': any(term in content_lower for term in ['method', 'methodology', 'approach', 'yöntem', 'metodoloji']),
            'has_results': any(term in content_lower for term in ['results', 'findings', 'conclusion', 'sonuç', 'bulgu'])
        }
        
        return metrics
    
    def get_science_fields(self, article) -> list:
        """Bilim alanlarını tespit et"""
        content_lower = article.content.lower()
        fields = []
        
        field_mappings = {
            'physics': ['physics', 'fizik', 'quantum', 'particle', 'nuclear'],
            'chemistry': ['chemistry', 'kimya', 'molecular', 'chemical', 'reaction'],
            'biology': ['biology', 'biyoloji', 'genetic', 'dna', 'protein', 'cell'],
            'medicine': ['medicine', 'tıp', 'medical', 'health', 'sağlık', 'treatment'],
            'astronomy': ['astronomy', 'astronomi', 'space', 'uzay', 'planet', 'galaxy'],
            'mathematics': ['mathematics', 'matematik', 'math', 'equation', 'theorem'],
            'environmental': ['environment', 'çevre', 'climate', 'iklim', 'ecology']        }
        
        for field, keywords in field_mappings.items():
            if any(keyword in content_lower for keyword in keywords):
                fields.append(field)
        
        return fields
    
    async def collect_from_google_search(self) -> List:
        """Google Search Tool ile bilim aramaları yap"""
        try:
            from typing import List
            articles = []
            
            # Bilim ile ilgili arama terimleri
            search_queries = [
                "latest scientific discoveries 2025",
                "new research findings this week",
                "science breakthroughs 2025",
                "latest research papers published",
                "scientific studies this week",
                "new discoveries in science",
                "research news today",
                "scientific breakthroughs recent",
                "latest science news",
                "research findings 2025"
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