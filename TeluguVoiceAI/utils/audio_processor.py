import numpy as np
import soundfile as sf
import tempfile
import os
from pathlib import Path
import streamlit as st
from config.settings import AUDIO_CONFIG

# Try to import librosa, but make it optional
try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    st.warning("⚠️ librosa not available. Audio analysis features will be limited.")

# Try to import pydub
try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False
    st.warning("⚠️ pydub not available. Audio format conversion will be limited.")

class AudioProcessor:
    def __init__(self):
        self.sample_rate = AUDIO_CONFIG['sample_rate']
        self.channels = AUDIO_CONFIG['channels']
        self.supported_formats = AUDIO_CONFIG['supported_formats']
    
    def load_audio(self, file_path):
        """Load audio file and convert to standard format"""
        try:
            if LIBROSA_AVAILABLE:
                # Load using librosa for consistency
                audio, sr = librosa.load(file_path, sr=self.sample_rate, mono=True)
                return audio, sr
            else:
                # Fallback to soundfile
                audio, sr = sf.read(file_path)
                # Convert to mono if needed
                if len(audio.shape) > 1:
                    audio = np.mean(audio, axis=1)
                # Resample if needed (basic implementation)
                if sr != self.sample_rate:
                    # Simple resampling - in production, use a proper resampler
                    ratio = self.sample_rate / sr
                    new_length = int(len(audio) * ratio)
                    audio = np.interp(np.linspace(0, len(audio)-1, new_length), np.arange(len(audio)), audio)
                    sr = self.sample_rate
                return audio, sr
        except Exception as e:
            st.error(f"Error loading audio file: {str(e)}")
            return None, None
    
    def preprocess_audio(self, audio, sr):
        """Preprocess audio for TTS training"""
        try:
            if LIBROSA_AVAILABLE:
                # Normalize audio
                audio = librosa.util.normalize(audio)

                # Remove silence
                audio, _ = librosa.effects.trim(audio, top_db=20)

                # Apply noise reduction (simple)
                audio = librosa.effects.preemphasis(audio)
            else:
                # Basic preprocessing without librosa
                # Normalize audio
                if np.max(np.abs(audio)) > 0:
                    audio = audio / np.max(np.abs(audio))

                # Simple silence removal (basic threshold)
                threshold = 0.01
                mask = np.abs(audio) > threshold
                if np.any(mask):
                    start = np.argmax(mask)
                    end = len(mask) - np.argmax(mask[::-1])
                    audio = audio[start:end]

                # Simple preemphasis (basic high-pass filter)
                alpha = 0.97
                audio = np.append(audio[0], audio[1:] - alpha * audio[:-1])

            return audio
        except Exception as e:
            st.error(f"Error preprocessing audio: {str(e)}")
            return None
    
    def extract_features(self, audio, sr):
        """Extract audio features for analysis"""
        try:
            features = {}

            # Basic features
            features['duration'] = len(audio) / sr

            if LIBROSA_AVAILABLE:
                features['rms'] = librosa.feature.rms(y=audio)[0]
                features['spectral_centroid'] = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
                features['zero_crossing_rate'] = librosa.feature.zero_crossing_rate(audio)[0]

                # MFCC features
                features['mfcc'] = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=13)

                # Pitch features
                pitches, magnitudes = librosa.piptrack(y=audio, sr=sr)
                features['pitch_mean'] = np.mean(pitches[pitches > 0])
            else:
                # Basic feature extraction without librosa
                # RMS energy
                features['rms'] = np.sqrt(np.mean(audio**2))

                # Zero crossing rate (simplified)
                zero_crossings = np.sum(np.abs(np.diff(np.sign(audio)))) / (2 * len(audio))
                features['zero_crossing_rate'] = zero_crossings

                # Spectral centroid (very basic approximation)
                # This is a simplified version - real spectral centroid needs FFT
                features['spectral_centroid'] = np.mean(np.abs(audio)) * 1000  # Rough approximation

                # Basic pitch estimation (autocorrelation method - simplified)
                def estimate_pitch(signal, sample_rate):
                    # Simple autocorrelation pitch estimation
                    corr = np.correlate(signal, signal, mode='full')
                    corr = corr[len(corr)//2:]

                    # Find peaks in autocorrelation
                    peaks = []
                    for i in range(1, len(corr)-1):
                        if corr[i] > corr[i-1] and corr[i] > corr[i+1] and corr[i] > 0.1 * np.max(corr):
                            peaks.append(i)

                    if peaks:
                        # Convert to frequency
                        period = peaks[0]  # Take first peak
                        if period > 0:
                            return sample_rate / period
                    return 0

                features['pitch_mean'] = estimate_pitch(audio, sr)

                # MFCC placeholder (would need proper implementation)
                features['mfcc'] = np.zeros((13, 10))  # Placeholder

            return features
        except Exception as e:
            st.error(f"Error extracting features: {str(e)}")
            return None
    
    def save_audio(self, audio, sr, output_path, format='wav'):
        """Save audio to file"""
        try:
            sf.write(output_path, audio, sr, format=format)
            return True
        except Exception as e:
            st.error(f"Error saving audio: {str(e)}")
            return False
    
    def convert_format(self, input_path, output_path, target_format='wav'):
        """Convert audio format"""
        try:
            if PYDUB_AVAILABLE:
                audio = AudioSegment.from_file(input_path)
                audio = audio.set_frame_rate(self.sample_rate)
                audio = audio.set_channels(self.channels)
                audio.export(output_path, format=target_format)
            else:
                # Basic conversion using soundfile (limited formats)
                if target_format.lower() == 'wav':
                    audio, sr = sf.read(input_path)
                    sf.write(output_path, audio, sr)
                else:
                    st.warning(f"Format conversion to {target_format} not supported without pydub")
                    return False
            return True
        except Exception as e:
            st.error(f"Error converting audio format: {str(e)}")
            return False
    
    def create_waveform_data(self, audio, sr):
        """Create data for waveform visualization"""
        try:
            time = np.linspace(0, len(audio) / sr, len(audio))
            return time, audio
        except Exception as e:
            st.error(f"Error creating waveform data: {str(e)}")
            return None, None
    
    def analyze_emotion_features(self, audio, sr):
        """Analyze audio features that might indicate emotion"""
        try:
            features = {}

            if LIBROSA_AVAILABLE:
                # Pitch analysis
                pitches, magnitudes = librosa.piptrack(y=audio, sr=sr)
                pitch_values = pitches[pitches > 0]
                if len(pitch_values) > 0:
                    features['pitch_mean'] = np.mean(pitch_values)
                    features['pitch_std'] = np.std(pitch_values)
                    features['pitch_range'] = np.max(pitch_values) - np.min(pitch_values)

                # Energy analysis
                rms = librosa.feature.rms(y=audio)[0]
                features['energy_mean'] = np.mean(rms)
                features['energy_std'] = np.std(rms)

                # Spectral features
                spectral_centroids = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
                features['spectral_centroid_mean'] = np.mean(spectral_centroids)

                # Tempo
                tempo, _ = librosa.beat.beat_track(y=audio, sr=sr)
                features['tempo'] = tempo
            else:
                # Basic emotion feature analysis without librosa
                # Pitch estimation (simplified autocorrelation)
                def estimate_pitch(signal, sample_rate):
                    corr = np.correlate(signal, signal, mode='full')
                    corr = corr[len(corr)//2:]
                    peaks = []
                    for i in range(1, min(len(corr)-1, 1000)):  # Limit search
                        if corr[i] > corr[i-1] and corr[i] > corr[i+1] and corr[i] > 0.1 * np.max(corr):
                            peaks.append(i)
                    if peaks:
                        period = peaks[0]
                        return sample_rate / period if period > 0 else 0
                    return 0

                pitch = estimate_pitch(audio, sr)
                features['pitch_mean'] = pitch
                features['pitch_std'] = pitch * 0.1  # Rough estimate
                features['pitch_range'] = pitch * 0.2  # Rough estimate

                # Energy analysis
                rms = np.sqrt(np.mean(audio**2))
                features['energy_mean'] = rms
                features['energy_std'] = np.std(audio)

                # Spectral centroid approximation
                features['spectral_centroid_mean'] = np.mean(np.abs(audio)) * 1000

                # Tempo estimation (very basic)
                # Count zero crossings as rough tempo indicator
                zero_crossings = np.sum(np.abs(np.diff(np.sign(audio))))
                features['tempo'] = zero_crossings / (len(audio) / sr) * 60  # Convert to BPM

            return features
        except Exception as e:
            st.error(f"Error analyzing emotion features: {str(e)}")
            return {}
    
    def validate_audio_file(self, file):
        """Validate uploaded audio file"""
        if file is None:
            return False, "No file uploaded"
        
        file_extension = Path(file.name).suffix.lower()
        if file_extension not in self.supported_formats:
            return False, f"Unsupported format. Supported: {', '.join(self.supported_formats)}"
        
        if file.size > 50 * 1024 * 1024:  # 50MB limit
            return False, "File size too large (max 50MB)"
        
        return True, "Valid file"
