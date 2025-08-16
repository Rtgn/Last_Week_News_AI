"""
Groq LLM İşleme Modülü
"""

import asyncio
from typing import List, Dict, Any, Optional
from groq import Groq
from utils import Config, Logger, Article, DomainType

class GroqProcessor:
    """Groq LLM işleme sınıfı"""
    
    def __init__(self, config: Config, logger: Logger):
        self.config = config
        self.logger = logger
        
        # Groq client
        api_key = config.get_groq_api_key()
        if not api_key:
            self.logger.warning("Groq API key not found")
            self.client = None
        else:
            self.client = Groq(api_key=api_key)
        
        # Model ayarları
        self.model = config.get_setting('llm.model', 'llama3-70b-8192')
        self.max_tokens = config.get_setting('llm.max_tokens', 4096)
        self.temperature = config.get_setting('llm.temperature', 0.7)
        self.top_p = config.get_setting('llm.top_p', 0.9)
        self.retry_attempts = config.get_setting('llm.retry_attempts', 3)
    
    async def create_domain_summary(self, domain: str, articles: List[Article]) -> str:
        """Domain için özet oluştur"""
        if not self.client or not articles:
            return f"{domain} alanında yeterli veri bulunamadı."
        
        try:
            # Makaleleri hazırla
            articles_text = self._prepare_articles_for_summary(articles)
            
            prompt = f"""
Aşağıdaki {domain} alanındaki makaleleri analiz ederek kapsamlı bir rapor oluşturun:

{articles_text}

ÖNEMLİ: Lütfen sadece {domain} alanıyla ilgili içerikleri analiz edin. Diğer alanlarla ilgili makaleleri göz ardı edin.

{self._get_domain_specific_instructions(domain)}

Raporu TAMAMEN TÜRKÇE olarak, 400-600 kelime arasında yazın. İngilizce kelime kullanmayın.
Paragraf paragraf, akıcı bir şekilde yazın. Başlık kullanmayın, sadece paragraflar olsun.
"""
            
            response = await self._make_groq_request(prompt)
            return response.strip()
            
        except Exception as e:
            self.logger.error(f"Domain özet oluşturma hatası: {e}")
            return f"{domain} alanında gelişmeler yaşanmıştır."
    
    async def extract_key_insights(self, domain: str, articles: List[Article]) -> List[str]:
        """Anahtar görüşleri çıkar"""
        if not self.client or not articles:
            return []
        
        try:
            # En önemli makaleleri seç (skoruna göre)
            top_articles = sorted(articles, key=lambda x: x.overall_score, reverse=True)[:10]
            articles_text = self._prepare_articles_for_summary(top_articles)
            
            prompt = f"""
Aşağıdaki {domain} alanındaki makalelerden en önemli 5-7 anahtar görüşü çıkarın:

{articles_text}

ÖNEMLİ: Lütfen sadece {domain} alanıyla ilgili içerikleri analiz edin. Diğer alanlarla ilgili makaleleri göz ardı edin.

Her görüşü kısa ve öz bir cümle olarak TAMAMEN TÜRKÇE yazın. İngilizce kelime kullanmayın.
Sadece görüşleri listeleyin, numaralandırmayın. "Here are the" gibi İngilizce ifadeler kullanmayın.
"""
            
            response = await self._make_groq_request(prompt)
            
            # Yanıtı satırlara böl
            insights = [line.strip() for line in response.split('\n') if line.strip()]
            
            # İlk 7 görüşü al
            return insights[:7]
            
        except Exception as e:
            self.logger.error(f"Anahtar görüş çıkarma hatası: {e}")
            return []
    
    async def create_overall_summary(self, domain_data: Dict[DomainType, Any]) -> str:
        """Genel özet oluştur"""
        if not self.client:
            return "Sistem genel bir özet oluşturamadı."
        
        try:
            # Her domain için özet bilgileri hazırla
            domain_summaries = []
            total_articles = 0
            
            for domain, data in domain_data.items():
                if data and hasattr(data, 'valid_articles') and data.valid_articles:
                    article_count = len(data.valid_articles)
                    total_articles += article_count
                    
                    summary = f"{domain.value.title()}: {article_count} makale"
                    if hasattr(data, 'summary') and data.summary:
                        summary += f" - {data.summary[:100]}..."
                    
                    domain_summaries.append(summary)
            
            if not domain_summaries:
                return "Bu hafta yeterli veri toplanamadı."
            
            prompt = f"""
Son 7 günde toplanan toplam {total_articles} makale analiz edilmiştir.

Alan bazlı özetler:
{chr(10).join(domain_summaries)}

Bu bilgilere dayanarak, edebiyat, yapay zeka, teknoloji ve bilim alanlarındaki genel gelişmeleri özetleyen kapsamlı bir rapor oluşturun.

Rapor şu bölümleri içermeli:
1. Genel bakış
2. Alanlar arası karşılaştırma
3. Öne çıkan gelişmeler
4. Gelecek beklentileri

Raporu Türkçe olarak, 300-400 kelime arasında yazın.
"""
            
            response = await self._make_groq_request(prompt)
            return response.strip()
            
        except Exception as e:
            self.logger.error(f"Genel özet oluşturma hatası: {e}")
            return "Sistem genel bir özet oluşturamadı."
    
    async def extract_highlights(self, domain_data: Dict[DomainType, Any]) -> List[str]:
        """Öne çıkan gelişmeleri çıkar"""
        if not self.client:
            return []
        
        try:
            # Tüm domain'lerden en iyi makaleleri topla
            all_highlights = []
            
            for domain, data in domain_data.items():
                if data and hasattr(data, 'valid_articles') and data.valid_articles:
                    # En yüksek skorlu makaleleri al
                    top_articles = sorted(data.valid_articles, 
                                        key=lambda x: x.overall_score, reverse=True)[:3]
                    
                    for article in top_articles:
                        highlight = f"{domain.value.title()}: {article.title}"
                        all_highlights.append(highlight)
            
            if not all_highlights:
                return []
            
            highlights_text = '\n'.join(all_highlights[:15])  # En fazla 15 makale
            
            prompt = f"""
Aşağıdaki makalelerden en önemli 8-10 öne çıkan gelişmeyi seçin:

{highlights_text}

Her gelişmeyi kısa ve öz bir cümle olarak Türkçe yazın.
Sadece gelişmeleri listeleyin, numaralandırmayın. "Here are the" gibi İngilizce ifadeler kullanmayın.
"""
            
            response = await self._make_groq_request(prompt)
            
            # Yanıtı satırlara böl
            highlights = [line.strip() for line in response.split('\n') if line.strip()]
            
            # İlk 10 gelişmeyi al
            return highlights[:10]
            
        except Exception as e:
            self.logger.error(f"Öne çıkan gelişmeler çıkarma hatası: {e}")
            return []
    
    async def generate_recommendations(self, domain_data: Dict[DomainType, Any]) -> List[str]:
        """Öneriler oluştur"""
        if not self.client:
            return []
        
        try:
            # Domain özetlerini hazırla
            domain_summaries = []
            for domain, data in domain_data.items():
                if data and hasattr(data, 'summary') and data.summary:
                    domain_summaries.append(f"{domain.value.title()}: {data.summary}")
            
            if not domain_summaries:
                return []
            
            summaries_text = '\n\n'.join(domain_summaries)
            
            prompt = f"""
Aşağıdaki alan özetlerine dayanarak, gelecek haftalar için 5-7 öneri oluşturun:

{summaries_text}

Öneriler şu kategorilerde olabilir:
- Takip edilmesi gereken gelişmeler
- Potansiyel fırsatlar
- Dikkat edilmesi gereken riskler
- Araştırma alanları

Her öneriyi kısa ve öz bir cümle olarak Türkçe yazın.
Sadece önerileri listeleyin, numaralandırmayın. "Here are the" gibi İngilizce ifadeler kullanmayın.
"""
            
            response = await self._make_groq_request(prompt)
            
            # Yanıtı satırlara böl
            recommendations = [line.strip() for line in response.split('\n') if line.strip()]
            
            # İlk 7 öneriyi al
            return recommendations[:7]
            
        except Exception as e:
            self.logger.error(f"Öneri oluşturma hatası: {e}")
            return []
    
    def _prepare_articles_for_summary(self, articles: List[Article]) -> str:
        """Makaleleri özet için hazırla"""
        if not articles:
            return ""
        
        articles_text = []
        for i, article in enumerate(articles[:10], 1):  # En fazla 10 makale
            text = f"{i}. {article.title}\n"
            if article.content:
                # İçeriği kısalt
                content_preview = article.content[:200] + "..." if len(article.content) > 200 else article.content
                text += f"   {content_preview}\n"
            articles_text.append(text)
        
        return '\n'.join(articles_text)
    
    def _get_domain_specific_instructions(self, domain: str) -> str:
        """Domain'e özel yazım talimatları"""
        instructions = {
            'literature': """
Edebiyat kültür gazetecisi gibi yazın. Kitap dünyasındaki trendleri, yeni çıkan eserleri, yazar haberlerini, 
yayıncılık sektöründeki gelişmeleri, edebiyat ödüllerini ve okuma kültüründeki değişimleri ele alın. 
Okuyucuların edebiyat dünyasındaki güncel durumu anlamasını sağlayacak şekilde yazın.
""",
            'ai': """
Yapay zeka teknoloji gazetecisi gibi yazın. AI alanındaki son gelişmeleri, şirket haberlerini, 
teknolojik yenilikleri, etik tartışmaları ve toplumsal etkileri ele alın. 
Teknik detayları anlaşılır şekilde açıklayın ve AI'nın günlük hayata etkilerini vurgulayın.
""",
            'technology': """
Teknoloji gazetecisi gibi yazın. Teknoloji dünyasındaki yenilikleri, ürün lansmanlarını, 
şirket haberlerini, güvenlik konularını ve dijital dönüşümü ele alın. 
Kullanıcı deneyimini ve teknolojinin pratik etkilerini ön plana çıkarın.
""",
            'science': """
Bilim gazetecisi gibi yazın. Bilimsel araştırmaları, keşifleri, akademik gelişmeleri, 
çevre konularını ve bilim dünyasındaki önemli haberleri ele alın. 
Karmaşık bilimsel konuları genel okuyucu için anlaşılır hale getirin.
"""
        }
        
        return instructions.get(domain, "Alanla ilgili önemli gelişmeleri ve haberleri ele alın.")
    
    async def _make_groq_request(self, prompt: str) -> str:
        """Groq API isteği yap"""
        if not self.client:
            return "Groq API kullanılamıyor."
        
        for attempt in range(self.retry_attempts):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": "Sen profesyonel bir içerik analisti ve özet yazarısın. Türkçe yanıtlar ver."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    max_tokens=self.max_tokens,
                    temperature=self.temperature,
                    top_p=self.top_p
                )
                
                return response.choices[0].message.content
                
            except Exception as e:
                self.logger.error(f"Groq API hatası (deneme {attempt + 1}): {e}")
                if attempt < self.retry_attempts - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                else:
                    return f"API hatası: {str(e)}"
        
        return "Groq API yanıt veremedi." 