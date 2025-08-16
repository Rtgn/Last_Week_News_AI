
import asyncio
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List

# Proje root'unu Python path'ine ekle
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from utils import Config, Logger, TimeUtils, FileUtils, DomainType, SystemStatus, FinalReport
from agents import LiteratureAgent, AIAgent, TechnologyAgent, ScienceAgent
from processors import GroqProcessor, ContentCleaner, ArticleGenerator

class GeçenHaftaAi:
    """Ana sistem sınıfı"""
    
    def __init__(self):
        self.config = Config()
        self.logger = Logger()
        self.time_utils = TimeUtils()
        self.file_utils = FileUtils()
        
        # Sistem durumu
        self.system_status = SystemStatus()
        
        # Agents
        self.agents = {
            DomainType.LITERATURE: LiteratureAgent(self.config, self.logger),
            DomainType.AI: AIAgent(self.config, self.logger),
            DomainType.TECHNOLOGY: TechnologyAgent(self.config, self.logger),
            DomainType.SCIENCE: ScienceAgent(self.config, self.logger)
        }
        
        # Processors
        self.groq_processor = GroqProcessor(self.config, self.logger)
        self.content_cleaner = ContentCleaner(self.logger)
        self.article_generator = ArticleGenerator(self.logger)
        
        # Veri depolama
        self.collected_data = {}
        
    async def run(self):
        """Ana sistem çalıştır"""
        try:
            self.logger.info("🚀 GeçenHaftaAi sistemi başlatılıyor...")
            self.system_status.start()
            
            # Konfigürasyon kontrolü
            if not self.config.validate_config():
                self.logger.error("❌ Konfigürasyon hatası!")
                return
            
            # Zaman aralığını belirle
            start_date, end_date = self.time_utils.get_recent_date_range(7)
            self.logger.info(f"📅 Tarih aralığı: {start_date.strftime('%d %B %Y')} - {end_date.strftime('%d %B %Y')}")
            
            # Her domain için veri topla
            for domain_type, agent in self.agents.items():
                self.logger.info(f"🔍 {domain_type.value.title()} alanında veri toplanıyor...")
                
                try:
                    domain_data = await agent.collect_and_process()
                    
                    # İçerik temizleme
                    if domain_data and domain_data.articles:
                        self.logger.info(f"🧹 {domain_type.value.title()} alanında içerik temizleniyor...")
                        cleaned_articles = await self.content_cleaner.clean_articles(domain_data.articles)
                        domain_data.articles = cleaned_articles
                        self.logger.success(f"✅ {domain_type.value.title()}: {len(cleaned_articles)} temizlenmiş makale")
                    
                    self.collected_data[domain_type] = domain_data
                    
                except Exception as e:
                    self.logger.error(f"❌ {domain_type.value.title()} alanında hata: {e}")
                    continue
            
            # Final rapor oluştur
            self.logger.info("📊 Final rapor oluşturuluyor...")
            final_report = await self._create_final_report(start_date, end_date)
            
            # Article Generator ile raporları oluştur ve kaydet
            self.logger.info("📝 Raporlar oluşturuluyor...")
            generated_report = await self.article_generator.generate_final_report(
                self.collected_data,
                self.system_status,
                "output"
            )
            self.logger.success(f"✅ Article Generator raporu oluşturuldu: {generated_report.timestamp}")
            
            # Eski rapor kaydetme yöntemi (geriye uyumluluk için)
            self._save_reports(final_report)
            
            self.logger.success("🎉 Sistem başarıyla tamamlandı!")
            
        except Exception as e:
            self.logger.error(f"❌ Sistem hatası: {e}")
            self.system_status.update(error=str(e), processing_time=0.0)
        
        finally:
            self.system_status.stop()
    
    async def _create_final_report(self, start_date: datetime, end_date: datetime) -> FinalReport:
        """Final rapor oluştur"""
        # Her domain için özet oluştur
        for domain_type, domain_data in self.collected_data.items():
            if domain_data and domain_data.articles:
                # LLM ile özet oluştur
                summary = await self.groq_processor.create_domain_summary(
                    domain_type.value,
                    domain_data.articles
                )
                domain_data.summary = summary
                
                # Anahtar görüşler çıkar
                insights = await self.groq_processor.extract_key_insights(
                    domain_type.value,
                    domain_data.articles
                )
                domain_data.key_insights = insights
        
        # Genel özet oluştur
        overall_summary = await self.groq_processor.create_overall_summary(self.collected_data)
        
        # Öne çıkan gelişmeler
        highlights = await self.groq_processor.extract_highlights(self.collected_data)
        
        # Öneriler
        recommendations = await self.groq_processor.generate_recommendations(self.collected_data)
        
        return FinalReport(
            period_start=start_date,
            period_end=end_date,
            domains=self.collected_data,
            system_status=self.system_status,
            summary=overall_summary,
            key_highlights=highlights,
            recommendations=recommendations
        )
    
    def _save_reports(self, final_report: FinalReport):
        """Raporları kaydet"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # JSON formatında kaydet
        json_filename = f"report_{timestamp}.json"
        self.file_utils.save_json(final_report.model_dump(), json_filename, "output")
        
        # Markdown formatında kaydet
        md_filename = f"report_{timestamp}.md"
        self.file_utils.save_markdown(final_report.to_markdown(), md_filename, "output")
        
        # HTML formatında kaydet
        html_content = self._create_html_report(final_report)
        html_filename = f"report_{timestamp}.html"
        self.file_utils.save_html(html_content, html_filename, "output")
        
        self.logger.info(f"📄 Raporlar kaydedildi: {json_filename}, {md_filename}, {html_filename}")
    
    def _create_html_report(self, final_report: FinalReport) -> str:
        """HTML rapor oluştur"""
        html_content = f"""
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GeçenHaftaAi - Haftalık Rapor</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #2c3e50;
            text-align: center;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #34495e;
            border-left: 4px solid #3498db;
            padding-left: 15px;
        }}
        h3 {{
            color: #2c3e50;
        }}
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }}
        .stat-card {{
            background: #ecf0f1;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }}
        .stat-number {{
            font-size: 2em;
            font-weight: bold;
            color: #3498db;
        }}
        .domain-section {{
            margin: 30px 0;
            padding: 20px;
            border: 1px solid #ddd;
            border-radius: 8px;
        }}
        .highlight {{
            background: #e8f5e8;
            padding: 15px;
            border-radius: 5px;
            margin: 10px 0;
        }}
        .recommendation {{
            background: #fff3cd;
            padding: 15px;
            border-radius: 5px;
            margin: 10px 0;
        }}
        .footer {{
            text-align: center;
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            color: #7f8c8d;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>GeçenHaftaAi - Haftalık Gelişme Raporu</h1>
        
        <div class="stats">
            <div class="stat-card">
                <div class="stat-number">{sum(len(domain_data.articles) for domain_data in final_report.domains.values())}</div>
                <div>Toplam Makale</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{sum(len(domain_data.articles) for domain_data in final_report.domains.values())}</div>
                <div>Geçerli Makale</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{len(final_report.domains)}</div>
                <div>Alan</div>
            </div>
        </div>
        
        <h2>Genel Bakış</h2>
        <p>{final_report.summary}</p>
        
        <h2>Alan Bazlı Özetler</h2>
        {self._generate_domain_html(final_report)}
        
        <h2>Öne Çıkan Gelişmeler</h2>
        {self._generate_highlights_html(final_report)}
        
        <h2>Öneriler</h2>
        {self._generate_recommendations_html(final_report)}
        
        <div class="footer">
            <p>Bu rapor GeçenHaftaAi sistemi tarafından otomatik olarak oluşturulmuştur.</p>
            <p>Rapor Tarihi: {final_report.generated_at.strftime('%d %B %Y, %H:%M')}</p>
        </div>
    </div>
</body>
</html>
        """
        return html_content
    
    def _generate_domain_html(self, final_report: FinalReport) -> str:
        """Domain HTML'i oluştur"""
        html = ""
        for domain, domain_data in final_report.domains.items():
            html += f"""
        <div class="domain-section">
            <h3>{domain.value.title()}</h3>
            <p><strong>Toplam Makale:</strong> {len(domain_data.articles)}</p>
            <p><strong>Geçerli Makale:</strong> {len(domain_data.articles)}</p>
            {f'<p><strong>Özet:</strong> {domain_data.summary}</p>' if domain_data.summary else ''}
        </div>
            """
        return html
    
    def _generate_highlights_html(self, final_report: FinalReport) -> str:
        """Highlights HTML'i oluştur"""
        html = ""
        for highlight in final_report.key_highlights:
            html += f'<div class="highlight">• {highlight}</div>'
        return html
    
    def _generate_recommendations_html(self, final_report: FinalReport) -> str:
        """Recommendations HTML'i oluştur"""
        html = ""
        for rec in final_report.recommendations:
            html += f'<div class="recommendation">• {rec}</div>'
        return html

async def main():
    """Ana fonksiyon"""
    system = GeçenHaftaAi()
    await system.run()

if __name__ == "__main__":
    asyncio.run(main()) 