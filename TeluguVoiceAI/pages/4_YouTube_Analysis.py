import streamlit as st
import pandas as pd
import os
import tempfile
from pathlib import Path
import time
import json

# Add the parent directory to Python path
import sys
sys.path.append(str(Path(__file__).parent.parent))

from utils.youtube_extractor import YouTubeAudioExtractor, validate_youtube_url
from utils.audio_processor import AudioProcessor
from models.navarasa_emotions import NAVARASA_EMOTIONS, get_emotion_by_keyword
from config.settings import AUDIO_DIR, YOUTUBE_CONFIG

st.set_page_config(
    page_title="YouTube Analysis - Telugu TTS",
    page_icon="📹",
    layout="wide"
)

def main():
    st.title("📹 YouTube Audio Analysis")
    st.markdown("Extract and analyze Telugu narration styles from YouTube videos for voice synthesis reference")
    
    # Initialize components
    if 'youtube_extractor' not in st.session_state:
        st.session_state.youtube_extractor = YouTubeAudioExtractor()
    
    if 'audio_processor' not in st.session_state:
        st.session_state.audio_processor = AudioProcessor()
    
    # Main tabs
    tabs = st.tabs(["🎬 Video Analysis", "📺 Channel Analysis", "🎵 Audio Extraction", "📊 Style Comparison"])
    
    with tabs[0]:
        video_analysis_tab()
    
    with tabs[1]:
        channel_analysis_tab()
    
    with tabs[2]:
        audio_extraction_tab()
    
    with tabs[3]:
        style_comparison_tab()

def video_analysis_tab():
    st.header("🎬 Single Video Analysis")
    st.markdown("Analyze narration style from a specific YouTube video")
    
    # URL input
    st.subheader("📎 Video URL")
    video_url = st.text_input(
        "Enter YouTube Video URL:",
        placeholder="https://www.youtube.com/watch?v=...",
        help="Enter the URL of a Telugu YouTube video to analyze"
    )
    
    if video_url:
        if validate_youtube_url(video_url):
            st.success("✅ Valid YouTube URL")
            
            # Get video information
            with st.spinner("Fetching video information..."):
                video_info = st.session_state.youtube_extractor.get_video_info(video_url)
            
            if video_info:
                display_video_info(video_info)
                
                # Analysis options
                st.subheader("🔧 Analysis Options")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    extract_full = st.radio(
                        "Extract:",
                        ["Full Audio", "Time Range", "Multiple Segments"]
                    )
                    
                    if extract_full == "Time Range":
                        start_time = st.number_input("Start Time (seconds)", min_value=0, value=0)
                        end_time = st.number_input(
                            "End Time (seconds)", 
                            min_value=start_time + 1, 
                            value=min(start_time + 60, video_info.get('duration', 60))
                        )
                    elif extract_full == "Multiple Segments":
                        num_segments = st.selectbox("Number of segments", [3, 5, 10])
                        segment_duration = st.slider("Segment duration (seconds)", 10, 120, 30)
                
                with col2:
                    analyze_emotion = st.checkbox("Analyze Emotional Content", value=True)
                    analyze_prosody = st.checkbox("Analyze Speech Prosody", value=True)
                    analyze_pace = st.checkbox("Analyze Speaking Pace", value=True)
                    generate_transcript = st.checkbox("Generate Transcript (if available)", value=False)
                
                # Analysis button
                if st.button("🔍 Analyze Video", type="primary"):
                    analyze_single_video(
                        video_url, 
                        video_info, 
                        extract_full,
                        locals()
                    )
            else:
                st.error("❌ Could not fetch video information. Please check the URL.")
        else:
            st.error("❌ Invalid YouTube URL format")

def display_video_info(video_info):
    """Display video information in a formatted way"""
    st.subheader("📺 Video Information")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown(f"**Title**: {video_info['title']}")
        st.markdown(f"**Channel**: {video_info['uploader']}")
        st.markdown(f"**Duration**: {format_duration(video_info.get('duration', 0))}")
        st.markdown(f"**Upload Date**: {format_upload_date(video_info.get('upload_date', ''))}")
        
        if video_info.get('description'):
            with st.expander("📝 Description"):
                st.write(video_info['description'])
    
    with col2:
        if video_info.get('thumbnail'):
            try:
                st.image(video_info['thumbnail'], caption="Video Thumbnail", use_column_width=True)
            except:
                st.info("Thumbnail not available")
        
        # Video metrics
        if video_info.get('view_count'):
            st.metric("Views", f"{video_info['view_count']:,}")

def analyze_single_video(video_url, video_info, extract_option, options):
    """Analyze a single YouTube video"""
    
    with st.spinner("Extracting and analyzing audio..."):
        try:
            # Extract audio based on options
            if extract_option == "Time Range":
                start_time = options.get('start_time', 0)
                end_time = options.get('end_time', 60)
                audio_path, _ = st.session_state.youtube_extractor.extract_audio(
                    video_url, 
                    start_time=start_time, 
                    end_time=end_time
                )
            else:
                audio_path, _ = st.session_state.youtube_extractor.extract_audio(video_url)
            
            if audio_path and os.path.exists(audio_path):
                st.success("✅ Audio extracted successfully!")
                
                # Display extracted audio
                st.audio(audio_path)
                
                # Perform analysis
                analysis_results = perform_audio_analysis(
                    audio_path,
                    options.get('analyze_emotion', True),
                    options.get('analyze_prosody', True),
                    options.get('analyze_pace', True)
                )
                
                display_analysis_results(analysis_results, video_info['title'])
                
                # Save analysis results
                save_analysis_results(video_info, analysis_results, audio_path)
                
            else:
                st.error("❌ Failed to extract audio from video")
                
        except Exception as e:
            st.error(f"Error analyzing video: {str(e)}")

def channel_analysis_tab():
    st.header("📺 Channel Analysis")
    st.markdown("Analyze narration patterns across multiple videos from a Telugu YouTube channel")
    
    # Channel URL input
    st.subheader("🔗 Channel Information")
    channel_input = st.text_input(
        "Enter Channel URL or Handle:",
        placeholder="https://www.youtube.com/@channelname or @channelname",
        help="Enter YouTube channel URL or handle to analyze multiple videos"
    )
    
    if channel_input:
        # Get channel information
        with st.spinner("Fetching channel information..."):
            try:
                channel_info = st.session_state.youtube_extractor.extract_channel_info(channel_input)
            except:
                channel_info = None
        
        if channel_info:
            display_channel_info(channel_info)
            
            # Video selection for analysis
            st.subheader("📹 Video Selection")
            
            if channel_info.get('videos'):
                videos_to_analyze = st.multiselect(
                    "Select videos to analyze:",
                    options=range(len(channel_info['videos'])),
                    format_func=lambda x: f"{x+1}. {channel_info['videos'][x]['title'][:60]}...",
                    default=list(range(min(3, len(channel_info['videos']))))
                )
                
                # Analysis settings
                col1, col2 = st.columns(2)
                
                with col1:
                    segment_duration = st.slider(
                        "Analysis segment duration (seconds)",
                        min_value=15,
                        max_value=120,
                        value=30
                    )
                    
                    max_segments_per_video = st.selectbox(
                        "Max segments per video",
                        options=[1, 2, 3, 5],
                        index=1
                    )
                
                with col2:
                    compare_emotions = st.checkbox("Compare emotional patterns", value=True)
                    compare_pace = st.checkbox("Compare speaking pace", value=True)
                    compare_prosody = st.checkbox("Compare prosody patterns", value=True)
                
                # Start channel analysis
                if st.button("🔍 Analyze Selected Videos", type="primary"):
                    if videos_to_analyze:
                        analyze_channel_videos(
                            channel_info,
                            videos_to_analyze,
                            segment_duration,
                            max_segments_per_video,
                            compare_emotions,
                            compare_pace,
                            compare_prosody
                        )
                    else:
                        st.warning("Please select at least one video to analyze")
            else:
                st.warning("No videos found for this channel")
        else:
            st.error("❌ Could not fetch channel information. Please check the URL.")

def display_channel_info(channel_info):
    """Display channel information"""
    st.subheader("📺 Channel Information")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Channel Name", channel_info['channel_name'])
    
    with col2:
        st.metric("Videos Found", channel_info.get('total_videos', 0))
    
    with col3:
        st.metric("Channel ID", channel_info.get('channel_id', 'N/A'))
    
    # Display video list
    if channel_info.get('videos'):
        st.subheader("📹 Recent Videos")
        
        videos_df = pd.DataFrame(channel_info['videos'])
        st.dataframe(
            videos_df[['title']].rename(columns={'title': 'Video Title'}),
            use_column_width=True
        )

def analyze_channel_videos(channel_info, video_indices, segment_duration, max_segments, compare_emotions, compare_pace, compare_prosody):
    """Analyze multiple videos from a channel"""
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    channel_analysis = {
        'videos': [],
        'overall_stats': {},
        'comparisons': {}
    }
    
    for i, video_idx in enumerate(video_indices):
        video = channel_info['videos'][video_idx]
        status_text.text(f"Analyzing video {i+1}/{len(video_indices)}: {video['title'][:40]}...")
        
        try:
            # Extract audio segments
            audio_path, _ = st.session_state.youtube_extractor.extract_audio(video['url'])
            
            if audio_path and os.path.exists(audio_path):
                # Extract segments for analysis
                segments = st.session_state.youtube_extractor.extract_segments(
                    audio_path, segment_duration
                )
                
                # Limit segments
                segments = segments[:max_segments]
                
                video_analysis = {
                    'title': video['title'],
                    'url': video['url'],
                    'segments': []
                }
                
                # Analyze each segment
                for segment in segments:
                    segment_analysis = perform_audio_analysis(
                        segment['path'],
                        compare_emotions,
                        compare_prosody,
                        compare_pace
                    )
                    segment_analysis['start_time'] = segment['start_time']
                    segment_analysis['duration'] = segment['duration']
                    video_analysis['segments'].append(segment_analysis)
                
                channel_analysis['videos'].append(video_analysis)
        
        except Exception as e:
            st.error(f"Error analyzing {video['title']}: {str(e)}")
        
        progress_bar.progress((i + 1) / len(video_indices))
    
    status_text.text("Analysis complete!")
    
    # Display channel analysis results
    if channel_analysis['videos']:
        display_channel_analysis(channel_analysis)

def audio_extraction_tab():
    st.header("🎵 Audio Extraction & Processing")
    st.markdown("Extract high-quality audio segments for training data or reference")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📎 Source Selection")
        
        source_type = st.radio(
            "Source Type:",
            ["Single Video", "Playlist", "Channel Videos"],
            help="Choose the type of source for audio extraction"
        )
        
        source_url = st.text_input(
            f"Enter {source_type} URL:",
            placeholder="https://www.youtube.com/...",
            help=f"Enter the YouTube URL for the {source_type.lower()}"
        )
        
        if source_url and validate_youtube_url(source_url):
            st.success("✅ Valid URL")
        elif source_url:
            st.error("❌ Invalid URL format")
    
    with col2:
        st.subheader("⚙️ Extraction Settings")
        
        audio_quality = st.selectbox(
            "Audio Quality:",
            ["Best Available", "192 kbps", "128 kbps", "96 kbps"],
            help="Choose audio quality for extraction"
        )
        
        output_format = st.selectbox(
            "Output Format:",
            ["WAV", "MP3", "FLAC"],
            help="Choose output audio format"
        )
        
        segment_extraction = st.checkbox(
            "Extract Segments",
            value=True,
            help="Split long audio into segments"
        )
        
        if segment_extraction:
            segment_length = st.slider(
                "Segment Length (seconds)",
                min_value=10,
                max_value=180,
                value=30
            )
    
    # Advanced options
    with st.expander("🔧 Advanced Options"):
        col1, col2 = st.columns(2)
        
        with col1:
            noise_reduction = st.checkbox("Apply Noise Reduction", value=True)
            normalize_audio = st.checkbox("Normalize Audio Levels", value=True)
            remove_silence = st.checkbox("Remove Long Silences", value=True)
        
        with col2:
            extract_metadata = st.checkbox("Extract Metadata", value=True)
            create_transcript = st.checkbox("Create Transcript Files", value=False)
            auto_emotion_tag = st.checkbox("Auto-tag Emotions", value=True)
    
    # Extraction button
    if st.button("🎵 Start Audio Extraction", type="primary", disabled=not source_url):
        if source_url and validate_youtube_url(source_url):
            extract_audio_from_source(source_url, source_type, locals())
        else:
            st.error("Please provide a valid YouTube URL")

def extract_audio_from_source(source_url, source_type, settings):
    """Extract audio from YouTube source with specified settings"""
    
    with st.spinner(f"Extracting audio from {source_type.lower()}..."):
        try:
            if source_type == "Single Video":
                # Extract single video
                audio_path, video_info = st.session_state.youtube_extractor.extract_audio(source_url)
                
                if audio_path:
                    process_extracted_audio(audio_path, video_info, settings)
                else:
                    st.error("Failed to extract audio")
            
            elif source_type in ["Playlist", "Channel Videos"]:
                # Extract multiple videos
                st.info("Multi-video extraction functionality would be implemented here")
                # This would involve getting video list and processing each one
            
        except Exception as e:
            st.error(f"Error during audio extraction: {str(e)}")

def process_extracted_audio(audio_path, video_info, settings):
    """Process extracted audio with specified settings"""
    
    st.success("✅ Audio extracted successfully!")
    st.audio(audio_path)
    
    # Apply processing options
    processed_segments = []
    
    if settings.get('segment_extraction', True):
        segment_length = settings.get('segment_length', 30)
        
        with st.spinner("Creating audio segments..."):
            segments = st.session_state.youtube_extractor.extract_segments(
                audio_path, segment_length
            )
            
            for i, segment in enumerate(segments):
                # Apply audio processing
                processed_path = apply_audio_processing(
                    segment['path'],
                    settings.get('noise_reduction', True),
                    settings.get('normalize_audio', True),
                    settings.get('remove_silence', True)
                )
                
                segment_info = {
                    'index': i + 1,
                    'path': processed_path,
                    'start_time': segment['start_time'],
                    'duration': segment['duration'],
                    'original_video': video_info.get('title', 'Unknown')
                }
                
                # Auto-tag emotions if enabled
                if settings.get('auto_emotion_tag', True):
                    segment_info['emotion'] = analyze_segment_emotion(processed_path)
                
                processed_segments.append(segment_info)
        
        # Display processed segments
        display_processed_segments(processed_segments, video_info)
    
    else:
        # Process entire audio
        processed_path = apply_audio_processing(
            audio_path,
            settings.get('noise_reduction', True),
            settings.get('normalize_audio', True),
            settings.get('remove_silence', True)
        )
        
        st.success("✅ Audio processed successfully!")
        st.audio(processed_path)
        
        # Download option
        with open(processed_path, 'rb') as f:
            audio_bytes = f.read()
        
        filename = f"extracted_audio_{int(time.time())}.{settings.get('output_format', 'wav').lower()}"
        st.download_button(
            "📥 Download Processed Audio",
            data=audio_bytes,
            file_name=filename,
            mime=f"audio/{settings.get('output_format', 'wav').lower()}"
        )

def apply_audio_processing(audio_path, noise_reduction, normalize, remove_silence):
    """Apply audio processing steps"""
    try:
        # Load audio
        audio, sr = st.session_state.audio_processor.load_audio(audio_path)
        
        if audio is None:
            return audio_path
        
        # Apply processing
        if remove_silence or normalize:
            audio = st.session_state.audio_processor.preprocess_audio(audio, sr)
        
        # Save processed audio
        output_path = audio_path.replace('.wav', '_processed.wav')
        st.session_state.audio_processor.save_audio(audio, sr, output_path)
        
        return output_path
        
    except Exception as e:
        st.error(f"Error in audio processing: {str(e)}")
        return audio_path

def analyze_segment_emotion(audio_path):
    """Analyze emotion from audio segment"""
    try:
        # Load and analyze audio
        audio, sr = st.session_state.audio_processor.load_audio(audio_path)
        emotion_features = st.session_state.audio_processor.analyze_emotion_features(audio, sr)
        
        # Simple emotion classification based on audio features
        if emotion_features.get('energy_mean', 0) > 0.15:
            if emotion_features.get('pitch_mean', 100) > 150:
                return 'hasya'  # High energy + high pitch = laughter/joy
            else:
                return 'raudra'  # High energy + normal pitch = anger
        elif emotion_features.get('energy_mean', 0) < 0.05:
            return 'karuna'  # Low energy = sadness
        elif emotion_features.get('pitch_range', 50) > 80:
            return 'adbutha'  # Wide pitch range = wonder
        else:
            return 'shantha'  # Default = peace
            
    except Exception:
        return 'shantha'  # Default emotion

def display_processed_segments(segments, video_info):
    """Display processed audio segments"""
    st.subheader("🎵 Processed Audio Segments")
    
    # Create DataFrame for segments
    segments_data = []
    for segment in segments:
        segments_data.append({
            'Segment': segment['index'],
            'Start Time': f"{segment['start_time']:.1f}s",
            'Duration': f"{segment['duration']:.1f}s",
            'Emotion': NAVARASA_EMOTIONS[segment.get('emotion', 'shantha')]['telugu'],
            'Path': segment['path']
        })
    
    df = pd.DataFrame(segments_data)
    st.dataframe(df[['Segment', 'Start Time', 'Duration', 'Emotion']], use_column_width=True)
    
    # Individual segment players
    for i, segment in enumerate(segments[:5]):  # Show first 5 segments
        with st.expander(f"🎵 Segment {segment['index']} - {segment['start_time']:.1f}s to {segment['start_time'] + segment['duration']:.1f}s"):
            st.audio(segment['path'])
            
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Detected Emotion**: {NAVARASA_EMOTIONS[segment.get('emotion', 'shantha')]['telugu']}")
            with col2:
                if st.button(f"📥 Download Segment {segment['index']}", key=f"download_segment_{i}"):
                    with open(segment['path'], 'rb') as f:
                        audio_bytes = f.read()
                    
                    filename = f"segment_{segment['index']}_{int(time.time())}.wav"
                    st.download_button(
                        f"Download Segment {segment['index']}",
                        data=audio_bytes,
                        file_name=filename,
                        mime="audio/wav",
                        key=f"download_btn_{i}"
                    )
    
    # Batch download option
    if len(segments) > 1:
        if st.button("📦 Download All Segments (ZIP)"):
            create_segments_zip(segments, video_info.get('title', 'video'))

def create_segments_zip(segments, video_title):
    """Create zip file with all segments"""
    import zipfile
    import io
    
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w') as zip_file:
        for segment in segments:
            if os.path.exists(segment['path']):
                filename = f"segment_{segment['index']:02d}_{segment['emotion']}.wav"
                zip_file.write(segment['path'], filename)
    
    zip_buffer.seek(0)
    
    safe_title = "".join(c for c in video_title if c.isalnum() or c in (' ', '-', '_')).rstrip()[:50]
    filename = f"{safe_title}_segments_{int(time.time())}.zip"
    
    st.download_button(
        label="📥 Download Segments ZIP",
        data=zip_buffer.getvalue(),
        file_name=filename,
        mime="application/zip"
    )

def style_comparison_tab():
    st.header("📊 Narration Style Comparison")
    st.markdown("Compare narration styles across different videos or channels")
    
    # Load saved analyses
    st.subheader("📁 Saved Analyses")
    
    # In a real implementation, this would load from a database or file system
    saved_analyses = get_saved_analyses()
    
    if saved_analyses:
        display_saved_analyses(saved_analyses)
        
        # Comparison options
        st.subheader("🔍 Style Comparison")
        
        analyses_to_compare = st.multiselect(
            "Select analyses to compare:",
            options=range(len(saved_analyses)),
            format_func=lambda x: f"{saved_analyses[x]['title']} ({saved_analyses[x]['channel']})",
            default=list(range(min(2, len(saved_analyses))))
        )
        
        if len(analyses_to_compare) >= 2:
            comparison_type = st.selectbox(
                "Comparison Type:",
                ["Emotion Distribution", "Prosody Patterns", "Speaking Pace", "All Metrics"]
            )
            
            if st.button("📊 Compare Styles", type="primary"):
                perform_style_comparison(
                    [saved_analyses[i] for i in analyses_to_compare],
                    comparison_type
                )
        else:
            st.info("Select at least 2 analyses to compare")
    
    else:
        st.info("No saved analyses found. Analyze some videos first to enable comparisons.")
        
        if st.button("🎬 Go to Video Analysis"):
            st.switch_page("pages/4_YouTube_Analysis.py")

def get_saved_analyses():
    """Get saved analysis results (mock data for demonstration)"""
    # In a real implementation, this would load from persistent storage
    return [
        {
            'id': 1,
            'title': 'రాజకీయ వార్త',
            'channel': 'TeluguNews24',
            'duration': 120,
            'emotions': {'raudra': 0.4, 'veera': 0.3, 'shantha': 0.3},
            'pace': 'fast',
            'pitch_range': 'wide',
            'analysis_date': '2024-01-15'
        },
        {
            'id': 2,
            'title': 'వైజ్ఞానిక వివరణ',
            'channel': 'TeluguScience',
            'duration': 180,
            'emotions': {'adbutha': 0.5, 'shantha': 0.4, 'hasya': 0.1},
            'pace': 'medium',
            'pitch_range': 'medium',
            'analysis_date': '2024-01-14'
        }
    ]

def display_saved_analyses(analyses):
    """Display saved analyses in a table"""
    df = pd.DataFrame(analyses)
    
    # Format the dataframe for display
    display_df = df[['title', 'channel', 'duration', 'pace', 'pitch_range', 'analysis_date']].rename(columns={
        'title': 'Video Title',
        'channel': 'Channel',
        'duration': 'Duration (s)',
        'pace': 'Speaking Pace',
        'pitch_range': 'Pitch Range',
        'analysis_date': 'Analysis Date'
    })
    
    st.dataframe(display_df, use_column_width=True)

def perform_style_comparison(analyses, comparison_type):
    """Perform style comparison between analyses"""
    st.subheader(f"📊 {comparison_type} Comparison")
    
    if comparison_type == "Emotion Distribution":
        # Create emotion comparison chart
        emotion_data = {}
        for analysis in analyses:
            emotions = analysis.get('emotions', {})
            for emotion, value in emotions.items():
                if emotion not in emotion_data:
                    emotion_data[emotion] = []
                emotion_data[emotion].append(value)
        
        # Display as bar chart
        import pandas as pd
        emotions_df = pd.DataFrame(emotion_data, index=[a['title'][:20] + '...' for a in analyses])
        st.bar_chart(emotions_df)
        
        # Analysis insights
        st.subheader("🔍 Insights")
        for analysis in analyses:
            dominant_emotion = max(analysis.get('emotions', {}).items(), key=lambda x: x[1])
            st.write(f"**{analysis['title'][:30]}...**: Dominant emotion is {NAVARASA_EMOTIONS.get(dominant_emotion[0], {'telugu': dominant_emotion[0]})['telugu']} ({dominant_emotion[1]:.1%})")
    
    elif comparison_type == "Speaking Pace":
        st.subheader("🗣️ Speaking Pace Comparison")
        
        pace_data = []
        for analysis in analyses:
            pace_data.append({
                'Video': analysis['title'][:30] + '...',
                'Pace': analysis.get('pace', 'medium'),
                'Duration': analysis.get('duration', 0)
            })
        
        pace_df = pd.DataFrame(pace_data)
        st.dataframe(pace_df)
        
        # Pace distribution
        pace_counts = pace_df['Pace'].value_counts()
        st.bar_chart(pace_counts)
    
    elif comparison_type == "All Metrics":
        st.subheader("📈 Comprehensive Comparison")
        
        # Create comprehensive comparison table
        comparison_data = []
        for analysis in analyses:
            emotions = analysis.get('emotions', {})
            dominant_emotion = max(emotions.items(), key=lambda x: x[1]) if emotions else ('shantha', 0)
            
            comparison_data.append({
                'Video': analysis['title'][:40] + '...',
                'Channel': analysis['channel'],
                'Duration': f"{analysis.get('duration', 0)}s",
                'Pace': analysis.get('pace', 'medium'),
                'Pitch Range': analysis.get('pitch_range', 'medium'),
                'Dominant Emotion': NAVARASA_EMOTIONS.get(dominant_emotion[0], {'telugu': dominant_emotion[0]})['telugu'],
                'Emotion Strength': f"{dominant_emotion[1]:.1%}"
            })
        
        comparison_df = pd.DataFrame(comparison_data)
        st.dataframe(comparison_df, use_column_width=True)
        
        # Generate insights
        st.subheader("💡 Style Insights")
        
        # Pace analysis
        paces = [analysis.get('pace', 'medium') for analysis in analyses]
        pace_variety = len(set(paces))
        st.write(f"**Speaking Pace Variety**: {pace_variety} different pace{'s' if pace_variety > 1 else ''} detected")
        
        # Emotion analysis
        all_emotions = []
        for analysis in analyses:
            emotions = analysis.get('emotions', {})
            if emotions:
                dominant = max(emotions.items(), key=lambda x: x[1])[0]
                all_emotions.append(dominant)
        
        emotion_variety = len(set(all_emotions))
        st.write(f"**Emotional Variety**: {emotion_variety} different dominant emotion{'s' if emotion_variety > 1 else ''}")
        
        # Recommendations
        st.subheader("📋 Style Recommendations")
        if pace_variety == 1:
            st.info("💡 Consider varying speaking pace for more dynamic narration")
        if emotion_variety == 1:
            st.info("💡 Experiment with different emotional expressions to engage audience")
        if len(analyses) >= 3:
            st.success("✅ Good variety in narration styles detected!")

def perform_audio_analysis(audio_path, analyze_emotion, analyze_prosody, analyze_pace):
    """Perform comprehensive audio analysis"""
    try:
        # Load audio
        audio, sr = st.session_state.audio_processor.load_audio(audio_path)
        
        if audio is None:
            return {}
        
        analysis_results = {}
        
        # Basic audio features
        features = st.session_state.audio_processor.extract_features(audio, sr)
        if features:
            analysis_results['duration'] = features['duration']
            analysis_results['rms_mean'] = features['rms'].mean()
            analysis_results['spectral_centroid'] = features['spectral_centroid'].mean()
            analysis_results['zero_crossing_rate'] = features['zero_crossing_rate'].mean()
        
        # Emotion analysis
        if analyze_emotion:
            emotion_features = st.session_state.audio_processor.analyze_emotion_features(audio, sr)
            analysis_results['emotion_features'] = emotion_features
            analysis_results['detected_emotion'] = analyze_segment_emotion(audio_path)
        
        # Prosody analysis
        if analyze_prosody:
            analysis_results['prosody'] = {
                'pitch_variability': emotion_features.get('pitch_std', 0) if analyze_emotion else 0,
                'energy_variability': emotion_features.get('energy_std', 0) if analyze_emotion else 0
            }
        
        # Pace analysis
        if analyze_pace:
            tempo = emotion_features.get('tempo', 120) if analyze_emotion else 120
            if tempo > 140:
                pace = 'fast'
            elif tempo < 100:
                pace = 'slow'
            else:
                pace = 'medium'
            analysis_results['speaking_pace'] = pace
            analysis_results['tempo'] = tempo
        
        return analysis_results
        
    except Exception as e:
        st.error(f"Error in audio analysis: {str(e)}")
        return {}

def display_analysis_results(analysis_results, video_title):
    """Display analysis results in formatted sections"""
    st.subheader("📊 Analysis Results")
    
    # Basic metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        duration = analysis_results.get('duration', 0)
        st.metric("Duration", f"{duration:.1f}s")
    
    with col2:
        pace = analysis_results.get('speaking_pace', 'medium')
        st.metric("Speaking Pace", pace.title())
    
    with col3:
        emotion = analysis_results.get('detected_emotion', 'shantha')
        emotion_name = NAVARASA_EMOTIONS[emotion]['telugu']
        st.metric("Dominant Emotion", emotion_name)
    
    with col4:
        tempo = analysis_results.get('tempo', 0)
        st.metric("Speech Tempo", f"{tempo:.0f} BPM")
    
    # Detailed analysis
    with st.expander("🔍 Detailed Analysis"):
        # Audio quality metrics
        if 'rms_mean' in analysis_results:
            st.write(f"**Audio Level**: {analysis_results['rms_mean']:.4f}")
        
        if 'spectral_centroid' in analysis_results:
            st.write(f"**Voice Brightness**: {analysis_results['spectral_centroid']:.1f} Hz")
        
        # Prosody information
        prosody = analysis_results.get('prosody', {})
        if prosody:
            st.write("**Prosody Analysis**:")
            st.write(f"- Pitch Variability: {prosody.get('pitch_variability', 0):.2f}")
            st.write(f"- Energy Variability: {prosody.get('energy_variability', 0):.2f}")
        
        # Emotion features
        emotion_features = analysis_results.get('emotion_features', {})
        if emotion_features:
            st.write("**Emotion Indicators**:")
            if 'pitch_mean' in emotion_features:
                st.write(f"- Average Pitch: {emotion_features['pitch_mean']:.1f} Hz")
            if 'energy_mean' in emotion_features:
                st.write(f"- Average Energy: {emotion_features['energy_mean']:.4f}")

def save_analysis_results(video_info, analysis_results, audio_path):
    """Save analysis results for future comparison"""
    try:
        # Create analysis record
        analysis_record = {
            'video_info': video_info,
            'analysis_results': analysis_results,
            'audio_path': audio_path,
            'timestamp': time.time(),
            'date': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        # Save to session state (in real implementation, save to database/file)
        if 'saved_analyses' not in st.session_state:
            st.session_state.saved_analyses = []
        
        st.session_state.saved_analyses.append(analysis_record)
        st.success("✅ Analysis results saved for future comparison")
        
    except Exception as e:
        st.error(f"Error saving analysis results: {str(e)}")

def format_duration(seconds):
    """Format duration in seconds to readable format"""
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        minutes = seconds // 60
        secs = seconds % 60
        return f"{minutes}m {secs}s"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        return f"{hours}h {minutes}m"

def format_upload_date(date_str):
    """Format upload date string"""
    if len(date_str) == 8:  # YYYYMMDD format
        year = date_str[:4]
        month = date_str[4:6]
        day = date_str[6:8]
        return f"{day}/{month}/{year}"
    return date_str

if __name__ == "__main__":
    main()
