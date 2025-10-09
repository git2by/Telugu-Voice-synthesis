import yt_dlp
import os
import tempfile
import streamlit as st
from pathlib import Path
from config.settings import YOUTUBE_CONFIG
import re
from urllib.parse import urlparse, parse_qs

class YouTubeAudioExtractor:
    def __init__(self):
        self.audio_format = YOUTUBE_CONFIG['audio_format']
        self.quality = YOUTUBE_CONFIG['quality']
        self.max_duration = YOUTUBE_CONFIG['max_duration']
    
    def extract_video_id(self, url):
        """Extract YouTube video ID from URL"""
        try:
            # Handle different YouTube URL formats
            if 'youtube.com' in url:
                if 'watch?v=' in url:
                    return parse_qs(urlparse(url).query)['v'][0]
                elif '/embed/' in url:
                    return url.split('/embed/')[1].split('?')[0]
            elif 'youtu.be' in url:
                return url.split('youtu.be/')[1].split('?')[0]
            return None
        except:
            return None
    
    def get_video_info(self, url):
        """Get video information without downloading"""
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                return {
                    'title': info.get('title', 'Unknown'),
                    'uploader': info.get('uploader', 'Unknown'),
                    'duration': info.get('duration', 0),
                    'view_count': info.get('view_count', 0),
                    'upload_date': info.get('upload_date', 'Unknown'),
                    'description': info.get('description', '')[:500] + '...' if info.get('description') else '',
                    'thumbnail': info.get('thumbnail', '')
                }
        except Exception as e:
            st.error(f"Error getting video info: {str(e)}")
            return None
    
    def extract_audio(self, url, output_dir=None, start_time=None, end_time=None):
        """Extract audio from YouTube video"""
        try:
            if not output_dir:
                output_dir = tempfile.mkdtemp()
            
            # Configure yt-dlp options
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': os.path.join(output_dir, '%(title)s.%(ext)s'),
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': self.audio_format,
                    'preferredquality': '192',
                }],
                'quiet': True,
                'no_warnings': True,
            }
            
            # Add time range if specified
            if start_time and end_time:
                ydl_opts['postprocessor_args'] = [
                    '-ss', str(start_time),
                    '-to', str(end_time)
                ]
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Get video info first
                info = ydl.extract_info(url, download=False)
                
                # Check duration
                if info.get('duration', 0) > self.max_duration:
                    st.warning(f"Video duration ({info['duration']}s) exceeds maximum ({self.max_duration}s)")
                    return None, None
                
                # Download audio
                ydl.download([url])
                
                # Find the downloaded file
                for file in os.listdir(output_dir):
                    if file.endswith(f'.{self.audio_format}'):
                        return os.path.join(output_dir, file), info
                
                return None, info
                
        except Exception as e:
            st.error(f"Error extracting audio: {str(e)}")
            return None, None
    
    def extract_channel_info(self, channel_url):
        """Extract information about a YouTube channel"""
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': True,
                'playlist_items': '1-10',  # Get first 10 videos
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(channel_url, download=False)
                
                videos = []
                for entry in info.get('entries', [])[:10]:
                    if entry:
                        videos.append({
                            'id': entry.get('id'),
                            'title': entry.get('title'),
                            'url': f"https://youtube.com/watch?v={entry.get('id')}"
                        })
                
                return {
                    'channel_name': info.get('uploader', 'Unknown'),
                    'channel_id': info.get('channel_id', ''),
                    'videos': videos,
                    'total_videos': len(videos)
                }
                
        except Exception as e:
            st.error(f"Error getting channel info: {str(e)}")
            return None
    
    def analyze_narration_style(self, audio_path):
        """Analyze narration style from extracted audio"""
        try:
            from utils.audio_processor import AudioProcessor
            
            processor = AudioProcessor()
            audio, sr = processor.load_audio(audio_path)
            
            if audio is None:
                return None
            
            # Analyze emotion features
            emotion_features = processor.analyze_emotion_features(audio, sr)
            
            # Determine narration characteristics
            analysis = {
                'speaking_rate': 'normal',
                'pitch_range': 'medium',
                'energy_level': 'medium',
                'emotional_intensity': 'moderate'
            }
            
            # Classify based on features
            if emotion_features.get('tempo', 120) > 140:
                analysis['speaking_rate'] = 'fast'
            elif emotion_features.get('tempo', 120) < 100:
                analysis['speaking_rate'] = 'slow'
            
            if emotion_features.get('pitch_range', 50) > 80:
                analysis['pitch_range'] = 'wide'
            elif emotion_features.get('pitch_range', 50) < 30:
                analysis['pitch_range'] = 'narrow'
            
            if emotion_features.get('energy_mean', 0.1) > 0.15:
                analysis['energy_level'] = 'high'
            elif emotion_features.get('energy_mean', 0.1) < 0.05:
                analysis['energy_level'] = 'low'
            
            return analysis
            
        except Exception as e:
            st.error(f"Error analyzing narration style: {str(e)}")
            return None
    
    def extract_segments(self, audio_path, segment_duration=30):
        """Extract segments from audio for training data"""
        try:
            import librosa
            import soundfile as sf
            
            audio, sr = librosa.load(audio_path, sr=22050)
            duration = len(audio) / sr
            
            segments = []
            segment_length = segment_duration * sr
            
            for i in range(0, len(audio), segment_length):
                segment = audio[i:i + segment_length]
                if len(segment) >= segment_length * 0.8:  # At least 80% of desired length
                    # Create temporary file for segment
                    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
                        sf.write(tmp.name, segment, sr)
                        segments.append({
                            'path': tmp.name,
                            'start_time': i / sr,
                            'duration': len(segment) / sr
                        })
            
            return segments
            
        except Exception as e:
            st.error(f"Error extracting segments: {str(e)}")
            return []

def validate_youtube_url(url):
    """Validate YouTube URL format"""
    youtube_patterns = [
        r'https?://(?:www\.)?youtube\.com/watch\?v=[\w-]+',
        r'https?://(?:www\.)?youtube\.com/embed/[\w-]+',
        r'https?://youtu\.be/[\w-]+',
        r'https?://(?:www\.)?youtube\.com/channel/[\w-]+',
        r'https?://(?:www\.)?youtube\.com/@[\w-]+'
    ]
    
    return any(re.match(pattern, url) for pattern in youtube_patterns)
