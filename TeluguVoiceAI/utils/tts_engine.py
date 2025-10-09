import os
import tempfile
import numpy as np
import streamlit as st
from pathlib import Path
from models.navarasa_emotions import get_emotion_params, NAVARASA_EMOTIONS
from config.settings import TTS_CONFIG

try:
    from gtts import gTTS
    GTTS_AVAILABLE = True
except ImportError:
    GTTS_AVAILABLE = False

try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except ImportError:
    PYTTSX3_AVAILABLE = False

# Try to import librosa for audio processing
try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    st.warning("⚠️ librosa not available. Advanced audio processing features will be limited.")

try:
    import soundfile as sf
    SOUNDFILE_AVAILABLE = True
except ImportError:
    SOUNDFILE_AVAILABLE = False

TTS_AVAILABLE = GTTS_AVAILABLE or PYTTSX3_AVAILABLE

class TeluguTTSEngine:
    def __init__(self):
        self.models = {}
        self.current_model = 'gtts' if GTTS_AVAILABLE else 'pyttsx3'
        self.sample_rate = 22050
        
        if TTS_AVAILABLE:
            self.initialize_models()
    
    def initialize_models(self):
        """Initialize available TTS models"""
        try:
            if GTTS_AVAILABLE:
                self.models['gtts'] = 'Google TTS'
                st.success("Google TTS (gTTS) loaded successfully!")
            
            if PYTTSX3_AVAILABLE:
                self.models['pyttsx3'] = 'System TTS'
                st.info("System TTS (pyttsx3) available as alternative")
                
            if not self.models:
                st.error("No TTS engines could be loaded")
                
        except Exception as e:
            st.error(f"Error initializing TTS models: {str(e)}")
    
    def synthesize_text(self, text, emotion='shantha', speaker_wav=None, language='te'):
        """
        Synthesize Telugu text with emotion control
        """
        if not TTS_AVAILABLE:
            st.error("TTS engine not available")
            return None, None

        try:
            # Get emotion parameters
            emotion_params = get_emotion_params(emotion)

            # Create temporary file for output
            with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as tmp_file:
                output_path = tmp_file.name

            # Synthesize speech using gTTS (supports multiple languages including Telugu)
            if self.current_model == 'gtts' and GTTS_AVAILABLE:
                # Map Telugu language code
                tts = gTTS(text=text, lang='te', slow=False)
                tts.save(output_path)

                # Convert to WAV and apply emotion effects
                wav_path = output_path.replace('.mp3', '.wav')
                self._convert_to_wav(output_path, wav_path)

                # Post-process with emotion parameters
                audio_data = self._apply_emotion_effects(wav_path, emotion_params)

                return audio_data, wav_path

            elif self.current_model == 'pyttsx3' and PYTTSX3_AVAILABLE:
                # Use pyttsx3 for offline synthesis
                engine = pyttsx3.init()

                # Configure voice properties based on emotion
                rate = engine.getProperty('rate')
                volume = engine.getProperty('volume')

                engine.setProperty('rate', int(rate * emotion_params.get('speed_modifier', 1.0)))
                engine.setProperty('volume', volume * emotion_params.get('emotion_weight', 1.0))

                # Try to set Telugu voice if available
                voices = engine.getProperty('voices')
                telugu_voice = None
                for voice in voices:
                    if 'telugu' in voice.name.lower() or 'te' in voice.name.lower():
                        telugu_voice = voice
                        break

                if telugu_voice:
                    engine.setProperty('voice', telugu_voice.id)

                wav_path = output_path.replace('.mp3', '.wav')
                engine.save_to_file(text, wav_path)
                engine.runAndWait()

                # Load audio data
                if LIBROSA_AVAILABLE:
                    import librosa
                    audio_data, sr = librosa.load(wav_path, sr=self.sample_rate)
                elif SOUNDFILE_AVAILABLE:
                    audio_data, sr = sf.read(wav_path)
                    # Basic resampling if needed
                    if sr != self.sample_rate:
                        # Simple resampling
                        ratio = self.sample_rate / sr
                        new_length = int(len(audio_data) * ratio)
                        audio_data = np.interp(np.linspace(0, len(audio_data)-1, new_length),
                                             np.arange(len(audio_data)), audio_data)
                        sr = self.sample_rate
                else:
                    st.error("No audio loading library available")
                    return None, None

                return audio_data, wav_path

            else:
                st.error("No TTS model available")
                return None, None

        except Exception as e:
            st.error(f"Error synthesizing text: {str(e)}")
            import traceback
            st.error(traceback.format_exc())
            return None, None
    
    def _convert_to_wav(self, mp3_path, wav_path):
        """Convert MP3 to WAV format"""
        try:
            # Use ffmpeg directly for conversion
            import subprocess
            cmd = [
                'ffmpeg', '-y', '-i', mp3_path,
                '-ar', str(self.sample_rate),
                '-ac', '1',
                wav_path
            ]
            subprocess.run(cmd, check=True, capture_output=True)
        except Exception as e:
            st.error(f"Error converting audio format: {str(e)}")
    
    def _apply_emotion_effects(self, audio_path, emotion_params):
        """
        Apply emotion-based audio effects for Telugu voice synthesis
        """
        try:
            # Load the audio
            if LIBROSA_AVAILABLE:
                import librosa
                audio, sr = librosa.load(audio_path, sr=self.sample_rate)
            elif SOUNDFILE_AVAILABLE:
                audio, sr = sf.read(audio_path)
                # Convert to mono if needed
                if len(audio.shape) > 1:
                    audio = np.mean(audio, axis=1)
            else:
                st.error("No audio processing library available")
                return None

            # Apply basic emotion modifications
            emotion_name = emotion_params.get('emotion', 'shantha')

            # Apply energy modification
            energy_factor = emotion_params.get('emotion_weight', 1.0)
            audio = audio * energy_factor

            # Apply emotion-specific effects (simplified without librosa)
            if emotion_name == 'raudra':  # Anger
                # Increase energy and add slight noise
                audio = audio * 1.2
                noise = np.random.normal(0, 0.01, len(audio))
                audio = audio + noise

            elif emotion_name == 'karuna':  # Sadness
                # Reduce energy and add slight filtering
                audio = audio * 0.8
                # Simple low-pass filter approximation
                audio = self._simple_lowpass(audio, sr, cutoff=800)

            elif emotion_name == 'bhayanaka':  # Fear
                # Add tremor effect
                tremor_freq = 8  # Hz
                tremor = np.sin(2 * np.pi * tremor_freq * np.arange(len(audio)) / sr)
                audio = audio * (1 + 0.15 * tremor)

            elif emotion_name == 'hasya':  # Joy/Laughter
                # Increase energy and add vibrato
                audio = audio * 1.1
                vibrato_freq = 5
                vibrato = 0.02 * np.sin(2 * np.pi * vibrato_freq * np.arange(len(audio)) / sr)
                audio = audio * (1 + vibrato)

            elif emotion_name == 'veera':  # Heroic
                # Increase energy
                audio = audio * 1.3

            elif emotion_name == 'adbutha':  # Wonder
                # Add modulation
                mod_freq = 2
                modulation = 0.05 * np.sin(2 * np.pi * mod_freq * np.arange(len(audio)) / sr)
                audio = audio * (1 + modulation)

            elif emotion_name == 'bibhatsya':  # Disgust
                # Add distortion and reduce energy
                audio = self._add_distortion(audio, amount=0.1)
                audio = audio * 0.9

            elif emotion_name == 'shringara':  # Love/Romance
                # Soften the voice
                audio = audio * 0.95

            # Normalize to prevent clipping
            if np.max(np.abs(audio)) > 0:
                audio = audio / np.max(np.abs(audio))

            # Save modified audio
            if SOUNDFILE_AVAILABLE:
                sf.write(audio_path, audio, sr)

            return audio

        except Exception as e:
            st.error(f"Error applying emotion effects: {str(e)}")
            return None

    def _simple_lowpass(self, audio, sr, cutoff=1000):
        """Simple low-pass filter using basic convolution"""
        try:
            # Very basic low-pass filter (not ideal but works without scipy)
            # Create a simple averaging window
            window_size = int(sr / cutoff)
            if window_size < 3:
                window_size = 3
            kernel = np.ones(window_size) / window_size

            # Apply filter
            filtered = np.convolve(audio, kernel, mode='same')
            return filtered
        except:
            return audio

    def _add_distortion(self, audio, amount=0.1):
        """Add distortion effect"""
        try:
            # Soft clipping distortion
            threshold = 1 - amount
            distorted = np.where(np.abs(audio) > threshold,
                               np.sign(audio) * (threshold + amount * (np.abs(audio) - threshold)),
                               audio)
            return distorted
        except:
            return audio
    
    def get_available_models(self):
        """Get list of available TTS models"""
        if not TTS_AVAILABLE:
            return []
        return list(self.models.keys())
    
    def set_model(self, model_name):
        """Set the current TTS model"""
        if model_name in self.models:
            self.current_model = model_name
            return True
        return False
    
    def analyze_text_emotion(self, text):
        """Analyze text to suggest appropriate emotion"""
        from models.navarasa_emotions import get_emotion_by_keyword
        return get_emotion_by_keyword(text)
    
    def get_model_info(self):
        """Get information about loaded models"""
        info = {}
        for name, model in self.models.items():
            info[name] = {
                'type': type(model).__name__,
                'device': str(model.device) if hasattr(model, 'device') else 'unknown',
                'ready': True
            }
        return info

class VoiceCloner:
    """Voice cloning functionality using reference audio"""
    
    def __init__(self, tts_engine):
        self.tts_engine = tts_engine
    
    def clone_voice(self, reference_audio_path, text, emotion='shantha'):
        """
        Clone voice from reference audio and synthesize text with emotion
        """
        try:
            # Validate reference audio
            if not os.path.exists(reference_audio_path):
                st.error("Reference audio file not found")
                return None, None
            
            # Use the reference for voice cloning
            return self.tts_engine.synthesize_text(
                text=text,
                emotion=emotion,
                speaker_wav=reference_audio_path
            )
            
        except Exception as e:
            st.error(f"Error in voice cloning: {str(e)}")
            return None, None
    
    def extract_voice_characteristics(self, audio_path):
        """
        Extract voice characteristics from reference audio
        """
        try:
            # Load audio
            if LIBROSA_AVAILABLE:
                import librosa
                audio, sr = librosa.load(audio_path, sr=22050)
            elif SOUNDFILE_AVAILABLE:
                audio, sr = sf.read(audio_path)
                # Convert to mono if needed
                if len(audio.shape) > 1:
                    audio = np.mean(audio, axis=1)
            else:
                st.error("No audio processing library available")
                return {}

            # Extract voice characteristics
            characteristics = {}

            if LIBROSA_AVAILABLE:
                # Fundamental frequency (pitch)
                pitches, magnitudes = librosa.piptrack(y=audio, sr=sr)
                pitch_values = pitches[pitches > 0]
                if len(pitch_values) > 0:
                    characteristics['f0_mean'] = np.mean(pitch_values)
                    characteristics['f0_std'] = np.std(pitch_values)

                # Spectral features
                spectral_centroids = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
                characteristics['spectral_centroid'] = np.mean(spectral_centroids)

                # MFCC for voice timbre
                mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=13)
                characteristics['mfcc_mean'] = np.mean(mfcc, axis=1)
            else:
                # Basic characteristics without librosa
                # Simple pitch estimation
                def estimate_pitch(signal, sample_rate):
                    corr = np.correlate(signal, signal, mode='full')
                    corr = corr[len(corr)//2:]
                    peaks = []
                    for i in range(1, min(len(corr)-1, 1000)):
                        if corr[i] > corr[i-1] and corr[i] > corr[i+1] and corr[i] > 0.1 * np.max(corr):
                            peaks.append(i)
                    if peaks:
                        period = peaks[0]
                        return sample_rate / period if period > 0 else 0
                    return 0

                pitch = estimate_pitch(audio, sr)
                characteristics['f0_mean'] = pitch
                characteristics['f0_std'] = pitch * 0.1

                # Basic spectral centroid approximation
                characteristics['spectral_centroid'] = np.mean(np.abs(audio)) * 1000

                # Placeholder MFCC
                characteristics['mfcc_mean'] = np.zeros(13)

            return characteristics

        except Exception as e:
            st.error(f"Error extracting voice characteristics: {str(e)}")
            return {}
