"""
Article Generator Module

This module provides functionality to generate final reports and articles
from processed data, including JSON, Markdown, and HTML output formats.
"""

import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path
import jinja2
from loguru import logger

from utils.models import (
    DomainData, SystemStatus, ProcessingResult,
    DomainType, Article
)
from utils.logger import Logger
from utils.file_utils import FileUtils
from pydantic import BaseModel, Field
from typing import Dict, List, Optional


class GeneratedFinalReport(BaseModel):
    """Generated final report for ArticleGenerator"""
    timestamp: str
    system_status: SystemStatus
    domain_data: Dict[DomainType, DomainData]
    summary: str
    key_insights: List[str] = Field(default_factory=list)
    highlights: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)


class ArticleGenerator:
    """Article and report generation utility."""
    
    def __init__(self, logger_instance: Optional[Logger] = None):
        """Initialize the article generator.
        
        Args:
            logger_instance: Logger instance for logging
        """
        self.logger = logger_instance or Logger(__name__)
        self.file_utils = FileUtils()
        
        # Initialize Jinja2 environment for templates
        self.jinja_env = jinja2.Environment(
            loader=jinja2.FileSystemLoader('templates'),
            autoescape=True,
            trim_blocks=True,
            lstrip_blocks=True
        )
        
        # Create templates directory if it doesn't exist
        Path('templates').mkdir(exist_ok=True)
        
        # Create default templates
        self._create_default_templates()
    
    async def generate_final_report(
        self,
        domain_data: Dict[DomainType, DomainData],
        system_status: SystemStatus,
        output_dir: str = "output"
    ) -> GeneratedFinalReport:
        """Generate final comprehensive report from all domain data.
        
        Args:
            domain_data: Dictionary of domain data by domain type
            system_status: System status information
            output_dir: Output directory for reports
            
        Returns:
            FinalReport object
        """
        try:
            self.logger.info("Generating final comprehensive report...")
            
            # Create output directory
            Path(output_dir).mkdir(exist_ok=True)
            
            # Generate timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Create final report
            final_report = GeneratedFinalReport(
                timestamp=timestamp,
                system_status=system_status,
                domain_data=domain_data,
                summary="",
                key_insights=[],
                highlights=[],
                recommendations=[]
            )
            
            # Generate summary
            final_report.summary = await self._generate_summary(domain_data)
            
            # Generate key insights
            final_report.key_insights = await self._generate_key_insights(domain_data)
            
            # Generate highlights
            final_report.highlights = await self._generate_highlights(domain_data)
            
            # Generate recommendations
            final_report.recommendations = await self._generate_recommendations(domain_data)
            
            # Save reports in different formats
            self._save_reports(final_report, output_dir, timestamp)
            
            self.logger.info("Final report generated successfully")
            return final_report
            
        except Exception as e:
            self.logger.error(f"Error generating final report: {str(e)}")
            raise
    
    async def _generate_summary(self, domain_data: Dict[DomainType, DomainData]) -> str:
        """Generate overall summary from all domains.
        
        Args:
            domain_data: Dictionary of domain data by domain type
            
        Returns:
            Summary text
        """
        try:
            total_articles = sum(len(data.articles) for data in domain_data.values())
            total_sources = sum(len(set(article.source.name for article in data.articles)) for data in domain_data.values())
            
            summary_parts = []
            
            # Overall statistics
            summary_parts.append(
                f"Bu hafta toplam {total_articles} makale {total_sources} farklı kaynaktan toplandı. "
                f"Veriler {len(domain_data)} ana alandan geliyor: "
                f"{', '.join([domain.value for domain in domain_data.keys()])}."
            )
            
            # Domain-specific summaries
            for domain_type, data in domain_data.items():
                if data.articles:
                    domain_name = domain_type.value
                    article_count = len(data.articles)
                    top_topic = await self._get_top_topic(data.articles)
                    
                    summary_parts.append(
                        f"{domain_name} alanında {article_count} makale bulundu. "
                        f"En öne çıkan konu: {top_topic}."
                    )
            
            return " ".join(summary_parts)
            
        except Exception as e:
            self.logger.error(f"Error generating summary: {str(e)}")
            return "Özet oluşturulurken hata oluştu."
    
    async def _generate_key_insights(self, domain_data: Dict[DomainType, DomainData]) -> List[str]:
        """Generate key insights from all domains.
        
        Args:
            domain_data: Dictionary of domain data by domain type
            
        Returns:
            List of key insights
        """
        try:
            insights = []
            
            for domain_type, data in domain_data.items():
                if not data.articles:
                    continue
                
                domain_name = domain_type.value
                
                # Get top articles by reliability score
                top_articles = sorted(
                    data.articles,
                    key=lambda x: x.reliability_score or 0,
                    reverse=True
                )[:3]
                
                for article in top_articles:
                    insight = f"{domain_name}: {article.title}"
                    if article.key_insights:
                        insight += f" - {article.key_insights[0]}"
                    insights.append(insight)
            
            return insights[:10]  # Limit to top 10 insights
            
        except Exception as e:
            self.logger.error(f"Error generating key insights: {str(e)}")
            return ["Ana içgörüler oluşturulurken hata oluştu."]
    
    async def _generate_highlights(self, domain_data: Dict[DomainType, DomainData]) -> List[str]:
        """Generate highlights from all domains.
        
        Args:
            domain_data: Dictionary of domain data by domain type
            
        Returns:
            List of highlights
        """
        try:
            highlights = []
            
            for domain_type, data in domain_data.items():
                if not data.articles:
                    continue
                
                domain_name = domain_type.value
                
                # Get recent articles
                recent_articles = [
                    article for article in data.articles
                    if article.published_date and article.published_date.isoformat() >= 
                    (datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).isoformat())
                ]
                
                if recent_articles:
                    highlights.append(
                        f"{domain_name} alanında son 24 saatte {len(recent_articles)} yeni gelişme kaydedildi."
                    )
                
                # Get trending topics
                trending_topics = await self._get_trending_topics(data.articles)
                if trending_topics:
                    highlights.append(
                        f"{domain_name} alanında öne çıkan konular: {', '.join(trending_topics[:3])}"
                    )
            
            return highlights
            
        except Exception as e:
            self.logger.error(f"Error generating highlights: {str(e)}")
            return ["Öne çıkan gelişmeler oluşturulurken hata oluştu."]
    
    async def _generate_recommendations(self, domain_data: Dict[DomainType, DomainData]) -> List[str]:
        """Generate recommendations based on collected data.
        
        Args:
            domain_data: Dictionary of domain data by domain type
            
        Returns:
            List of recommendations
        """
        try:
            recommendations = []
            
            # Overall recommendations
            total_articles = sum(len(data.articles) for data in domain_data.values())
            
            if total_articles < 10:
                recommendations.append(
                    "Daha fazla kaynak eklenerek veri çeşitliliği artırılabilir."
                )
            
            # Domain-specific recommendations
            for domain_type, data in domain_data.items():
                if not data.articles:
                    recommendations.append(
                        f"{domain_type.value} alanı için daha fazla kaynak eklenmeli."
                    )
                elif len(data.articles) < 3:
                    recommendations.append(
                        f"{domain_type.value} alanında daha fazla içerik toplanmalı."
                    )
            
            # Quality recommendations
            low_quality_count = sum(
                len([a for a in data.articles if (a.reliability_score or 0) < 0.5])
                for data in domain_data.values()
            )
            
            if low_quality_count > total_articles * 0.3:
                recommendations.append(
                    "İçerik kalitesini artırmak için daha güvenilir kaynaklar kullanılmalı."
                )
            
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Error generating recommendations: {str(e)}")
            return ["Öneriler oluşturulurken hata oluştu."]
    
    async def _get_top_topic(self, articles: List[Article]) -> str:
        """Get the most common topic from articles.
        
        Args:
            articles: List of articles
            
        Returns:
            Top topic
        """
        try:
            # Simple topic extraction from titles
            words = []
            for article in articles:
                if article.title:
                    words.extend(article.title.lower().split())
            
            # Remove common words
            common_words = {'ve', 'ile', 'için', 'bu', 'bir', 'da', 'de', 'mi', 'mu', 'the', 'and', 'for', 'in', 'on', 'at', 'to', 'of', 'a', 'an'}
            words = [w for w in words if w not in common_words and len(w) > 3]
            
            if words:
                from collections import Counter
                return Counter(words).most_common(1)[0][0]
            
            return "Genel"
            
        except Exception as e:
            self.logger.error(f"Error getting top topic: {str(e)}")
            return "Genel"
    
    async def _get_trending_topics(self, articles: List[Article]) -> List[str]:
        """Get trending topics from articles.
        
        Args:
            articles: List of articles
            
        Returns:
            List of trending topics
        """
        try:
            # Extract topics from tags and titles
            topics = []
            
            for article in articles:
                if article.tags:
                    topics.extend(article.tags)
                elif article.title:
                    # Extract key words from title
                    words = article.title.lower().split()
                    topics.extend([w for w in words if len(w) > 4])
            
            if topics:
                from collections import Counter
                return [topic for topic, count in Counter(topics).most_common(5)]
            
            return []
            
        except Exception as e:
            self.logger.error(f"Error getting trending topics: {str(e)}")
            return []
    
    def _save_reports(
        self,
        final_report: GeneratedFinalReport,
        output_dir: str,
        timestamp: str
    ) -> None:
        """Save reports in different formats.
        
        Args:
            final_report: Final report to save
            output_dir: Output directory
            timestamp: Timestamp for filenames
        """
        try:
            # Save JSON report
            json_path = Path(output_dir) / f"report_{timestamp}.json"
            self.file_utils.save_json(
                final_report.dict(),
                str(json_path)
            )
            
            # Save Markdown report
            md_path = Path(output_dir) / f"report_{timestamp}.md"
            self._save_markdown_report(final_report, str(md_path))
            
            # Save HTML report
            html_path = Path(output_dir) / f"report_{timestamp}.html"
            self._save_html_report(final_report, str(html_path))
            
            self.logger.info(f"Reports saved to {output_dir}")
            
        except Exception as e:
            self.logger.error(f"Error saving reports: {str(e)}")
    
    def _save_markdown_report(self, final_report: GeneratedFinalReport, filepath: str) -> None:
        """Save report in Markdown format.
        
        Args:
            final_report: Final report to save
            filepath: Output file path
        """
        try:
            md_content = []
            
            # Header
            md_content.append("# GeçenHaftaAi - Haftalık Gelişme Raporu")
            md_content.append(f"**Rapor Tarihi:** {datetime.now().strftime('%d %B %Y, %H:%M')}")
            md_content.append(f"**Dönem:** {datetime.now().strftime('%d %B %Y')} - {datetime.now().strftime('%d %B %Y')}")
            md_content.append("")
            
            # Genel Bakış
            total_articles = sum(len(domain_data.articles) for domain_data in final_report.domain_data.values())
            valid_articles = sum(len(domain_data.valid_articles) for domain_data in final_report.domain_data.values())
            md_content.append("## Genel Bakış")
            md_content.append(f"Bu raporda son 7 günde edebiyat, yapay zeka, teknoloji ve bilim alanlarında yaşanan önemli gelişmeler ele alınmıştır.")
            md_content.append("")
            md_content.append(f"**Toplam Makale:** {total_articles}")
            md_content.append(f"**Geçerli Makale:** {valid_articles}")
            md_content.append("")
            
            # Alan Bazlı Raporlar
            md_content.append("## Alan Bazlı Özetler")
            md_content.append("")
            
            # Her domain için ayrı rapor
            for domain_type, domain_data in final_report.domain_data.items():
                if domain_data.articles:
                    domain_name = {
                        'literature': 'Literature',
                        'ai': 'Ai', 
                        'technology': 'Technology',
                        'science': 'Science'
                    }.get(domain_type.value, domain_type.value.title())
                    
                    article_count = len(domain_data.articles)
                    valid_count = len(domain_data.valid_articles)
                    
                    md_content.append(f"### {domain_name}")
                    md_content.append("")
                    md_content.append(f"{domain_type.value} alanında {article_count} makale toplandı, {valid_count} tanesi geçerli.")
                    md_content.append("")
                    
                    # Domain özeti
                    if hasattr(domain_data, 'summary') and domain_data.summary:
                        md_content.append(f"**Özet:** {domain_data.summary}")
                        md_content.append("")
                    
                    # Anahtar görüşler
                    if hasattr(domain_data, 'key_insights') and domain_data.key_insights:
                        md_content.append("**Önemli Görüşler:**")
                        for insight in domain_data.key_insights:
                            md_content.append(f"- {insight}")
                        md_content.append("")
            
            # Öne Çıkan Gelişmeler
            if final_report.highlights:
                md_content.append("## Öne Çıkan Gelişmeler")
                for highlight in final_report.highlights:
                    md_content.append(f"- {highlight}")
                md_content.append("")
            
            # Öneriler
            if final_report.recommendations:
                md_content.append("## Öneriler")
                for rec in final_report.recommendations:
                    md_content.append(f"- {rec}")
                md_content.append("")
            
            # Recommendations
            if final_report.recommendations:
                md_content.append("## Öneriler")
                for rec in final_report.recommendations:
                    md_content.append(f"- {rec}")
                md_content.append("")
            
            # System Status
            if final_report.system_status:
                md_content.append("## Sistem Durumu")
                md_content.append(f"**Toplam İşlem Süresi:** {final_report.system_status.total_processing_time:.2f} saniye")
                md_content.append(f"**Başarılı Alanlar:** {final_report.system_status.successful_domains}")
                md_content.append(f"**Hata Sayısı:** {final_report.system_status.error_count}")
                md_content.append("")
            
            # Write to file
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write('\n'.join(md_content))
                
        except Exception as e:
            self.logger.error(f"Error saving markdown report: {str(e)}")
    
    def _save_html_report(self, final_report: GeneratedFinalReport, filepath: str) -> None:
        """Save report in HTML format.
        
        Args:
            final_report: Final report to save
            filepath: Output file path
        """
        try:
            # Use simple HTML template
            html_template = """
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GeçenHaftaAi - Haftalık Rapor</title>
    <style>
        body { font-family: Arial, sans-serif; line-height: 1.6; margin: 0; padding: 20px; }
        .container { max-width: 1200px; margin: 0 auto; }
        h1 { color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }
        h2 { color: #34495e; margin-top: 30px; }
        h3 { color: #7f8c8d; }
        .summary { background: #ecf0f1; padding: 15px; border-radius: 5px; margin: 20px 0; }
        .insights { background: #e8f5e8; padding: 15px; border-radius: 5px; margin: 20px 0; }
        .highlights { background: #fff3cd; padding: 15px; border-radius: 5px; margin: 20px 0; }
        .recommendations { background: #f8d7da; padding: 15px; border-radius: 5px; margin: 20px 0; }
        .article { border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px; }
        .meta { color: #666; font-size: 0.9em; }
        .status { background: #d1ecf1; padding: 15px; border-radius: 5px; margin: 20px 0; }
    </style>
</head>
<body>
    <div class="container">
        <h1>GeçenHaftaAi - Haftalık Rapor</h1>
        <p><strong>Tarih:</strong> {{ timestamp }}</p>
        <p><strong>Oluşturulma Zamanı:</strong> {{ created_time }}</p>
        
        <div class="summary">
            <h2>Özet</h2>
            <p>{{ summary }}</p>
        </div>
        
        {% if key_insights %}
        <div class="insights">
            <h2>Ana İçgörüler</h2>
            <ul>
                {% for insight in key_insights %}
                <li>{{ insight }}</li>
                {% endfor %}
            </ul>
        </div>
        {% endif %}
        
        {% if highlights %}
        <div class="highlights">
            <h2>Öne Çıkan Gelişmeler</h2>
            <ul>
                {% for highlight in highlights %}
                <li>{{ highlight }}</li>
                {% endfor %}
            </ul>
        </div>
        {% endif %}
        
        <h2>Alan Bazlı Raporlar</h2>
        {% for domain_type, domain_data in domain_data.items() %}
            {% if domain_data.articles %}
            <h3>{{ domain_type.value }}</h3>
            <p><strong>Toplam Makale:</strong> {{ domain_data.articles|length }}</p>
            <p><strong>Kaynak Sayısı:</strong> {{ domain_data.articles|map(attribute='source.name')|unique|list|length }}</p>
            
            {% for article in domain_data.articles[:5] %}
            <div class="article">
                <h4>{{ article.title }}</h4>
                <div class="meta">
                    {% if article.author %}<strong>Yazar:</strong> {{ article.author }} | {% endif %}
                    {% if article.published_date %}<strong>Tarih:</strong> {{ article.published_date }} | {% endif %}
                    {% if article.reliability_score %}<strong>Güvenilirlik:</strong> {{ "%.2f"|format(article.reliability_score) }}{% endif %}
                </div>
                {% if article.summary %}<p>{{ article.summary }}</p>{% endif %}
            </div>
            {% endfor %}
            {% endif %}
        {% endfor %}
        
        {% if recommendations %}
        <div class="recommendations">
            <h2>Öneriler</h2>
            <ul>
                {% for rec in recommendations %}
                <li>{{ rec }}</li>
                {% endfor %}
            </ul>
        </div>
        {% endif %}
        
        {% if system_status %}
        <div class="status">
            <h2>Sistem Durumu</h2>
            <p><strong>Toplam İşlem Süresi:</strong> {{ "%.2f"|format(system_status.total_processing_time) }} saniye</p>
            <p><strong>Başarılı Alanlar:</strong> {{ system_status.successful_domains }}</p>
            <p><strong>Hata Sayısı:</strong> {{ system_status.error_count }}</p>
        </div>
        {% endif %}
    </div>
</body>
</html>
            """
            
            # Render template
            template = self.jinja_env.from_string(html_template)
            html_content = template.render(
                timestamp=final_report.timestamp,
                created_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                summary=final_report.summary,
                key_insights=final_report.key_insights,
                highlights=final_report.highlights,
                domain_data=final_report.domain_data,
                recommendations=final_report.recommendations,
                system_status=final_report.system_status
            )
            
            # Write to file
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html_content)
                
        except Exception as e:
            self.logger.error(f"Error saving HTML report: {str(e)}")
    
    def _create_default_templates(self) -> None:
        """Create default Jinja2 templates."""
        try:
            templates_dir = Path('templates')
            templates_dir.mkdir(exist_ok=True)
            
            # Create a simple base template
            base_template = """
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}GeçenHaftaAi{% endblock %}</title>
    <style>
        body { font-family: Arial, sans-serif; line-height: 1.6; margin: 0; padding: 20px; }
        .container { max-width: 1200px; margin: 0 auto; }
        h1 { color: #2c3e50; }
        h2 { color: #34495e; }
        .content { background: #f8f9fa; padding: 20px; border-radius: 5px; }
    </style>
</head>
<body>
    <div class="container">
        {% block content %}{% endblock %}
    </div>
</body>
</html>
            """
            
            with open(templates_dir / 'base.html', 'w', encoding='utf-8') as f:
                f.write(base_template)
                
        except Exception as e:
            self.logger.error(f"Error creating default templates: {str(e)}") 