from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from enum import Enum

class DomainType(str, Enum):
    LITERATURE = "literature"
    AI = "ai"
    TECHNOLOGY = "technology"
    SCIENCE = "science"

class SourceType(str, Enum):
    NEWS = "news"
    RSS = "rss"
    YOUTUBE = "youtube"
    ACADEMIC = "academic"
    BLOG = "blog"

class ContentType(str, Enum):
    ARTICLE = "article"
    VIDEO = "video"
    RESEARCH_PAPER = "research_paper"
    BLOG_POST = "blog_post"
    NEWS_ITEM = "news_item"

class Source(BaseModel):
    name: str
    url: str
    type: SourceType
    language: str = "en"
    reliability: float = Field(ge=0.0, le=1.0, default=0.8)
    
    @validator('reliability') #Doğrulama işlemlerimi Pydantic'in validator fonksiyonu ile yapan bir dedektordür.
    def validate_reliability(cls, v):
        if not 0.0 <= v <= 1.0:
            raise ValueError('Reliability must be between 0.0 and 1.0')
        return v

class Article(BaseModel):
    id: str
    title: str
    content: str
    url: str
    source: Source
    domain: DomainType
    content_type: ContentType = ContentType.ARTICLE
    
    # Metadata
    published_date: Optional[datetime] = None
    author: Optional[str] = None
    summary: Optional[str] = None
    keywords: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    key_insights: List[str] = Field(default_factory=list)
    
    # Validation scores
    reliability_score: float = Field(ge=0.0, le=1.0, default=0.5)
    relevance_score: float = Field(ge=0.0, le=1.0, default=0.5)
    freshness_score: float = Field(ge=0.0, le=1.0, default=0.5)
    
    # Processing info
    collected_at: datetime = Field(default_factory=datetime.now)
    processed_at: Optional[datetime] = None
    is_validated: bool = False
    is_duplicate: bool = False
    
    # Additional data
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    @validator('title')
    def validate_title(cls, v):
        if not v or len(v.strip()) < 5:
            raise ValueError('Title must be at least 5 characters long')
        return v.strip()
    
    @validator('content')
    def validate_content(cls, v):
        if not v or len(v.strip()) < 50:  # RSS için daha esnek
            raise ValueError('Content must be at least 50 characters long')
        return v.strip()
    
    @property
    def overall_score(self) -> float:
        """Genel kalite skoru"""
        return (self.reliability_score + self.relevance_score + self.freshness_score) / 3
    
    def to_dict(self) -> Dict[str, Any]:
        """Sözlük formatına çevir"""
        return self.dict()

class ValidationResult(BaseModel):
    """Doğrulama sonucu"""
    article_id: str
    is_valid: bool
    reliability_score: float
    relevance_score: float
    freshness_score: float
    validation_notes: List[str] = Field(default_factory=list)
    validated_at: datetime = Field(default_factory=datetime.now)
    
    @property
    def overall_score(self) -> float:
        """Genel doğrulama skoru"""
        return (self.reliability_score + self.relevance_score + self.freshness_score) / 3

class ProcessingResult(BaseModel):
    """İşleme sonucu"""
    domain: DomainType
    total_articles: int
    valid_articles: int
    processed_articles: int
    processing_time: float
    errors: List[str] = Field(default_factory=list)
    processed_at: datetime = Field(default_factory=datetime.now)
    
    @property
    def success_rate(self) -> float:
        """Başarı oranı"""
        if self.total_articles == 0:
            return 0.0
        return (self.valid_articles / self.total_articles) * 100

class DomainData(BaseModel):
    """Alan verisi"""
    domain: DomainType
    articles: List[Article] = Field(default_factory=list)
    processing_result: Optional[ProcessingResult] = None
    summary: Optional[str] = None
    key_insights: List[str] = Field(default_factory=list)
    
    @property
    def article_count(self) -> int:
        """Makale sayısı"""
        return len(self.articles)
    
    @property
    def valid_articles(self) -> List[Article]:
        """Geçerli makaleler"""
        return [article for article in self.articles if article.is_validated and not article.is_duplicate]
    
    @property
    def top_articles(self, limit: int = 10) -> List[Article]:
        """En iyi makaleler"""
        valid_articles = self.valid_articles
        return sorted(valid_articles, key=lambda x: x.overall_score, reverse=True)[:limit]

class SystemStatus(BaseModel):
    """Sistem durumu"""
    is_running: bool = False
    start_time: Optional[datetime] = None
    last_update: Optional[datetime] = None
    total_processed: int = 0
    total_valid: int = 0
    total_processing_time: float = 0.0
    errors: List[str] = Field(default_factory=list)
    performance_metrics: Dict[str, float] = Field(default_factory=dict)
    
    def start(self):
        """Sistemi başlat"""
        self.is_running = True
        self.start_time = datetime.now()
        self.last_update = datetime.now()
    
    def stop(self):
        """Sistemi durdur"""
        self.is_running = False
        self.last_update = datetime.now()
    
    def update(self, processed: int = 0, valid: int = 0, processing_time: float = 0.0, error: str = None):
        """Durumu güncelle"""
        self.last_update = datetime.now()
        self.total_processed += processed
        self.total_valid += valid
        self.total_processing_time += processing_time
        if error:
            self.errors.append(error)

class FinalReport(BaseModel):
    """Final rapor"""
    generated_at: datetime = Field(default_factory=datetime.now)
    period_start: datetime
    period_end: datetime
    domains: Dict[DomainType, DomainData]
    system_status: SystemStatus
    summary: str
    key_highlights: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    
    @property
    def total_articles(self) -> int:
        """Toplam makale sayısı"""
        return sum(domain.article_count for domain in self.domains.values())
    
    @property
    def total_valid_articles(self) -> int:
        """Toplam geçerli makale sayısı"""
        return sum(len(domain.valid_articles) for domain in self.domains.values())
    
    def get_domain_summary(self, domain: DomainType) -> str:
        """Belirli bir alan için özet"""
        domain_data = self.domains.get(domain)
        if not domain_data:
            return f"{domain.value} alanında veri bulunamadı."
        
        return f"{domain.value} alanında {domain_data.article_count} makale toplandı, {len(domain_data.valid_articles)} tanesi geçerli."
    
    def to_markdown(self) -> str:
        """Markdown formatında rapor oluştur"""
        md_content = f"""# GeçenHaftaAi - Haftalık Gelişme Raporu

**Rapor Tarihi:** {self.generated_at.strftime('%d %B %Y, %H:%M')}
**Dönem:** {self.period_start.strftime('%d %B %Y')} - {self.period_end.strftime('%d %B %Y')}

## Genel Bakış

Bu raporda son 7 günde edebiyat, yapay zeka, teknoloji ve bilim alanlarında yaşanan önemli gelişmeler ele alınmıştır.

**Toplam Makale:** {self.total_articles}
**Geçerli Makale:** {self.total_valid_articles}

## Alan Bazlı Özetler

"""
        
        for domain, domain_data in self.domains.items():
            md_content += f"### {domain.value.title()}\n\n"
            md_content += f"{self.get_domain_summary(domain)}\n\n"
            
            if domain_data.summary:
                md_content += f"**Özet:** {domain_data.summary}\n\n"
            
            if domain_data.key_insights:
                md_content += "**Önemli Görüşler:**\n"
                for insight in domain_data.key_insights:
                    md_content += f"- {insight}\n"
                md_content += "\n"
        
        if self.key_highlights:
            md_content += "## Öne Çıkan Gelişmeler\n\n"
            for highlight in self.key_highlights:
                md_content += f"- {highlight}\n"
            md_content += "\n"
        
        if self.recommendations:
            md_content += "## Öneriler\n\n"
            for rec in self.recommendations:
                md_content += f"- {rec}\n"
            md_content += "\n"
        
        md_content += f"---\n*Bu rapor GeçenHaftaAi sistemi tarafından otomatik olarak oluşturulmuştur.*"
        
        return md_content 