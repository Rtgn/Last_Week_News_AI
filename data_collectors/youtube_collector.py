import json
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import re

from .base_collector import BaseCollector
from utils import Source, Article, ContentType

class YouTubeCollector(BaseCollector):
    """YouTube veri toplama için özelleştirilmiş collector"""
    
    def __init__(self, config, logger, domain):
        super().__init__(config, logger, domain)
        self.api_key = config.get_youtube_api_key()
        self.max_videos = 10  # Her kanaldan maksimum video sayısı
        self.min_title_length = 5
        self.min_content_length = 50
    
    async def collect_from_source(self, source: Source) -> List[Article]:
        """YouTube kanalından video topla"""
        if source.type.value != 'youtube':
            return []
        
        self.logger.info(f"Collecting YouTube videos from: {source.name}")
        
        try:
            # API key kontrolü
            if not self.api_key:
                self.logger.warning(f"YouTube API key not configured for {source.name}")
                # API key yoksa web scraping ile dene
                return await self._collect_without_api(source)
            
            # Kanal ID'sini çıkar
            channel_id = self._extract_channel_id(source.url)
            if not channel_id:
                self.logger.error(f"Could not extract channel ID from: {source.url}")
                return []
            
            # Kanalın son videolarını al
            videos = await self._get_channel_videos(channel_id)
            if not videos:
                self.logger.warning(f"No videos found for {source.name}, trying web scraping")
                return await self._collect_without_api(source)
            
            # Videoları makaleye çevir
            articles = []
            for video in videos[:self.max_videos]:
                try:
                    article = self._create_article_from_video(video, source)
                    if article:
                        articles.append(article)
                except Exception as e:
                    self.logger.error(f"Error processing video: {e}")
                    continue
            
            # Filtreleme
            articles = self._filter_recent_content(articles)
            articles = self._filter_by_keywords(articles)
            
            self.logger.info(f"Collected {len(articles)} videos from YouTube {source.name}")
            return articles
            
        except Exception as e:
            self.logger.error(f"Error collecting YouTube from {source.name}: {e}")
            # Hata durumunda web scraping dene
            return await self._collect_without_api(source)
    
    def _extract_channel_id(self, url: str) -> Optional[str]:
        """URL'den kanal ID'sini çıkar"""
        # YouTube kanal URL pattern'leri
        patterns = [
            r'youtube\.com/channel/([a-zA-Z0-9_-]+)',
            r'youtube\.com/c/([a-zA-Z0-9_-]+)',
            r'youtube\.com/user/([a-zA-Z0-9_-]+)',
            r'youtube\.com/@([a-zA-Z0-9_-]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None
    
    async def _get_channel_videos(self, channel_id: str) -> List[Dict[str, Any]]:
        """Kanalın son videolarını al"""
        if not self.api_key:
            self.logger.warning("YouTube API key not configured")
            return []
        
        try:
            # Önce kanalın upload playlist ID'sini al
            playlist_id = await self._get_upload_playlist_id(channel_id)
            if not playlist_id:
                return []
            
            # Playlist'ten videoları al
            videos = await self._get_playlist_videos(playlist_id)
            return videos
            
        except Exception as e:
            self.logger.error(f"Error getting channel videos: {e}")
            return []
    
    async def _get_upload_playlist_id(self, channel_id: str) -> Optional[str]:
        """Kanalın upload playlist ID'sini al"""
        url = f"https://www.googleapis.com/youtube/v3/channels"
        params = {
            'key': self.api_key,
            'id': channel_id,
            'part': 'contentDetails'
        }
        
        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('items'):
                        return data['items'][0]['contentDetails']['relatedPlaylists']['uploads']
                else:
                    self.logger.error(f"YouTube API error: {response.status}")
        except Exception as e:
            self.logger.error(f"Error getting upload playlist: {e}")
        
        return None
    
    async def _get_playlist_videos(self, playlist_id: str) -> List[Dict[str, Any]]:
        """Playlist'ten videoları al"""
        url = f"https://www.googleapis.com/youtube/v3/playlistItems"
        params = {
            'key': self.api_key,
            'playlistId': playlist_id,
            'part': 'snippet,contentDetails',
            'maxResults': self.max_videos,
            'order': 'date'
        }
        
        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('items', [])
                else:
                    self.logger.error(f"YouTube API error: {response.status}")
        except Exception as e:
            self.logger.error(f"Error getting playlist videos: {e}")
        
        return []
    
    def _create_article_from_video(self, video_data: Dict[str, Any], source: Source) -> Optional[Article]:
        """Video verisinden makale oluştur"""
        try:
            snippet = video_data.get('snippet', {})
            content_details = video_data.get('contentDetails', {})
            
            # Temel bilgileri al
            title = snippet.get('title', '')
            description = snippet.get('description', '')
            video_id = content_details.get('videoId', '')
            published_date = self._parse_youtube_date(snippet.get('publishedAt'))
            channel_title = snippet.get('channelTitle', '')
            
            # Video URL'si oluştur
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            
            # İçerik oluştur (başlık + açıklama)
            content = f"{title}\n\n{description}"
            
            # Geçerlilik kontrolü
            if not self._is_valid_video(title, description):
                return None
            
            # Makale oluştur
            article = self._create_article(
                title=title,
                content=content,
                url=video_url,
                source=source,
                published_date=published_date,
                author=channel_title
            )
            
            # Video metadata'sını ekle
            article.content_type = ContentType.VIDEO
            article.metadata.update({
                'video_id': video_id,
                'channel_title': channel_title,
                'duration': content_details.get('duration'),
                'view_count': snippet.get('statistics', {}).get('viewCount'),
                'like_count': snippet.get('statistics', {}).get('likeCount'),
                'comment_count': snippet.get('statistics', {}).get('commentCount'),
                'tags': snippet.get('tags', []),
                'category_id': snippet.get('categoryId'),
                'thumbnails': snippet.get('thumbnails', {})
            })
            
            return article
            
        except Exception as e:
            self.logger.error(f"Error creating article from video: {e}")
            return None
    
    def _parse_youtube_date(self, date_str: str) -> Optional[datetime]:
        """YouTube tarih formatını parse et"""
        if not date_str:
            return None
        
        try:
            # YouTube ISO 8601 formatı: 2023-12-19T15:30:00Z
            return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        except:
            return None
    
    def _is_valid_video(self, title: str, description: str) -> bool:
        """Video geçerli mi kontrol et"""
        # Başlık kontrolü
        if not title or len(title.strip()) < self.min_title_length:
            return False
        
        # İçerik kontrolü
        content = title + ' ' + description
        if len(content.strip()) < self.min_content_length:
            return False
        
        # Spam/ads kontrolü
        spam_indicators = [
            'click here', 'subscribe now', 'buy now', 'limited time',
            'special offer', 'discount', 'sale', 'free trial',
            'sponsored', 'advertisement', 'promoted', 'ad'
        ]
        
        content_lower = content.lower()
        if any(indicator in content_lower for indicator in spam_indicators):
            return False
        
        # Çok kısa videoları filtrele (muhtemelen spam)
        if 'duration' in content_lower and any(word in content_lower for word in ['1 min', '30 sec', 'short']):
            return False
        
        return True
    
    def _extract_video_metadata(self, video_data: Dict[str, Any]) -> Dict[str, Any]:
        """Video'dan metadata çıkar"""
        snippet = video_data.get('snippet', {})
        statistics = snippet.get('statistics', {})
        
        return {
            'view_count': int(statistics.get('viewCount', 0)),
            'like_count': int(statistics.get('likeCount', 0)),
            'comment_count': int(statistics.get('commentCount', 0)),
            'tags': snippet.get('tags', []),
            'category_id': snippet.get('categoryId'),
            'thumbnails': snippet.get('thumbnails', {}),
            'default_language': snippet.get('defaultLanguage'),
            'default_audio_language': snippet.get('defaultAudioLanguage'),
            'live_broadcast_content': snippet.get('liveBroadcastContent'),
            'made_for_kids': snippet.get('madeForKids', False)
        }
    
    async def _get_video_statistics(self, video_id: str) -> Dict[str, Any]:
        """Video istatistiklerini al"""
        if not self.api_key:
            return {}
        
        url = f"https://www.googleapis.com/youtube/v3/videos"
        params = {
            'key': self.api_key,
            'id': video_id,
            'part': 'statistics'
        }
        
        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get('items'):
                        return data['items'][0].get('statistics', {})
        except Exception as e:
            self.logger.error(f"Error getting video statistics: {e}")
        
        return {} 