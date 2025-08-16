"""
Konfigürasyon Yönetimi
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv

class Config:
    
    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self._settings = None
        self._sources = None
        self._keywords = None
        
        # .env dosyasını yükle
        load_dotenv()
        
        # Konfigürasyon dosyalarını yükle
        self._load_configs()
    
    def _load_configs(self):
        """Tüm konfigürasyon dosyalarını yükle"""
        try:
            # Ana ayarlar
            settings_path = self.config_dir / "settings.yaml"
            if settings_path.exists():
                with open(settings_path, 'r', encoding='utf-8') as f:
                    self._settings = yaml.safe_load(f)
            
            # Kaynaklar
            sources_path = self.config_dir / "sources.yaml"
            if sources_path.exists():
                with open(sources_path, 'r', encoding='utf-8') as f:
                    self._sources = yaml.safe_load(f)
            
            # Anahtar kelimeler
            keywords_path = self.config_dir / "keywords.yaml"
            if keywords_path.exists():
                with open(keywords_path, 'r', encoding='utf-8') as f:
                    self._keywords = yaml.safe_load(f)
                    
        except Exception as e:
            print(f"Konfigürasyon yükleme hatası: {e}")
    
    @property #bir sınıf içindeki bir metodu, bir özellik (property) gibi davranacak şekilde tanımlar.  Böylece çağırırken parantez koymana da gerek kalmaz.
    def settings(self) -> Dict[str, Any]:
        return self._settings or {}
    
    @property
    def sources(self) -> Dict[str, Any]:
        return self._sources or {}
    
    @property
    def keywords(self) -> Dict[str, Any]:
        """Anahtar kelimeler"""
        return self._keywords or {}
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        keys = key.split('.')
        value = self.settings
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def get_source(self, domain: str, source_type: str = None) -> Dict[str, Any]:
        """Belirli bir domain için kaynakları al"""
        domain_sources = self.sources.get(domain, {})
        
        if source_type:
            return domain_sources.get(source_type, [])
        
        return domain_sources
    
    def get_keywords(self, domain: str, keyword_type: str = None) -> list:
        """Belirli bir domain için anahtar kelimeleri al"""
        domain_keywords = self.keywords.get(domain, {})
        
        if keyword_type:
            return domain_keywords.get(keyword_type, [])
        
        return domain_keywords
    
    def get_groq_api_key(self) -> Optional[str]:
        """Groq API anahtarını al"""
        return os.getenv('GROQ_API_KEY')
    
    def get_youtube_api_key(self) -> Optional[str]:
        """YouTube API anahtarını al"""
        return os.getenv('YOUTUBE_API_KEY')
    
    def get_google_search_api_key(self) -> Optional[str]:
        """Google Search API anahtarını al"""
        return os.getenv('GOOGLE_SEARCH_API_KEY')
    
    def get_google_search_engine_id(self) -> Optional[str]:
        """Google Custom Search Engine ID'sini al"""
        return os.getenv('GOOGLE_SEARCH_ENGINE_ID')
    

    
    #def get_openai_api_key(self) -> Optional[str]:
    #    """OpenAI API anahtarını al"""
    #    return os.getenv('OPENAI_API_KEY')
    
    def validate_config(self) -> bool:
        """Konfigürasyon geçerliliğini kontrol et"""
        required_keys = [
            'system.name',
            'system.version',
            'llm.provider',
            'llm.model'
        ]
        
        for key in required_keys:
            if not self.get_setting(key):
                print(f"Eksik konfigürasyon: {key}")
                return False
        
        return True
    
    def reload(self):
        """Konfigürasyonu yeniden yükle"""
        self._load_configs() 