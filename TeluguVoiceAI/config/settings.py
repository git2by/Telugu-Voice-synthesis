import os
from pathlib import Path

# Application configuration
APP_CONFIG = {
    'name': 'Telugu AI Voice Synthesis',
    'version': '1.0.0',
    'description': 'Navarasa-based Telugu TTS for YouTube creators'
}

# Paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / 'data'
MODELS_DIR = BASE_DIR / 'models'
AUDIO_DIR = BASE_DIR / 'audio'
CACHE_DIR = BASE_DIR / '.cache'

# Create directories if they don't exist
for directory in [DATA_DIR, MODELS_DIR, AUDIO_DIR, CACHE_DIR]:
    directory.mkdir(exist_ok=True)

# Audio settings
AUDIO_CONFIG = {
    'sample_rate': 22050,
    'channels': 1,
    'bit_depth': 16,
    'max_duration': 300,  # 5 minutes max
    'supported_formats': ['.wav', '.mp3', '.m4a', '.flac']
}

# TTS settings
TTS_CONFIG = {
    'max_text_length': 1000,
    'default_language': 'te',  # Telugu
    'voice_models': [
        'tts_models/te/mai/tacotron2-DDC',
        'tts_models/multilingual/multi-dataset/your_tts'
    ]
}

# YouTube extraction settings
YOUTUBE_CONFIG = {
    'audio_format': 'wav',
    'quality': 'bestaudio',
    'max_duration': 600,  # 10 minutes max
    'extract_segments': True
}

# HuggingFace settings
HF_CONFIG = {
    'telugu_dataset': 'Telugu-LLM-Labs/telugu_all_books',
    'cache_dir': str(CACHE_DIR / 'huggingface'),
    'token': os.getenv('HF_TOKEN', None)
}

# Model training settings
TRAINING_CONFIG = {
    'batch_size': 32,
    'epochs': 100,
    'learning_rate': 0.001,
    'validation_split': 0.1,
    'early_stopping_patience': 10
}
