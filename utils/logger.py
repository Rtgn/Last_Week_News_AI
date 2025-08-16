import os
import sys
from pathlib import Path
from datetime import datetime
from loguru import logger
from typing import Optional

class Logger:
        
    def __init__(self, name: str = "GeçenHaftaAi", log_dir: str = "logs"):
        self.name = name
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        
        # Mevcut loguru logger'ını temizle
        logger.remove()
        
        # Console handler
        logger.add(
            sys.stdout,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
            level="INFO",
            colorize=True
        )
        
        # File handler
        log_file = self.log_dir / f"{name.lower()}_{datetime.now().strftime('%Y%m%d')}.log"
        logger.add(
            log_file,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
            level="DEBUG",
            rotation="10 MB",
            retention="30 days",
            compression="zip"
        )
        
        # Error handler
        error_file = self.log_dir / f"{name.lower()}_errors_{datetime.now().strftime('%Y%m%d')}.log"
        logger.add(
            error_file,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
            level="ERROR",
            rotation="5 MB",
            retention="60 days",
            compression="zip"
        )
    
    def get_logger(self, name: Optional[str] = None) -> logger:
        """Logger instance'ı döndür"""
        if name:
            return logger.bind(name=name)
        return logger.bind(name=self.name)
    
    def info(self, message: str, **kwargs):
        """Info mesajı logla"""
        logger.bind(name=self.name).info(message, **kwargs)
    
    def debug(self, message: str, **kwargs):
        """Debug mesajı logla"""
        logger.bind(name=self.name).debug(message, **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Warning mesajı logla"""
        logger.bind(name=self.name).warning(message, **kwargs)
    
    def error(self, message: str, **kwargs):
        """Error mesajı logla"""
        logger.bind(name=self.name).error(message, **kwargs)
    
    def critical(self, message: str, **kwargs):
        """Critical mesajı logla"""
        logger.bind(name=self.name).critical(message, **kwargs)
    
    def success(self, message: str, **kwargs):
        """Success mesajı logla"""
        logger.bind(name=self.name).success(message, **kwargs)
    
    def exception(self, message: str, **kwargs):
        """Exception mesajı logla"""
        logger.bind(name=self.name).exception(message, **kwargs)
    
    def log_performance(self, operation: str, duration: float, **kwargs):
        """Performans metriklerini logla"""
        logger.bind(name=self.name).info(
            f"Performance: {operation} completed in {duration:.2f}s",
            operation=operation,
            duration=duration,
            **kwargs
        )
    
    def log_data_collection(self, source: str, count: int, **kwargs):
        """Veri toplama metriklerini logla"""
        logger.bind(name=self.name).info(
            f"Data Collection: {count} items collected from {source}",
            source=source,
            count=count,
            **kwargs
        )
    
    def log_validation(self, domain: str, valid_count: int, total_count: int, **kwargs):
        """Doğrulama metriklerini logla"""
        success_rate = (valid_count / total_count * 100) if total_count > 0 else 0
        logger.bind(name=self.name).info(
            f"Validation: {valid_count}/{total_count} ({success_rate:.1f}%) items valid for {domain}",
            domain=domain,
            valid_count=valid_count,
            total_count=total_count,
            success_rate=success_rate,
            **kwargs
        ) 