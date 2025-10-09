import streamlit as st
import pandas as pd
import os
import tempfile
import base64
from pathlib import Path
import time
import numpy as np

# Add the parent directory to Python path
import sys
sys.path.append(str(Path(__file__).parent.parent))

from utils.tts_engine import TeluguTTSEngine, VoiceCloner
from utils.audio_processor import AudioProcessor
from models.navarasa_emotions import NAVARASA_EMOTIONS, get_emotion_by_keyword, get_emotion_params
from config.settings import MODELS_DIR, AUDIO_DIR

st.set_page_config(
    page_title="Text to Speech - Telugu TTS",
    page_icon="🗣️",
    layout="wide"
)

def main():
    st.title("🗣️ Telugu Text to Speech Generation")
    st.markdown("Generate authentic Telugu speech with Navarasa emotional expressions")
    
    # Initialize components
    if 'tts_engine' not in st.session_state:
        st.session_state.tts_engine = TeluguTTSEngine()
    
    if 'audio_processor' not in st.session_state:
        st.session_state.audio_processor = AudioProcessor()
    
    # Main tabs
    tabs = st.tabs(["🎭 Emotion TTS", "🎤 Voice Cloning", "📝 Batch Generation", "📺 YouTube Voice Copy", "⚙️ Settings"])
    
    with tabs[0]:
        emotion_tts_tab()
    
    with tabs[1]:
        voice_cloning_tab()
    
    with tabs[2]:
        batch_generation_tab()

    with tabs[3]:
        youtube_voice_copy_tab()

    with tabs[4]:
        settings_tab()

def emotion_tts_tab():
    st.header("🎭 Generate Speech with Navarasa Emotions")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📝 Text Input")
        
        # Text input methods
        input_method = st.radio(
            "Input Method:",
            ["Direct Text", "Upload Text File", "Sample Texts"],
            horizontal=True
        )
        
        telugu_text = ""
        
        if input_method == "Direct Text":
            telugu_text = st.text_area(
                "Enter Telugu Text:",
                height=150,
                placeholder="తెలుగు టెక్స్ట్ ఇక్కడ టైప్ చేయండి...",
                help="Enter the Telugu text you want to convert to speech"
            )
            
        elif input_method == "Upload Text File":
            uploaded_file = st.file_uploader(
                "Upload Text File",
                type=['txt'],
                help="Upload a .txt file containing Telugu text"
            )
            
            if uploaded_file:
                try:
                    telugu_text = uploaded_file.read().decode('utf-8')
                    st.text_area("Uploaded Text Preview:", telugu_text, height=100)
                except Exception as e:
                    st.error(f"Error reading file: {str(e)}")
                    
        elif input_method == "Sample Texts":
            sample_texts = {
                "శాంత వార్త (Peaceful News)": "ఈరోజు వాతావరణం చాలా అనుకూలంగా ఉంది. అందరూ ప్రశాంతంగా ఉన్నారు.",
                "ఆనందకర విషయం (Joyful Topic)": "ఈ పండుగ సందర్భంగా అందరికీ చాలా ఆనందంగా ఉంది. పిల్లలు హాయిగా ఆట పాట లు చేస్తున్నారు.",
                "దుఃఖకర సంఘటన (Sad Event)": "ఈ దురఘటనలో చాలా మంది ప్రాణనష్టం జరిగింది. కుటుంబ సభ్యులు చాలా బాధపడుతున్నారు.",
                "కోప వార్త (Angry News)": "ఈ అక్రమకార్యం చూసి ప్రజలు చాలా కోపంగా ఉన్నారు. న్యాయం జరగాలని అందరూ డిమాండ్ చేస్తున్నారు.",
                "వీరోచిత కథ (Heroic Story)": "ఆ వీరుడు తన ప్రాణాన్ని లెక్కచేయకుండా దేశం కోసం పోరాడాడు. అతని ధైర్యం అందరినీ ప్రేరేపించింది."
            }
            
            selected_sample = st.selectbox(
                "Choose Sample Text:",
                options=list(sample_texts.keys())
            )
            
            if selected_sample:
                telugu_text = sample_texts[selected_sample]
                st.text_area("Sample Text:", telugu_text, height=80)
        
        # Text validation and statistics
        if telugu_text:
            text_stats = analyze_text(telugu_text)
            
            col_a, col_b, col_c, col_d = st.columns(4)
            with col_a:
                st.metric("Characters", text_stats['char_count'])
            with col_b:
                st.metric("Words", text_stats['word_count'])
            with col_c:
                st.metric("Sentences", text_stats['sentence_count'])
            with col_d:
                estimated_duration = text_stats['word_count'] * 0.5  # Rough estimate
                st.metric("Est. Duration", f"{estimated_duration:.1f}s")
    
    with col2:
        st.subheader("🎭 Emotion Control")
        
        # Automatic emotion detection
        if telugu_text:
            detected_emotion = get_emotion_by_keyword(telugu_text)
            st.info(f"**Detected Emotion**: {NAVARASA_EMOTIONS[detected_emotion]['telugu']} ({NAVARASA_EMOTIONS[detected_emotion]['english']})")
            
            # Use detected emotion as default
            default_emotion_index = list(NAVARASA_EMOTIONS.keys()).index(detected_emotion)
        else:
            default_emotion_index = list(NAVARASA_EMOTIONS.keys()).index('shantha')
        
        # Emotion selection
        emotion_options = [
            f"{data['icon']} {data['telugu']} ({emotion_en.title()})"
            for emotion_en, data in NAVARASA_EMOTIONS.items()
        ]
        
        selected_emotion_display = st.selectbox(
            "Select Emotion:",
            options=emotion_options,
            index=default_emotion_index,
            help="Choose the emotional expression for speech generation"
        )
        
        # Extract emotion key
        selected_emotion = list(NAVARASA_EMOTIONS.keys())[emotion_options.index(selected_emotion_display)]
        
        # Display emotion details
        emotion_data = NAVARASA_EMOTIONS[selected_emotion]
        st.markdown(f"""
        **{emotion_data['icon']} {emotion_data['telugu']}**  
        *{emotion_data['description']}*
        """)
        
        # Emotion parameter visualization
        with st.expander("🎚️ Emotion Parameters"):
            params = emotion_data['voice_params']
            
            st.write("**Voice Modifications:**")
            if params.get('pitch_modifier', 0) != 0:
                pitch_change = "Higher" if params['pitch_modifier'] > 0 else "Lower"
                st.write(f"• Pitch: {pitch_change} ({params['pitch_modifier']:+.1f})")
            
            if params.get('speed_modifier', 1) != 1:
                speed_change = "Faster" if params['speed_modifier'] > 1 else "Slower"
                st.write(f"• Speed: {speed_change} ({params['speed_modifier']:.1f}x)")
            
            st.write(f"• Emotion Weight: {params['emotion_weight']:.1f}")
            
            for key, value in params.items():
                if key not in ['pitch_modifier', 'speed_modifier', 'emotion_weight']:
                    st.write(f"• {key.title()}: {value:.1f}")
        
        # Voice settings
        st.subheader("🔧 Voice Settings")
        
        # Model selection
        available_models = st.session_state.tts_engine.get_available_models()
        if available_models:
            selected_model = st.selectbox(
                "TTS Model:",
                options=available_models,
                help="Choose the TTS model for speech generation"
            )
            st.session_state.tts_engine.set_model(selected_model)
        else:
            st.warning("No TTS models available. Please check TTS installation.")
            return
        
        # Advanced settings
        with st.expander("⚙️ Advanced Settings"):
            custom_pitch = st.slider(
                "Pitch Adjustment",
                min_value=-0.5,
                max_value=0.5,
                value=0.0,
                step=0.05,
                help="Fine-tune pitch beyond emotion defaults"
            )
            
            custom_speed = st.slider(
                "Speed Adjustment",
                min_value=0.5,
                max_value=2.0,
                value=1.0,
                step=0.1,
                help="Fine-tune speaking speed"
            )
            
            output_format = st.selectbox(
                "Output Format",
                options=["WAV", "MP3"],
                help="Choose audio output format"
            )
    
    # Generation section
    st.markdown("---")
    st.subheader("🎵 Generate Speech")
    
    col1, col2, col3 = st.columns([1, 1, 2])
    
    with col1:
        generate_button = st.button(
            "🗣️ Generate Speech",
            type="primary",
            use_container_width=True,
            disabled=not telugu_text.strip()
        )
    
    with col2:
        if st.button("🎲 Try Random Emotion", use_container_width=True):
            if telugu_text:
                # Randomly select a different emotion
                emotions = list(NAVARASA_EMOTIONS.keys())
                random_emotion = np.random.choice(emotions)
                st.rerun()
    
    # Generate speech
    if generate_button and telugu_text.strip():
        with st.spinner("Generating Telugu speech with emotion..."):
            try:
                # Apply custom adjustments to emotion parameters
                emotion_params = get_emotion_params(selected_emotion).copy()
                emotion_params['pitch_modifier'] += custom_pitch
                emotion_params['speed_modifier'] *= custom_speed
                
                # Generate speech
                audio_data, audio_path = st.session_state.tts_engine.synthesize_text(
                    text=telugu_text.strip(),
                    emotion=selected_emotion
                )
                
                if audio_data is not None and audio_path:
                    st.success("✅ Speech generated successfully!")
                    
                    # Audio player
                    st.audio(audio_path, format='audio/wav')

                    # Waveform visualization
                    if st.checkbox("Show Waveform", value=True):
                        show_waveform(audio_data, st.session_state.audio_processor.sample_rate)
                    
                    # Download button
                    with open(audio_path, 'rb') as f:
                        audio_bytes = f.read()
                    
                    filename = f"telugu_speech_{selected_emotion}_{int(time.time())}.wav"
                    st.download_button(
                        label="📥 Download Audio",
                        data=audio_bytes,
                        file_name=filename,
                        mime="audio/wav"
                    )
                    
                    # Audio analysis
                    with st.expander("📊 Audio Analysis"):
                        show_audio_analysis(audio_data, st.session_state.audio_processor.sample_rate)
                
                else:
                    st.error("❌ Failed to generate speech. Please check your text and try again.")
                    
            except Exception as e:
                st.error(f"Error generating speech: {str(e)}")

def voice_cloning_tab():
    st.header("🎤 Voice Cloning with Emotions")
    st.markdown("Clone a specific voice and apply Navarasa emotions to the generated speech")
    
    # Initialize voice cloner
    voice_cloner = VoiceCloner(st.session_state.tts_engine)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🎵 Reference Audio")
        st.markdown("Upload a reference audio file to clone the voice characteristics")
        
        reference_audio = st.file_uploader(
            "Upload Reference Audio",
            type=['wav', 'mp3', 'm4a', 'flac'],
            help="Upload a clear audio sample of the target voice (3-30 seconds recommended)"
        )
        
        if reference_audio:
            # Save reference audio temporarily
            with tempfile.NamedTemporaryFile(suffix=Path(reference_audio.name).suffix, delete=False) as tmp_file:
                tmp_file.write(reference_audio.read())
                reference_path = tmp_file.name
            
            # Validate and analyze reference audio
            is_valid, message = st.session_state.audio_processor.validate_audio_file(reference_audio)
            
            if is_valid:
                st.success("✅ Reference audio loaded successfully")
                
                # Play reference audio
                st.audio(reference_path)
                
                # Analyze reference voice
                with st.spinner("Analyzing voice characteristics..."):
                    voice_characteristics = voice_cloner.extract_voice_characteristics(reference_path)
                    
                    if voice_characteristics:
                        with st.expander("🔍 Voice Analysis"):
                            if 'f0_mean' in voice_characteristics:
                                st.write(f"**Average Pitch**: {voice_characteristics['f0_mean']:.1f} Hz")
                            if 'spectral_centroid' in voice_characteristics:
                                st.write(f"**Voice Brightness**: {voice_characteristics['spectral_centroid']:.1f} Hz")
                            st.write("**Voice Timbre**: Analyzed and ready for cloning")
            else:
                st.error(f"❌ {message}")
                reference_path = None
        else:
            reference_path = None
    
    with col2:
        st.subheader("📝 Text and Emotion")
        
        # Text input for cloning
        clone_text = st.text_area(
            "Text to Generate:",
            height=100,
            placeholder="తెలుగు టెక్స్ట్ ఇక్కడ రాయండి...",
            help="Enter the text you want to generate with the cloned voice"
        )
        
        # Emotion selection for cloning
        if clone_text:
            detected_emotion = get_emotion_by_keyword(clone_text)
            default_index = list(NAVARASA_EMOTIONS.keys()).index(detected_emotion)
        else:
            default_index = 0
        
        emotion_options = [
            f"{data['icon']} {data['telugu']}"
            for emotion_en, data in NAVARASA_EMOTIONS.items()
        ]
        
        selected_emotion_clone = st.selectbox(
            "Select Emotion for Cloning:",
            options=emotion_options,
            index=default_index
        )
        
        clone_emotion_key = list(NAVARASA_EMOTIONS.keys())[emotion_options.index(selected_emotion_clone)]
        
        # Clone voice button
        if st.button("🎯 Clone Voice with Emotion", type="primary", disabled=not (reference_path and clone_text.strip())):
            with st.spinner("Cloning voice and applying emotion..."):
                try:
                    cloned_audio, cloned_path = voice_cloner.clone_voice(
                        reference_audio_path=reference_path,
                        text=clone_text.strip(),
                        emotion=clone_emotion_key
                    )
                    
                    if cloned_audio is not None and cloned_path:
                        st.success("🎉 Voice cloned successfully with emotion!")
                        
                        # Play cloned audio
                        st.audio(cloned_path)
                        
                        # Comparison section
                        col_a, col_b = st.columns(2)
                        with col_a:
                            st.markdown("**Original Reference:**")
                            st.audio(reference_path)
                        with col_b:
                            st.markdown("**Cloned with Emotion:**")
                            st.audio(cloned_path)
                        
                        # Download cloned audio
                        with open(cloned_path, 'rb') as f:
                            cloned_bytes = f.read()
                        
                        filename = f"cloned_voice_{clone_emotion_key}_{int(time.time())}.wav"
                        st.download_button(
                            "📥 Download Cloned Audio",
                            data=cloned_bytes,
                            file_name=filename,
                            mime="audio/wav"
                        )
                    else:
                        st.error("❌ Voice cloning failed. Please try with a different reference audio.")
                        
                except Exception as e:
                    st.error(f"Error in voice cloning: {str(e)}")

def batch_generation_tab():
    st.header("📝 Batch Speech Generation")
    st.markdown("Generate multiple speech files from a list of texts with different emotions")
    
    # Batch input methods
    batch_method = st.radio(
        "Batch Input Method:",
        ["Manual Entry", "Upload CSV", "Upload JSON"],
        horizontal=True
    )
    
    batch_data = []
    
    if batch_method == "Manual Entry":
        st.subheader("✏️ Manual Text Entry")
        
        # Dynamic text entry
        if 'batch_texts' not in st.session_state:
            st.session_state.batch_texts = [{"text": "", "emotion": "shantha", "filename": ""}]
        
        for i, entry in enumerate(st.session_state.batch_texts):
            with st.expander(f"📄 Text Entry {i+1}"):
                col1, col2, col3 = st.columns([3, 2, 1])
                
                with col1:
                    entry["text"] = st.text_area(
                        f"Telugu Text {i+1}:",
                        value=entry["text"],
                        key=f"batch_text_{i}",
                        height=80
                    )
                
                with col2:
                    emotion_options = [f"{data['telugu']}" for data in NAVARASA_EMOTIONS.values()]
                    emotion_keys = list(NAVARASA_EMOTIONS.keys())
                    
                    current_emotion_index = emotion_keys.index(entry["emotion"]) if entry["emotion"] in emotion_keys else 0
                    
                    selected_emotion_index = st.selectbox(
                        f"Emotion {i+1}:",
                        range(len(emotion_options)),
                        format_func=lambda x: emotion_options[x],
                        index=current_emotion_index,
                        key=f"batch_emotion_{i}"
                    )
                    
                    entry["emotion"] = emotion_keys[selected_emotion_index]
                
                with col3:
                    entry["filename"] = st.text_input(
                        f"Filename {i+1}:",
                        value=entry["filename"] or f"speech_{i+1}",
                        key=f"batch_filename_{i}"
                    )
                    
                    if st.button(f"🗑️ Remove", key=f"remove_{i}"):
                        st.session_state.batch_texts.pop(i)
                        st.rerun()
        
        # Add new entry button
        if st.button("➕ Add New Text Entry"):
            st.session_state.batch_texts.append({"text": "", "emotion": "shantha", "filename": ""})
            st.rerun()
        
        # Prepare batch data
        batch_data = [entry for entry in st.session_state.batch_texts if entry["text"].strip()]
    
    elif batch_method == "Upload CSV":
        st.subheader("📊 CSV File Upload")
        st.markdown("Upload a CSV file with columns: `text`, `emotion`, `filename`")
        
        csv_file = st.file_uploader(
            "Upload CSV File",
            type=['csv'],
            help="CSV should have columns: text, emotion, filename"
        )
        
        if csv_file:
            try:
                df = pd.read_csv(csv_file)
                required_columns = ['text', 'emotion', 'filename']
                
                if all(col in df.columns for col in required_columns):
                    st.success(f"✅ CSV loaded: {len(df)} entries")
                    st.dataframe(df)
                    
                    batch_data = df.to_dict('records')
                else:
                    st.error(f"❌ Missing required columns. Expected: {required_columns}")
            except Exception as e:
                st.error(f"Error reading CSV: {str(e)}")
    
    elif batch_method == "Upload JSON":
        st.subheader("📋 JSON File Upload")
        st.markdown("Upload a JSON file with text entries and emotions")
        
        json_file = st.file_uploader(
            "Upload JSON File",
            type=['json'],
            help="JSON should be an array of objects with text, emotion, filename"
        )
        
        if json_file:
            try:
                import json
                batch_data = json.load(json_file)
                st.success(f"✅ JSON loaded: {len(batch_data)} entries")
                
                # Preview
                preview_df = pd.DataFrame(batch_data)
                st.dataframe(preview_df)
            except Exception as e:
                st.error(f"Error reading JSON: {str(e)}")
    
    # Batch generation
    if batch_data:
        st.markdown("---")
        st.subheader("🎵 Batch Generation")
        
        col1, col2, col3 = st.columns([1, 1, 2])
        
        with col1:
            st.metric("Total Texts", len(batch_data))
        
        with col2:
            total_words = sum(len(entry['text'].split()) for entry in batch_data if entry.get('text'))
            st.metric("Total Words", total_words)
        
        with col3:
            if st.button("🚀 Generate All Speech Files", type="primary", use_container_width=True):
                generate_batch_speech(batch_data)

def generate_batch_speech(batch_data):
    """Generate speech files for batch processing"""
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    generated_files = []
    
    for i, entry in enumerate(batch_data):
        try:
            text = entry.get('text', '').strip()
            emotion = entry.get('emotion', 'shantha')
            filename = entry.get('filename', f'speech_{i+1}')
            
            if not text:
                continue
            
            status_text.text(f"Generating {i+1}/{len(batch_data)}: {filename}")
            
            # Generate speech
            audio_data, audio_path = st.session_state.tts_engine.synthesize_text(
                text=text,
                emotion=emotion
            )
            
            if audio_data is not None and audio_path:
                # Save to audio directory
                output_path = AUDIO_DIR / f"{filename}_{emotion}.wav"
                
                # Copy generated file to permanent location
                import shutil
                shutil.copy2(audio_path, output_path)
                
                generated_files.append({
                    'filename': filename,
                    'emotion': emotion,
                    'path': str(output_path),
                    'text': text[:50] + "..." if len(text) > 50 else text
                })
            
            # Update progress
            progress_bar.progress((i + 1) / len(batch_data))
            
        except Exception as e:
            st.error(f"Error generating {entry.get('filename', f'entry_{i+1}')}: {str(e)}")
    
    status_text.text("Batch generation completed!")
    
    if generated_files:
        st.success(f"✅ Generated {len(generated_files)} speech files!")
        
        # Display results
        results_df = pd.DataFrame(generated_files)
        st.dataframe(results_df)
        
        # Create zip file for download
        if st.button("📦 Download All Files (ZIP)"):
            create_zip_download(generated_files)

def create_zip_download(generated_files):
    """Create zip file containing all generated audio files"""
    import zipfile
    import io
    
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w') as zip_file:
        for file_info in generated_files:
            file_path = Path(file_info['path'])
            if file_path.exists():
                zip_file.write(file_path, file_path.name)
    
    zip_buffer.seek(0)
    
    st.download_button(
        label="📥 Download ZIP Archive",
        data=zip_buffer.getvalue(),
        file_name=f"telugu_speech_batch_{int(time.time())}.zip",
        mime="application/zip"
    )

def youtube_voice_copy_tab():
    st.header("📺 YouTube Voice Copy")
    st.markdown("Extract voice from YouTube videos and generate speech with Navarasa emotions")

    from utils.youtube_extractor import YouTubeAudioExtractor, validate_youtube_url

    # Initialize YouTube extractor
    if 'youtube_extractor' not in st.session_state:
        st.session_state.youtube_extractor = YouTubeAudioExtractor()

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("🎥 YouTube Video Input")

        # YouTube URL input
        youtube_url = st.text_input(
            "YouTube URL:",
            placeholder="https://www.youtube.com/watch?v=...",
            help="Enter a YouTube video URL to extract voice from"
        )

        # URL validation
        if youtube_url:
            is_valid = validate_youtube_url(youtube_url)
            if is_valid:
                st.success("✅ Valid YouTube URL")

                # Get video info
                with st.spinner("Fetching video information..."):
                    video_info = st.session_state.youtube_extractor.get_video_info(youtube_url)

                    if video_info:
                        st.subheader("📊 Video Information")
                        col_a, col_b = st.columns(2)

                        with col_a:
                            st.write(f"**Title**: {video_info['title']}")
                            st.write(f"**Uploader**: {video_info['uploader']}")
                            st.write(f"**Duration**: {video_info['duration']} seconds")

                        with col_b:
                            st.write(f"**Views**: {video_info['view_count']:,}")
                            st.write(f"**Upload Date**: {video_info['upload_date']}")

                        if video_info.get('thumbnail'):
                            st.image(video_info['thumbnail'], width=200)

                        # Description preview
                        with st.expander("📝 Description"):
                            st.write(video_info['description'])
            else:
                st.error("❌ Invalid YouTube URL format")

        # Audio extraction settings
        st.subheader("⚙️ Extraction Settings")

        col_a, col_b = st.columns(2)

        with col_a:
            start_time = st.number_input(
                "Start Time (seconds)",
                min_value=0,
                value=0,
                help="Start time for audio extraction"
            )

            end_time = st.number_input(
                "End Time (seconds)",
                min_value=0,
                value=30,
                help="End time for audio extraction (0 = full video)"
            )

        with col_b:
            extract_full = st.checkbox(
                "Extract Full Video",
                value=False,
                help="Extract entire video audio (may take longer)"
            )

            if extract_full:
                end_time = 0

    with col2:
        st.subheader("🎭 Voice Copy Settings")

        # Text input for voice copying
        copy_text = st.text_area(
            "Text to Generate:",
            height=100,
            placeholder="తెలుగు టెక్స్ట్ ఇక్కడ రాయండి...",
            help="Enter text to generate with the copied YouTube voice"
        )

        # Emotion selection
        emotion_options = [
            f"{data['icon']} {data['telugu']}"
            for emotion_en, data in NAVARASA_EMOTIONS.items()
        ]

        selected_emotion = st.selectbox(
            "Apply Emotion:",
            options=emotion_options,
            index=0
        )

        copy_emotion_key = list(NAVARASA_EMOTIONS.keys())[emotion_options.index(selected_emotion)]

        # Voice analysis
        if youtube_url and is_valid:
            if st.button("🔍 Analyze Voice Style", use_container_width=True):
                with st.spinner("Extracting and analyzing voice..."):
                    try:
                        # Extract audio sample
                        audio_path, _ = st.session_state.youtube_extractor.extract_audio(
                            youtube_url,
                            start_time=start_time,
                            end_time=end_time if not extract_full else None
                        )

                        if audio_path:
                            # Analyze narration style
                            analysis = st.session_state.youtube_extractor.analyze_narration_style(audio_path)

                            if analysis:
                                st.success("✅ Voice analysis complete!")

                                with st.expander("🎤 Voice Characteristics"):
                                    st.write(f"**Speaking Rate**: {analysis['speaking_rate']}")
                                    st.write(f"**Pitch Range**: {analysis['pitch_range']}")
                                    st.write(f"**Energy Level**: {analysis['energy_level']}")
                                    st.write(f"**Emotional Intensity**: {analysis['emotional_intensity']}")

                                # Play extracted sample
                                st.audio(audio_path)

                                # Store for voice copying
                                st.session_state.youtube_voice_sample = audio_path
                            else:
                                st.error("❌ Could not analyze voice style")
                        else:
                            st.error("❌ Could not extract audio from video")

                    except Exception as e:
                        st.error(f"Error analyzing voice: {str(e)}")

        # Generate with copied voice
        if st.button("🎯 Copy Voice & Generate", type="primary", use_container_width=True,
                    disabled=not (copy_text.strip() and youtube_url and hasattr(st.session_state, 'youtube_voice_sample'))):
            with st.spinner("Copying voice and applying emotion..."):
                try:
                    voice_cloner = VoiceCloner(st.session_state.tts_engine)

                    copied_audio, copied_path = voice_cloner.clone_voice(
                        reference_audio_path=st.session_state.youtube_voice_sample,
                        text=copy_text.strip(),
                        emotion=copy_emotion_key
                    )

                    if copied_audio is not None and copied_path:
                        st.success("🎉 Voice copied from YouTube successfully!")

                        # Play generated audio
                        st.audio(copied_path)

                        # Comparison
                        col_a, col_b = st.columns(2)
                        with col_a:
                            st.markdown("**Original YouTube Voice:**")
                            st.audio(st.session_state.youtube_voice_sample)
                        with col_b:
                            st.markdown("**Copied with Emotion:**")
                            st.audio(copied_path)

                        # Download
                        with open(copied_path, 'rb') as f:
                            copied_bytes = f.read()

                        filename = f"youtube_voice_copy_{copy_emotion_key}_{int(time.time())}.wav"
                        st.download_button(
                            "📥 Download Copied Voice",
                            data=copied_bytes,
                            file_name=filename,
                            mime="audio/wav"
                        )
                    else:
                        st.error("❌ Voice copying failed")

                except Exception as e:
                    st.error(f"Error copying voice: {str(e)}")

def settings_tab():
    st.header("⚙️ TTS Settings")
    
    # Model information
    st.subheader("🤖 Model Information")
    
    model_info = st.session_state.tts_engine.get_model_info()
    
    if model_info:
        for model_name, info in model_info.items():
            with st.expander(f"📊 {model_name.title()} Model"):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Type**: {info['type']}")
                    st.write(f"**Device**: {info['device']}")
                with col2:
                    st.write(f"**Status**: {'✅ Ready' if info['ready'] else '❌ Not Ready'}")
    else:
        st.warning("No model information available")
    
    # Audio settings
    st.subheader("🔊 Audio Settings")
    
    col1, col2 = st.columns(2)
    
    with col1:
        default_sample_rate = st.selectbox(
            "Sample Rate",
            options=[16000, 22050, 44100, 48000],
            index=1,  # 22050 as default
            help="Audio sample rate for generation"
        )
        
        default_format = st.selectbox(
            "Default Output Format",
            options=["WAV", "MP3", "FLAC"],
            help="Default audio format for downloads"
        )
    
    with col2:
        enable_gpu = st.checkbox(
            "Enable GPU Acceleration",
            value=True,
            help="Use GPU for faster speech generation (if available)"
        )
        
        cache_models = st.checkbox(
            "Cache Models",
            value=True,
            help="Cache loaded models in memory for faster generation"
        )
    
    # Emotion settings
    st.subheader("🎭 Emotion Settings")
    
    col1, col2 = st.columns(2)
    
    with col1:
        auto_emotion_detection = st.checkbox(
            "Auto Emotion Detection",
            value=True,
            help="Automatically detect emotion from text"
        )
        
        emotion_strength = st.slider(
            "Default Emotion Strength",
            min_value=0.1,
            max_value=1.0,
            value=0.8,
            step=0.1,
            help="Default strength of emotional expression"
        )
    
    with col2:
        blend_emotions = st.checkbox(
            "Enable Emotion Blending",
            value=False,
            help="Allow blending of multiple emotions (experimental)"
        )
        
        preserve_prosody = st.checkbox(
            "Preserve Natural Prosody",
            value=True,
            help="Maintain natural speech patterns"
        )
    
    # Performance settings
    st.subheader("⚡ Performance Settings")
    
    col1, col2 = st.columns(2)
    
    with col1:
        batch_size = st.slider(
            "Generation Batch Size",
            min_value=1,
            max_value=16,
            value=1,
            help="Number of texts to process simultaneously"
        )
        
        max_text_length = st.number_input(
            "Maximum Text Length",
            min_value=100,
            max_value=5000,
            value=1000,
            help="Maximum characters per generation"
        )
    
    with col2:
        enable_streaming = st.checkbox(
            "Enable Streaming Output",
            value=False,
            help="Stream audio as it's being generated (experimental)"
        )
        
        auto_normalize = st.checkbox(
            "Auto Normalize Audio",
            value=True,
            help="Automatically normalize output audio levels"
        )
    
    # Save settings
    if st.button("💾 Save Settings", type="primary"):
        settings = {
            'sample_rate': default_sample_rate,
            'output_format': default_format,
            'enable_gpu': enable_gpu,
            'cache_models': cache_models,
            'auto_emotion_detection': auto_emotion_detection,
            'emotion_strength': emotion_strength,
            'blend_emotions': blend_emotions,
            'preserve_prosody': preserve_prosody,
            'batch_size': batch_size,
            'max_text_length': max_text_length,
            'enable_streaming': enable_streaming,
            'auto_normalize': auto_normalize
        }
        
        # Save to session state (in real implementation, save to config file)
        st.session_state.tts_settings = settings
        st.success("✅ Settings saved successfully!")

def analyze_text(text):
    """Analyze text statistics"""
    import re
    
    char_count = len(text)
    word_count = len(text.split())
    sentence_count = len(re.findall(r'[.!?]+', text)) or 1
    
    return {
        'char_count': char_count,
        'word_count': word_count,
        'sentence_count': sentence_count
    }

def show_waveform(audio_data, sample_rate):
    """Display audio waveform"""
    try:
        import matplotlib.pyplot as plt
        
        time = np.linspace(0, len(audio_data) / sample_rate, len(audio_data))
        
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.plot(time, audio_data)
        ax.set_xlabel('Time (s)')
        ax.set_ylabel('Amplitude')
        ax.set_title('Audio Waveform')
        ax.grid(True, alpha=0.3)
        
        st.pyplot(fig)
        plt.close(fig)
        
    except ImportError:
        st.warning("Matplotlib not available for waveform visualization")

def show_audio_analysis(audio_data, sample_rate):
    """Show detailed audio analysis"""
    try:
        # Basic statistics
        duration = len(audio_data) / sample_rate
        rms = np.sqrt(np.mean(audio_data**2))
        peak = np.max(np.abs(audio_data))
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Duration", f"{duration:.2f}s")
        with col2:
            st.metric("RMS Level", f"{rms:.4f}")
        with col3:
            st.metric("Peak Level", f"{peak:.4f}")
        
        # Frequency analysis
        if len(audio_data) > 1024:
            fft = np.fft.fft(audio_data)
            freqs = np.fft.fftfreq(len(fft), 1/sample_rate)
            magnitude = np.abs(fft)
            
            # Find dominant frequency
            dominant_freq_idx = np.argmax(magnitude[:len(magnitude)//2])
            dominant_freq = freqs[dominant_freq_idx]
            
            st.write(f"**Dominant Frequency**: {dominant_freq:.1f} Hz")
        
    except Exception as e:
        st.error(f"Error in audio analysis: {str(e)}")

if __name__ == "__main__":
    main()
