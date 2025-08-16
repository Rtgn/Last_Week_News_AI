"""
Dosya İşlemleri Araçları
"""

import json
import os
import pickle
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime
import yaml

class FileUtils:
    """Dosya işlemleri araçları"""
    
    def __init__(self, base_dir: str = "data"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(exist_ok=True)
        
        # Alt dizinleri oluştur
        (self.base_dir / "raw").mkdir(exist_ok=True)
        (self.base_dir / "processed").mkdir(exist_ok=True)
        (self.base_dir / "output").mkdir(exist_ok=True)
    
    def save_json(self, data: Any, filename: str, subdir: str = "raw") -> str:
        """Veriyi JSON formatında kaydet"""
        file_path = self.base_dir / subdir / filename
        
        # Dizin yoksa oluştur
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        
        return str(file_path)
    
    def load_json(self, filename: str, subdir: str = "raw") -> Any:
        """JSON dosyasını yükle"""
        file_path = self.base_dir / subdir / filename
        
        if not file_path.exists():
            return None
        
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def save_yaml(self, data: Any, filename: str, subdir: str = "raw") -> str:
        """Veriyi YAML formatında kaydet"""
        file_path = self.base_dir / subdir / filename
        
        # Dizin yoksa oluştur
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True)
        
        return str(file_path)
    
    def load_yaml(self, filename: str, subdir: str = "raw") -> Any:
        """YAML dosyasını yükle"""
        file_path = self.base_dir / subdir / filename
        
        if not file_path.exists():
            return None
        
        with open(file_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def save_pickle(self, data: Any, filename: str, subdir: str = "raw") -> str:
        """Veriyi pickle formatında kaydet"""
        file_path = self.base_dir / subdir / filename
        
        # Dizin yoksa oluştur
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, 'wb') as f:
            pickle.dump(data, f)
        
        return str(file_path)
    
    def load_pickle(self, filename: str, subdir: str = "raw") -> Any:
        """Pickle dosyasını yükle"""
        file_path = self.base_dir / subdir / filename
        
        if not file_path.exists():
            return None
        
        with open(file_path, 'rb') as f:
            return pickle.load(f)
    
    def save_text(self, text: str, filename: str, subdir: str = "output") -> str:
        """Metni dosyaya kaydet"""
        file_path = self.base_dir / subdir / filename
        
        # Dizin yoksa oluştur
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(text)
        
        return str(file_path)
    
    def load_text(self, filename: str, subdir: str = "output") -> str:
        """Metin dosyasını yükle"""
        file_path = self.base_dir / subdir / filename
        
        if not file_path.exists():
            return ""
        
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    
    def save_markdown(self, content: str, filename: str, subdir: str = "output") -> str:
        """Markdown içeriğini kaydet"""
        if not filename.endswith('.md'):
            filename += '.md'
        
        return self.save_text(content, filename, subdir)
    
    def save_html(self, content: str, filename: str, subdir: str = "output") -> str:
        """HTML içeriğini kaydet"""
        if not filename.endswith('.html'):
            filename += '.html'
        
        return self.save_text(content, filename, subdir)
    
    def get_timestamped_filename(self, prefix: str, extension: str = "json") -> str:
        """Zaman damgalı dosya adı oluştur"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{prefix}_{timestamp}.{extension}"
    
    def list_files(self, subdir: str = "raw", pattern: str = "*") -> List[str]:
        """Belirli dizindeki dosyaları listele"""
        dir_path = self.base_dir / subdir
        
        if not dir_path.exists():
            return []
        
        files = []
        for file_path in dir_path.glob(pattern):
            if file_path.is_file():
                files.append(file_path.name)
        
        return sorted(files)
    
    def file_exists(self, filename: str, subdir: str = "raw") -> bool:
        """Dosyanın var olup olmadığını kontrol et"""
        file_path = self.base_dir / subdir / filename
        return file_path.exists()
    
    def delete_file(self, filename: str, subdir: str = "raw") -> bool:
        """Dosyayı sil"""
        file_path = self.base_dir / subdir / filename
        
        if file_path.exists():
            file_path.unlink()
            return True
        
        return False
    
    def get_file_size(self, filename: str, subdir: str = "raw") -> int:
        """Dosya boyutunu al"""
        file_path = self.base_dir / subdir / filename
        
        if file_path.exists():
            return file_path.stat().st_size
        
        return 0
    
    def backup_file(self, filename: str, subdir: str = "raw") -> str:
        """Dosyayı yedekle"""
        source_path = self.base_dir / subdir / filename
        
        if not source_path.exists():
            return ""
        
        # Yedek dosya adı oluştur
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{filename}.backup_{timestamp}"
        backup_path = self.base_dir / subdir / backup_name
        
        # Dosyayı kopyala
        import shutil
        shutil.copy2(source_path, backup_path)
        
        return str(backup_path)
    
    def cleanup_old_files(self, subdir: str = "raw", days: int = 30) -> int:
        """Eski dosyaları temizle"""
        dir_path = self.base_dir / subdir
        
        if not dir_path.exists():
            return 0
        
        cutoff_time = datetime.now().timestamp() - (days * 24 * 3600)
        deleted_count = 0
        
        for file_path in dir_path.iterdir():
            if file_path.is_file():
                if file_path.stat().st_mtime < cutoff_time:
                    file_path.unlink()
                    deleted_count += 1
        
        return deleted_count
    
    def create_summary_file(self, data: Dict[str, Any], filename: str = None) -> str:
        """Özet dosyası oluştur"""
        if not filename:
            filename = self.get_timestamped_filename("summary", "json")
        
        summary = {
            "generated_at": datetime.now().isoformat(),
            "total_articles": len(data.get("articles", [])),
            "domains": list(data.keys()),
            "statistics": {
                "literature": len(data.get("literature", {}).get("articles", [])),
                "ai": len(data.get("ai", {}).get("articles", [])),
                "technology": len(data.get("technology", {}).get("articles", [])),
                "science": len(data.get("science", {}).get("articles", []))
            }
        }
        
        return self.save_json(summary, filename, "output") 