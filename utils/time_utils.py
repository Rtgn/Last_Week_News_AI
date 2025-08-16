import re
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from dateutil import parser
import pytz

class TimeUtils:
    """Zaman yönetimi araçları"""
    
    def __init__(self, timezone: str = "Europe/Istanbul"):
        self.timezone = pytz.timezone(timezone)
        self.now = datetime.now(self.timezone)
    
    def get_recent_date_range(self, days: int = 7) -> tuple:
        """Son N günün tarih aralığını döndür"""
        end_date = self.now
        start_date = end_date - timedelta(days=days)
        return start_date, end_date
    
    def is_within_days(self, date: datetime, days: int = 7) -> bool:
        """Tarih son N gün içinde mi kontrol et"""
        if not date:
            return False
        
        # Tarihi timezone'a çevir
        if date.tzinfo is None:
            date = pytz.utc.localize(date)
        
        cutoff_date = self.now - timedelta(days=days)
        return date >= cutoff_date
    
    def parse_date_from_text(self, text: str) -> Optional[datetime]:
        """Metinden tarih çıkar"""
        if not text:
            return None
        
        # Yaygın tarih formatları
        date_patterns = [
            r'\d{1,2}/\d{1,2}/\d{4}',  # DD/MM/YYYY
            r'\d{4}-\d{2}-\d{2}',      # YYYY-MM-DD
            r'\d{1,2}\s+\w+\s+\d{4}',  # DD Month YYYY
            r'\w+\s+\d{1,2},\s+\d{4}', # Month DD, YYYY
            r'\d{1,2}\.\d{1,2}\.\d{4}', # DD.MM.YYYY
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    date_str = match.group()
                    return parser.parse(date_str)
                except:
                    continue
        
        # Relative date patterns
        relative_patterns = {
            r'bugün|today': 0,
            r'dün|yesterday': 1,
            r'2\s*gün\s*önce|2\s*days\s*ago': 2,
            r'3\s*gün\s*önce|3\s*days\s*ago': 3,
            r'bu\s*hafta|this\s*week': 7,
            r'geçen\s*hafta|last\s*week': 14,
        }
        
        for pattern, days in relative_patterns.items():
            if re.search(pattern, text, re.IGNORECASE):
                return self.now - timedelta(days=days)
        
        return None
    
    def extract_time_keywords(self, text: str) -> List[str]:
        """Metinden zaman anahtar kelimelerini çıkar"""
        time_keywords = [
            'bugün', 'dün', 'yarın', 'bu hafta', 'geçen hafta',
            'son günler', 'yeni', 'güncel', 'az önce', 'şimdi',
            'today', 'yesterday', 'tomorrow', 'this week', 'last week',
            'recent', 'new', 'latest', 'just now', 'now'
        ]
        
        found_keywords = []
        for keyword in time_keywords:
            if keyword.lower() in text.lower():
                found_keywords.append(keyword)
        
        return found_keywords
    
    def format_date_for_display(self, date: datetime) -> str:
        """Tarihi görüntüleme için formatla"""
        if not date:
            return "Bilinmiyor"
        
        # Türkçe ay isimleri
        months_tr = {
            1: 'Ocak', 2: 'Şubat', 3: 'Mart', 4: 'Nisan',
            5: 'Mayıs', 6: 'Haziran', 7: 'Temmuz', 8: 'Ağustos',
            9: 'Eylül', 10: 'Ekim', 11: 'Kasım', 12: 'Aralık'
        }
        
        if date.tzinfo is None:
            date = pytz.utc.localize(date)
        
        # Timezone'a çevir
        date = date.astimezone(self.timezone)
        
        return f"{date.day} {months_tr[date.month]} {date.year}"
    
    def get_time_ago(self, date: datetime) -> str:
        """Tarihten bu yana geçen süreyi hesapla"""
        if not date:
            return "Bilinmiyor"
        
        if date.tzinfo is None:
            date = pytz.utc.localize(date)
        
        diff = self.now - date
        
        if diff.days > 0:
            if diff.days == 1:
                return "1 gün önce"
            elif diff.days < 7:
                return f"{diff.days} gün önce"
            elif diff.days < 30:
                weeks = diff.days // 7
                return f"{weeks} hafta önce"
            else:
                months = diff.days // 30
                return f"{months} ay önce"
        else:
            hours = diff.seconds // 3600
            if hours > 0:
                return f"{hours} saat önce"
            else:
                minutes = diff.seconds // 60
                return f"{minutes} dakika önce"
    
    def is_recent_content(self, text: str, max_days: int = 7) -> bool:
        """İçeriğin son N gün içinde olup olmadığını kontrol et"""
        # Zaman anahtar kelimelerini kontrol et
        time_keywords = self.extract_time_keywords(text)
        if time_keywords:
            return True
        
        # Tarih çıkarmayı dene
        date = self.parse_date_from_text(text)
        if date:
            return self.is_within_days(date, max_days)
        
        return False
    
    def get_week_range(self, date: datetime = None) -> tuple:
        """Belirli bir tarihin hafta aralığını döndür"""
        if not date:
            date = self.now
        
        if date.tzinfo is None:
            date = pytz.utc.localize(date)
        
        # Haftanın başlangıcı (Pazartesi)
        start_of_week = date - timedelta(days=date.weekday())
        start_of_week = start_of_week.replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Haftanın sonu (Pazar)
        end_of_week = start_of_week + timedelta(days=6, hours=23, minutes=59, seconds=59)
        
        return start_of_week, end_of_week
    
    def format_timestamp(self, date: datetime) -> str:
        """Tarihi timestamp formatında döndür"""
        if not date:
            return ""
        
        if date.tzinfo is None:
            date = pytz.utc.localize(date)
        
        return date.isoformat() 