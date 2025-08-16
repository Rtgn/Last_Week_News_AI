from .base_agent import BaseAgent
from utils import DomainType
from data_collectors import APICollector

class AIAgent(BaseAgent):
    """Yapay Zeka alanı için özelleştirilmiş agent"""
    
    def get_domain_type(self) -> DomainType:
        return DomainType.AI
    
    def get_specialized_keywords(self) -> list:
        """AI alanına özel anahtar kelimeler"""
        return [
            # Temel AI Terimleri - Türkçe
            "yapay zeka", "makine öğrenmesi", "derin öğrenme", "neural network",
            "sinir ağı", "AI", "ML", "GPT", "LLM", "transformer", 
            "computer vision", "bilgisayarlı görü", "NLP", 
            "natural language processing", "doğal dil işleme",
            
            # AI Modelleri ve Teknolojileri
            "ChatGPT", "Claude", "Gemini", "Bard", "DALL-E", "Midjourney",
            "Stable Diffusion", "BERT", "RoBERTa", "T5", "PaLM", "LaMDA",
            "Whisper", "Codex", "Copilot",
            
            # AI Uygulama Alanları
            "speech recognition", "konuşma tanıma", "autonomous vehicles",
            "otonom araçlar", "robotics", "robotik", "recommendation systems",
            "öneri sistemleri", "predictive analytics", "tahminsel analitik",
            
            # AI Şirketleri ve Platformları
            "OpenAI", "Google AI", "Microsoft AI", "Meta AI", "Anthropic",
            "DeepMind", "NVIDIA AI", "IBM Watson", "Amazon AI", "Apple AI",
            "Tesla AI", "Hugging Face", "Stability AI", "Runway ML",
            
            # AI Geliştirme ve Araştırma
            "startup", "girişim", "araştırma", "research", "geliştirme",
            "development", "inovasyon", "innovation", "algorithm", "algoritma",
            "model", "dataset", "veri seti", "training", "eğitim",
            "inference", "çıkarım", "fine-tuning", "transfer learning",
            "aktarım öğrenmesi",
            
            # AI Etik ve Güvenlik
            "AI ethics", "yapay zeka etiği", "AI safety", "yapay zeka güvenliği",
            "bias", "önyargı", "fairness", "adillik", "privacy", "gizlilik",
            "security", "güvenlik", "transparency", "şeffaflık",
            "accountability", "sorumluluk",
            
            # AI Sektörleri ve Uygulamalar
            "healthcare AI", "sağlık AI", "finance AI", "finans AI",
            "education AI", "eğitim AI", "retail AI", "perakende AI",
            "manufacturing AI", "üretim AI", "agriculture AI", "tarım AI",
            "energy AI", "enerji AI", "transportation AI", "ulaşım AI"
        ]
    
    def get_exclude_keywords(self) -> list:
        """Hariç tutulacak kelimeler"""
        return [
            "eski", "geçmiş", "tarih", "legacy", "old", "past", "history",
            "outdated", "obsolete", "deprecated"
        ]
    
    def get_priority_sources(self) -> list:
        """Öncelikli kaynaklar"""
        return [
            # İngilizce AI Kaynakları
            "OpenAI Blog",
            "Google AI Blog",
            "MIT Technology Review",
            "The BAIR Blog",
            "AI News",
            "KDnuggets",
            "Analytics Vidhya",
            "Machine Learning Mastery",
            "Emerj AI Research",
            "AI Ethics Lab",
            "Oxford AI Ethics",
            "UNESCO AI Ethics",
            "IBM AI Ethics",
            "TechCrunch AI",
            "The Verge AI",
            "Ars Technica AI",
            "ZDNet AI",
            "Two Minute Papers",
            "Lex Fridman",
            "Sentdex",
            "3Blue1Brown",
            "Computerphile",
            "Google Developers",
            "Microsoft Developer",
            "OpenAI",
            # Türkçe AI Kaynakları
            "AITR",
            "TRT Haber Yapay Zeka",
            "Habertürk Yapay Zeka",
            "Webtekno Yapay Zeka",
            "Webrazzi AI",
            "Onedio Yapay Zeka",
            "Barış Özcan"
        ]
    
    def validate_ai_content(self, article) -> bool:
        """AI içeriği özel doğrulama"""
        # AI alanına özel kontroller
        title_lower = article.title.lower()
        content_lower = article.content.lower()
        
        # AI terimleri kontrolü
        ai_terms = [
            "ai", "artificial intelligence", "machine learning", "deep learning",
            "neural", "gpt", "llm", "transformer", "algorithm", "model",
            "yapay zeka", "makine öğrenmesi", "derin öğrenme", "algoritma"
        ]
        
        has_ai_term = any(term in title_lower or term in content_lower 
                         for term in ai_terms)
        
        if not has_ai_term:
            return False
        
        # Spam/ads kontrolü
        spam_indicators = [
            "click here", "subscribe now", "buy now", "limited time",
            "special offer", "discount", "sale", "free trial",
            "sponsored", "advertisement", "promoted"
        ]
        
        has_spam = any(indicator in title_lower or indicator in content_lower 
                      for indicator in spam_indicators)
        
        if has_spam:
            return False
        
        # Çok genel teknoloji terimleri kontrolü
        too_general_terms = [
            "technology", "tech", "digital", "online", "internet", "web",
            "teknoloji", "dijital", "çevrimiçi", "internet", "web"
        ]
        
        # Eğer sadece genel terimler varsa ve AI terimi yoksa reddet
        has_general_only = any(term in title_lower or term in content_lower 
                              for term in too_general_terms)
        
        if has_general_only and not has_ai_term:
            return False
        
        return True
    
    async def collect_from_google_search(self) -> list:
        """Google Search Tool ile AI haberleri topla"""
        api_collector = APICollector(self.config, self.logger, self.get_domain_type())
        
        # AI için özel arama sorguları
        search_queries = [
            "artificial intelligence news 2025",
            "AI developments 2025",
            "machine learning news",
            "deep learning research 2025",
            "GPT news 2025",
            "LLM developments",
            "AI startup news",
            "artificial intelligence research papers",
            "machine learning breakthroughs",
            "AI technology trends 2025"
        ]
        
        all_articles = []
        
        async with api_collector:
            for query in search_queries:
                try:
                    articles = await api_collector.collect_from_google_search(query, max_results=5)
                    all_articles.extend(articles)
                    self.logger.info(f"Google Search: '{query}' aramasından {len(articles)} makale")
                    
                    # Rate limiting
                    import asyncio
                    await asyncio.sleep(2)
                    
                except Exception as e:
                    self.logger.error(f"Google Search hatası '{query}': {e}")
                    continue
        
        return all_articles
    
    def get_ai_specific_metrics(self, article) -> dict:
        """AI içeriği için özel metrikler"""
        content_lower = article.content.lower()
        
        metrics = {
            'has_research_paper': any(term in content_lower for term in ['paper', 'research', 'study', 'arxiv']),
            'has_technical_details': any(term in content_lower for term in ['algorithm', 'model', 'architecture', 'implementation']),
            'has_company_news': any(term in content_lower for term in ['company', 'startup', 'funding', 'acquisition', 'partnership']),
            'has_ethical_discussion': any(term in content_lower for term in ['ethics', 'bias', 'fairness', 'privacy', 'security']),
            'has_performance_metrics': any(term in content_lower for term in ['accuracy', 'performance', 'benchmark', 'evaluation'])
        }
        
        return metrics 