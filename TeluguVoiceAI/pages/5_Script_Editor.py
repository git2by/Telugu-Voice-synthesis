import streamlit as st
import pandas as pd
import json
import time
from pathlib import Path
import re

import sys
sys.path.append(str(Path(__file__).parent.parent))

from models.navarasa_emotions import NAVARASA_EMOTIONS, get_emotion_by_keyword
from utils.tts_engine import TeluguTTSEngine
from config.settings import AUDIO_DIR

st.set_page_config(
    page_title="Script Editor - Telugu TTS",
    page_icon="✍️",
    layout="wide"
)

def main():
    st.title("✍️ Telugu Video Script Editor")
    st.markdown("Create and edit video scripts with sentence-level emotion tagging for authentic Telugu narration")
    
    if 'tts_engine' not in st.session_state:
        st.session_state.tts_engine = TeluguTTSEngine()
    
    if 'script_sentences' not in st.session_state:
        st.session_state.script_sentences = []
    
    if 'script_metadata' not in st.session_state:
        st.session_state.script_metadata = {
            'title': '',
            'description': '',
            'created_at': time.time()
        }
    
    tabs = st.tabs(["📝 Editor", "🎭 Emotion Preview", "💾 Import/Export", "🎵 Generate Audio"])
    
    with tabs[0]:
        script_editor_tab()
    
    with tabs[1]:
        emotion_preview_tab()
    
    with tabs[2]:
        import_export_tab()
    
    with tabs[3]:
        generate_audio_tab()

def script_editor_tab():
    st.header("📝 Script Editor")
    
    col1, col2 = st.columns([3, 1])
    
    with col2:
        st.subheader("📋 Script Info")
        st.session_state.script_metadata['title'] = st.text_input(
            "Script Title:",
            value=st.session_state.script_metadata.get('title', ''),
            placeholder="నా వీడియో స్క్రిప్ట్"
        )
        
        st.session_state.script_metadata['description'] = st.text_area(
            "Description:",
            value=st.session_state.script_metadata.get('description', ''),
            height=100,
            placeholder="స్క్రిప్ట్ గురించి వివరణ..."
        )
        
        st.markdown("---")
        
        st.markdown("### 🎭 Quick Emotion Tags")
        st.markdown("Click to copy emotion tag:")
        
        for emotion_key, emotion_data in NAVARASA_EMOTIONS.items():
            if st.button(
                f"{emotion_data['icon']} {emotion_data['telugu']}", 
                key=f"tag_{emotion_key}",
                use_container_width=True
            ):
                st.code(f"[{emotion_key}]", language=None)
                st.info(f"Tag: [{emotion_key}] copied!")
    
    with col1:
        st.subheader("✏️ Script Text Editor")
        st.markdown("""
        **How to use:**
        - Write your script with emotion tags: `[emotion] వాక్యం`
        - Available emotions: shringara, hasya, karuna, raudra, veera, bhayanaka, bibhatsya, adbutha, shantha
        - Example: `[hasya] ఇది చాలా ఆనందకరమైన విషయం!`
        - Press "Parse Script" to extract sentences with emotions
        """)
        
        script_text = st.text_area(
            "Enter Script with Emotion Tags:",
            height=400,
            placeholder="""[shantha] నమస్కారం మిత్రులారా.
[hasya] ఈరోజు మనం చాలా ఆసక్తికరమైన విషయం గురించి చర్చించబోతున్నాం.
[veera] మన దేశం చాలా గొప్ప చరిత్ర కలిగి ఉంది.
[shantha] ఈ వీడియో మీకు నచ్చితే లైక్ మరియు షేర్ చేయండి.""",
            key="script_editor"
        )
        
        col_a, col_b, col_c = st.columns([1, 1, 2])
        
        with col_a:
            if st.button("🔍 Parse Script", type="primary", use_container_width=True):
                parse_script(script_text)
        
        with col_b:
            if st.button("🧹 Clear All", use_container_width=True):
                st.session_state.script_sentences = []
                st.rerun()
        
        with col_c:
            if st.button("🤖 Auto-detect Emotions", use_container_width=True):
                auto_detect_emotions(script_text)
        
        if st.session_state.script_sentences:
            st.markdown("---")
            st.subheader("📋 Parsed Sentences")
            display_sentence_table()

def parse_script(script_text):
    """Parse script text and extract sentences with emotion tags"""
    if not script_text.strip():
        st.warning("Please enter some script text")
        return
    
    sentences = []
    lines = script_text.strip().split('\n')
    
    emotion_pattern = r'\[(\w+)\]\s*(.+)'
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        match = re.match(emotion_pattern, line)
        if match:
            emotion = match.group(1).lower()
            text = match.group(2).strip()
            
            if emotion in NAVARASA_EMOTIONS:
                sentences.append({
                    'text': text,
                    'emotion': emotion,
                    'duration': estimate_duration(text)
                })
            else:
                st.warning(f"Unknown emotion tag: [{emotion}] - defaulting to 'shantha'")
                sentences.append({
                    'text': text,
                    'emotion': 'shantha',
                    'duration': estimate_duration(text)
                })
        else:
            detected_emotion = get_emotion_by_keyword(line)
            sentences.append({
                'text': line,
                'emotion': detected_emotion,
                'duration': estimate_duration(line)
            })
    
    st.session_state.script_sentences = sentences
    st.success(f"✅ Parsed {len(sentences)} sentences with emotions!")

def auto_detect_emotions(script_text):
    """Auto-detect emotions for script without tags"""
    if not script_text.strip():
        st.warning("Please enter some script text")
        return
    
    sentences = []
    for line in script_text.strip().split('\n'):
        line = line.strip()
        if not line:
            continue
        
        detected_emotion = get_emotion_by_keyword(line)
        sentences.append({
            'text': line,
            'emotion': detected_emotion,
            'duration': estimate_duration(line)
        })
    
    st.session_state.script_sentences = sentences
    st.success(f"✅ Auto-detected emotions for {len(sentences)} sentences!")

def estimate_duration(text):
    """Estimate duration of speech in seconds"""
    words = len(text.split())
    return words * 0.5

def display_sentence_table():
    """Display editable sentence table"""
    if not st.session_state.script_sentences:
        return
    
    for i, sentence in enumerate(st.session_state.script_sentences):
        with st.expander(f"📝 Sentence {i+1} - {NAVARASA_EMOTIONS[sentence['emotion']]['icon']} {NAVARASA_EMOTIONS[sentence['emotion']]['telugu']}", expanded=False):
            col1, col2 = st.columns([3, 1])
            
            with col1:
                sentence['text'] = st.text_area(
                    f"Text {i+1}:",
                    value=sentence['text'],
                    key=f"sentence_text_{i}",
                    height=80
                )
            
            with col2:
                emotion_options = [
                    f"{data['icon']} {data['telugu']}"
                    for data in NAVARASA_EMOTIONS.values()
                ]
                emotion_keys = list(NAVARASA_EMOTIONS.keys())
                
                current_index = emotion_keys.index(sentence['emotion'])
                
                selected_index = st.selectbox(
                    f"Emotion {i+1}:",
                    range(len(emotion_options)),
                    format_func=lambda x: emotion_options[x],
                    index=current_index,
                    key=f"sentence_emotion_{i}"
                )
                
                sentence['emotion'] = emotion_keys[selected_index]
                
                if st.button(f"🗑️ Remove", key=f"remove_sentence_{i}"):
                    st.session_state.script_sentences.pop(i)
                    st.rerun()
    
    st.metric("Total Sentences", len(st.session_state.script_sentences))
    total_duration = sum(s['duration'] for s in st.session_state.script_sentences)
    st.metric("Estimated Duration", f"{total_duration:.1f}s ({total_duration/60:.1f} min)")

def emotion_preview_tab():
    st.header("🎭 Emotion Distribution Preview")
    
    if not st.session_state.script_sentences:
        st.info("📝 Parse your script first to see emotion distribution")
        return
    
    emotion_counts = {}
    for sentence in st.session_state.script_sentences:
        emotion = sentence['emotion']
        emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📊 Emotion Distribution")
        
        chart_data = []
        for emotion, count in emotion_counts.items():
            chart_data.append({
                'Emotion': f"{NAVARASA_EMOTIONS[emotion]['icon']} {NAVARASA_EMOTIONS[emotion]['telugu']}",
                'Count': count
            })
        
        df = pd.DataFrame(chart_data)
        st.bar_chart(df.set_index('Emotion'))
    
    with col2:
        st.subheader("📈 Statistics")
        
        for emotion, count in sorted(emotion_counts.items(), key=lambda x: x[1], reverse=True):
            percentage = (count / len(st.session_state.script_sentences)) * 100
            st.metric(
                f"{NAVARASA_EMOTIONS[emotion]['icon']} {NAVARASA_EMOTIONS[emotion]['telugu']}",
                f"{count} ({percentage:.1f}%)"
            )
    
    st.markdown("---")
    st.subheader("📝 Sentence-by-Sentence Breakdown")
    
    for i, sentence in enumerate(st.session_state.script_sentences):
        emotion_data = NAVARASA_EMOTIONS[sentence['emotion']]
        st.markdown(f"""
        **{i+1}.** {emotion_data['icon']} *[{emotion_data['telugu']}]*  
        {sentence['text'][:100]}{"..." if len(sentence['text']) > 100 else ""}
        """)

def import_export_tab():
    st.header("💾 Import/Export Script")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📤 Export Script")
        
        export_format = st.radio(
            "Export Format:",
            ["JSON", "CSV", "Text with Tags"],
            horizontal=True
        )
        
        if st.button("📥 Download Script", type="primary", disabled=not st.session_state.script_sentences):
            export_script(export_format)
    
    with col2:
        st.subheader("📥 Import Script")
        
        import_format = st.radio(
            "Import Format:",
            ["JSON", "CSV"],
            horizontal=True
        )
        
        uploaded_file = st.file_uploader(
            f"Upload {import_format} File",
            type=[import_format.lower()]
        )
        
        if uploaded_file:
            import_script(uploaded_file, import_format)

def export_script(export_format):
    """Export script in specified format"""
    if export_format == "JSON":
        script_data = {
            'metadata': st.session_state.script_metadata,
            'sentences': st.session_state.script_sentences
        }
        
        json_str = json.dumps(script_data, ensure_ascii=False, indent=2)
        
        st.download_button(
            "📥 Download JSON",
            data=json_str,
            file_name=f"script_{int(time.time())}.json",
            mime="application/json"
        )
    
    elif export_format == "CSV":
        df = pd.DataFrame(st.session_state.script_sentences)
        csv_str = df.to_csv(index=False)
        
        st.download_button(
            "📥 Download CSV",
            data=csv_str,
            file_name=f"script_{int(time.time())}.csv",
            mime="text/csv"
        )
    
    elif export_format == "Text with Tags":
        text_lines = []
        for sentence in st.session_state.script_sentences:
            text_lines.append(f"[{sentence['emotion']}] {sentence['text']}")
        
        text_str = '\n'.join(text_lines)
        
        st.download_button(
            "📥 Download Text",
            data=text_str,
            file_name=f"script_{int(time.time())}.txt",
            mime="text/plain"
        )

def import_script(uploaded_file, import_format):
    """Import script from file"""
    try:
        if import_format == "JSON":
            data = json.load(uploaded_file)
            
            if 'sentences' in data:
                st.session_state.script_sentences = data['sentences']
            if 'metadata' in data:
                st.session_state.script_metadata = data['metadata']
            
            st.success(f"✅ Imported {len(st.session_state.script_sentences)} sentences from JSON")
            st.rerun()
        
        elif import_format == "CSV":
            df = pd.read_csv(uploaded_file)
            
            required_columns = ['text', 'emotion']
            if all(col in df.columns for col in required_columns):
                st.session_state.script_sentences = df.to_dict('records')
                st.success(f"✅ Imported {len(st.session_state.script_sentences)} sentences from CSV")
                st.rerun()
            else:
                st.error(f"❌ CSV must have columns: {required_columns}")
    
    except Exception as e:
        st.error(f"Error importing script: {str(e)}")

def generate_audio_tab():
    st.header("🎵 Generate Audio from Script")
    
    if not st.session_state.script_sentences:
        st.info("📝 Parse your script first to generate audio")
        return
    
    st.subheader("⚙️ Audio Generation Settings")
    
    col1, col2 = st.columns(2)
    
    with col1:
        combine_audio = st.checkbox(
            "Combine into Single File",
            value=True,
            help="Combine all sentences into one audio file"
        )
        
        add_pauses = st.checkbox(
            "Add Pauses Between Sentences",
            value=True,
            help="Add short pauses between sentences for natural flow"
        )
        
        if add_pauses:
            pause_duration = st.slider(
                "Pause Duration (seconds)",
                min_value=0.1,
                max_value=2.0,
                value=0.5,
                step=0.1
            )
    
    with col2:
        output_format = st.selectbox(
            "Output Format",
            ["WAV", "MP3"],
            help="Choose audio output format"
        )
        
        normalize_volume = st.checkbox(
            "Normalize Volume",
            value=True,
            help="Normalize volume across all sentences"
        )
    
    st.markdown("---")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total Sentences", len(st.session_state.script_sentences))
    
    with col2:
        total_duration = sum(s['duration'] for s in st.session_state.script_sentences)
        st.metric("Est. Duration", f"{total_duration:.1f}s")
    
    with col3:
        emotion_count = len(set(s['emotion'] for s in st.session_state.script_sentences))
        st.metric("Emotions Used", emotion_count)
    
    if st.button("🚀 Generate Audio", type="primary", use_container_width=True):
        generate_script_audio(combine_audio, add_pauses, pause_duration if add_pauses else 0)

def generate_script_audio(combine_audio, add_pauses, pause_duration):
    """Generate audio from script sentences"""
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    generated_files = []
    
    for i, sentence in enumerate(st.session_state.script_sentences):
        status_text.text(f"Generating sentence {i+1}/{len(st.session_state.script_sentences)}...")
        
        try:
            audio_data, audio_path = st.session_state.tts_engine.synthesize_text(
                text=sentence['text'],
                emotion=sentence['emotion']
            )
            
            if audio_data is not None and audio_path:
                generated_files.append({
                    'index': i,
                    'path': audio_path,
                    'emotion': sentence['emotion'],
                    'text': sentence['text']
                })
        
        except Exception as e:
            st.error(f"Error generating sentence {i+1}: {str(e)}")
        
        progress_bar.progress((i + 1) / len(st.session_state.script_sentences))
    
    status_text.text("Audio generation complete!")
    
    if generated_files:
        st.success(f"✅ Generated {len(generated_files)} audio segments!")
        
        if combine_audio:
            combine_and_download(generated_files, add_pauses, pause_duration)
        else:
            display_individual_segments(generated_files)

def combine_and_download(generated_files, add_pauses, pause_duration):
    """Combine audio files and create download"""
    import librosa
    import soundfile as sf
    import numpy as np
    
    try:
        combined_audio = []
        sr = 22050
        
        for file_info in generated_files:
            audio, _ = librosa.load(file_info['path'], sr=sr)
            combined_audio.append(audio)
            
            if add_pauses and file_info['index'] < len(generated_files) - 1:
                pause = np.zeros(int(pause_duration * sr))
                combined_audio.append(pause)
        
        final_audio = np.concatenate(combined_audio)
        
        output_path = AUDIO_DIR / f"script_audio_{int(time.time())}.wav"
        sf.write(output_path, final_audio, sr)
        
        st.success("✅ Combined audio created successfully!")
        st.audio(str(output_path))
        
        with open(output_path, 'rb') as f:
            audio_bytes = f.read()
        
        st.download_button(
            "📥 Download Complete Audio",
            data=audio_bytes,
            file_name=f"script_audio_{int(time.time())}.wav",
            mime="audio/wav"
        )
    
    except Exception as e:
        st.error(f"Error combining audio: {str(e)}")

def display_individual_segments(generated_files):
    """Display individual audio segments"""
    st.subheader("🎵 Individual Segments")

    for file_info in generated_files:
        with st.expander(f"Segment {file_info['index'] + 1} - {NAVARASA_EMOTIONS[file_info['emotion']]['telugu']}"):
            st.markdown(f"**Text:** {file_info['text'][:100]}{'...' if len(file_info['text']) > 100 else ''}")
            st.audio(file_info['path'])

            # Load audio for waveform
            try:
                import librosa
                audio_data, sr = librosa.load(file_info['path'], sr=22050)
                show_waveform(audio_data, sr)
            except:
                pass

            with open(file_info['path'], 'rb') as f:
                audio_bytes = f.read()

            st.download_button(
                f"📥 Download Segment {file_info['index'] + 1}",
                data=audio_bytes,
                file_name=f"segment_{file_info['index'] + 1}.wav",
                mime="audio/wav",
                key=f"download_seg_{file_info['index']}"
            )

if __name__ == "__main__":
    main()
