import streamlit as st
import pandas as pd
import os
from pathlib import Path
import json
import tempfile

# Add the parent directory to Python path
import sys
sys.path.append(str(Path(__file__).parent.parent))

from utils.dataset_handler import TeluguDatasetHandler
from utils.audio_processor import AudioProcessor
from config.settings import AUDIO_CONFIG

st.set_page_config(
    page_title="Dataset Management - Telugu TTS",
    page_icon="📚",
    layout="wide"
)

def main():
    st.title("📚 Dataset Management")
    st.markdown("Upload, process, and manage Telugu audio datasets for voice synthesis training")

    # Initialize handlers
    dataset_handler = TeluguDatasetHandler()
    audio_processor = AudioProcessor()

    # Sidebar for dataset selection
    st.sidebar.title("Dataset Operations")
    operation = st.sidebar.radio(
        "Select Operation",
        ["Upload Dataset", "Load HuggingFace Dataset", "View Existing Datasets", "Dataset Statistics"]
    )

    if operation == "Upload Dataset":
        upload_dataset_section(dataset_handler, audio_processor)
    elif operation == "Load HuggingFace Dataset":
        load_hf_dataset_section(dataset_handler)
    elif operation == "View Existing Datasets":
        view_datasets_section(dataset_handler)
    elif operation == "Dataset Statistics":
        dataset_statistics_section(dataset_handler)

def upload_dataset_section(dataset_handler, audio_processor):
    st.header("📤 Upload Telugu Dataset")

    st.markdown("""
    ### Supported Formats:
    - **Audio Files**: .wav, .mp3, .m4a, .flac
    - **Transcript Files**: .txt (same filename as audio)
    - **Metadata**: .json with audio paths and transcripts

    ### Upload Methods:
    """)

    upload_method = st.radio(
        "Choose upload method:",
        ["Individual Files", "Batch Upload", "JSON Metadata"]
    )

    if upload_method == "Individual Files":
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("🎵 Audio Files")
            audio_files = st.file_uploader(
                "Upload audio files",
                type=['wav', 'mp3', 'm4a', 'flac'],
                accept_multiple_files=True,
                help="Upload Telugu audio files for training"
            )

        with col2:
            st.subheader("📝 Transcript Files")
            transcript_files = st.file_uploader(
                "Upload transcript files (.txt)",
                type=['txt'],
                accept_multiple_files=True,
                help="Upload corresponding transcripts (same filename as audio)"
            )

        if audio_files:
            st.subheader("Audio File Analysis")
            st.info("📊 Analyzing uploaded audio files...")

            for audio_file in audio_files:
                with st.expander(f"🎵 {audio_file.name}"):
                    try:
                        # Validate audio file
                        is_valid, message = audio_processor.validate_audio_file(audio_file)

                        if is_valid:
                            st.success(f"✓ {message}")

                            # Show basic file info first
                            file_size_mb = audio_file.size / (1024 * 1024)
                            st.write(f"**File Size:** {file_size_mb:.2f} MB")

                            # Create temporary file for analysis
                            with tempfile.NamedTemporaryFile(suffix=Path(audio_file.name).suffix, delete=False) as tmp_file:
                                tmp_file.write(audio_file.read())
                                tmp_file.flush()

                                try:
                                    # Load and analyze audio
                                    audio, sr = audio_processor.load_audio(tmp_file.name)
                                    if audio is not None:
                                        duration = len(audio) / sr

                                        col_a, col_b, col_c = st.columns(3)
                                        with col_a:
                                            st.metric("Duration", f"{duration:.2f}s")
                                        with col_b:
                                            st.metric("Sample Rate", f"{sr} Hz")
                                        with col_c:
                                            st.metric("Channels", "1 (Mono)")

                                        # Extract features
                                        features = audio_processor.extract_features(audio, sr)
                                        if features:
                                            st.write("**Audio Features:**")
                                            st.write(f"- RMS Energy: {features['rms'].mean():.4f}")
                                            st.write(f"- Spectral Centroid: {features['spectral_centroid'].mean():.2f} Hz")
                                            st.write(f"- Zero Crossing Rate: {features['zero_crossing_rate'].mean():.4f}")

                                            if not pd.isna(features['pitch_mean']):
                                                st.write(f"- Average Pitch: {features['pitch_mean']:.2f} Hz")
                                        else:
                                            st.warning("Could not extract audio features")
                                    else:
                                        st.error("Failed to load audio file")
                                except Exception as e:
                                    st.error(f"Error analyzing audio: {str(e)}")
                                finally:
                                    # Clean up temporary file
                                    try:
                                        os.unlink(tmp_file.name)
                                    except:
                                        pass
                        else:
                            st.error(f"❌ {message}")
                    except Exception as e:
                        st.error(f"Error processing file {audio_file.name}: {str(e)}")

        # Process uploaded files
        if st.button("Process Uploaded Files", type="primary"):
            if audio_files:
                all_files = list(audio_files)
                if transcript_files:
                    all_files.extend(transcript_files)

                with st.spinner("Processing uploaded files..."):
                    processed_df = dataset_handler.process_uploaded_dataset(all_files)

                    if processed_df is not None:
                        st.success("Files processed successfully!")
                        st.dataframe(processed_df)

                        # Validation
                        issues = dataset_handler.validate_dataset(processed_df)
                        if issues:
                            st.warning("Dataset validation issues found:")
                            for issue in issues:
                                st.write(f"- {issue}")
                        else:
                            st.success("✓ Dataset validation passed!")
            else:
                st.error("Please upload at least one audio file")

    elif upload_method == "Batch Upload":
        st.subheader("📦 Batch Upload")
        st.info("Upload multiple files at once. Ensure audio and transcript files have matching names.")

        uploaded_files = st.file_uploader(
            "Upload files",
            type=['wav', 'mp3', 'm4a', 'flac', 'txt'],
            accept_multiple_files=True,
            help="Upload audio files and their corresponding transcript files"
        )

        if uploaded_files:
            st.write(f"**{len(uploaded_files)} files uploaded**")

            # Organize files
            audio_files = [f for f in uploaded_files if f.name.split('.')[-1].lower() in ['wav', 'mp3', 'm4a', 'flac']]
            text_files = [f for f in uploaded_files if f.name.endswith('.txt')]

            col1, col2 = st.columns(2)
            with col1:
                st.metric("Audio Files", len(audio_files))
            with col2:
                st.metric("Transcript Files", len(text_files))

            if st.button("Process Batch Upload", type="primary"):
                with st.spinner("Processing batch upload..."):
                    processed_df = dataset_handler.process_uploaded_dataset(uploaded_files)

                    if processed_df is not None:
                        st.success("Batch processing completed!")
                        st.dataframe(processed_df)

    elif upload_method == "JSON Metadata":
        st.subheader("📋 JSON Metadata Upload")
        st.markdown("""
        Upload a JSON file containing dataset metadata. Format:
        ```json
        [
            {
                "audio_path": "path/to/audio1.wav",
                "transcript": "తెలుగు టెక్స్ట్ 1",
                "emotion": "shantha",
                "duration": 3.5
            },
            {
                "audio_path": "path/to/audio2.wav",
                "transcript": "తెలుగు టెక్స్ట్ 2",
                "emotion": "hasya",
                "duration": 4.2
            }
        ]
        """)

        json_file = st.file_uploader(
            "Upload JSON metadata file",
            type=['json'],
            help="Upload a JSON file with dataset metadata"
        )

        if json_file is not None:
            try:
                metadata = json.load(json_file)
                st.success("JSON file loaded successfully!")
                st.json(metadata)

                # Convert to DataFrame for processing
                df = pd.DataFrame(metadata)
                st.dataframe(df)

                if st.button("Process JSON Dataset", type="primary"):
                    with st.spinner("Processing JSON dataset..."):
                        # Validate and process the dataset
                        issues = dataset_handler.validate_dataset(df)
                        if issues:
                            st.warning("Dataset validation issues found:")
                            for issue in issues:
                                st.write(f"- {issue}")
                        else:
                            st.success("✓ Dataset validation passed!")
                            st.success("JSON dataset processed successfully!")

            except json.JSONDecodeError:
                st.error("Invalid JSON file format")
            except Exception as e:
                st.error(f"Error processing JSON file: {str(e)}")

def load_hf_dataset_section(dataset_handler):
    st.header("🤗 Load HuggingFace Dataset")

    st.markdown("""
    Load pre-processed Telugu datasets from HuggingFace Hub.
    """)

    dataset_name = st.text_input(
        "Dataset Name",
        placeholder="e.g., google/fleurs",
        help="Enter the HuggingFace dataset name"
    )

    if st.button("Load Dataset", type="primary"):
        if dataset_name:
            with st.spinner(f"Loading {dataset_name}..."):
                df = dataset_handler.load_huggingface_dataset(dataset_name)

                if df is not None:
                    st.success(f"Dataset '{dataset_name}' loaded successfully!")
                    st.dataframe(df.head())

                    # Show basic statistics
                    st.subheader("Dataset Statistics")
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Total Samples", len(df))
                    with col2:
                        st.metric("Languages", df['language'].nunique() if 'language' in df.columns else "N/A")
                    with col3:
                        st.metric("Emotions", df['emotion'].nunique() if 'emotion' in df.columns else "N/A")
                else:
                    st.error("Failed to load dataset")
        else:
            st.error("Please enter a dataset name")

def view_datasets_section(dataset_handler):
    st.header("📊 View Existing Datasets")

    st.markdown("""
    View and manage datasets stored in the data directory.
    """)

    # List available datasets
    data_dir = dataset_handler.data_dir
    if data_dir.exists():
        files = list(data_dir.glob("*.csv")) + list(data_dir.glob("*.json"))

        if files:
            st.subheader("Available Datasets")

            for file_path in files:
                with st.expander(f"📄 {file_path.name}"):
                    try:
                        if file_path.suffix == '.csv':
                            df = pd.read_csv(file_path)
                        elif file_path.suffix == '.json':
                            df = pd.read_json(file_path)

                        st.dataframe(df.head())

                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Rows", len(df))
                        with col2:
                            st.metric("Columns", len(df.columns))
                        with col3:
                            file_size = file_path.stat().st_size / 1024
                            st.metric("Size", f"{file_size:.1f} KB")

                    except Exception as e:
                        st.error(f"Error loading {file_path.name}: {str(e)}")
        else:
            st.info("No datasets found in the data directory")
    else:
        st.error("Data directory not found")

def dataset_statistics_section(dataset_handler):
    st.header("📈 Dataset Statistics")

    st.markdown("""
    Analyze and visualize dataset statistics.
    """)

    # Load a dataset for analysis
    data_dir = dataset_handler.data_dir
    if data_dir.exists():
        files = list(data_dir.glob("*.csv")) + list(data_dir.glob("*.json"))

        if files:
            selected_file = st.selectbox(
                "Select Dataset",
                [f.name for f in files]
            )

            if selected_file:
                file_path = data_dir / selected_file

                try:
                    if file_path.suffix == '.csv':
                        df = pd.read_csv(file_path)
                    elif file_path.suffix == '.json':
                        df = pd.read_json(file_path)

                    # Calculate statistics
                    stats = dataset_handler.calculate_dataset_statistics(df)

                    if stats:
                        st.subheader("📊 Dataset Overview")

                        # Basic metrics
                        col1, col2, col3, col4 = st.columns(4)
                        with col1:
                            st.metric("Total Samples", stats.get('total_samples', 0))
                        with col2:
                            st.metric("Total Duration", f"{stats.get('total_duration', 0):.1f}h" if 'total_duration' in stats else "N/A")
                        with col3:
                            st.metric("Avg Duration", f"{stats.get('avg_duration', 0):.2f}s" if 'avg_duration' in stats else "N/A")
                        with col4:
                            st.metric("Languages", len(stats.get('languages', {})))

                        # Detailed statistics
                        if 'emotions' in stats:
                            st.subheader("🎭 Emotion Distribution")
                            emotion_df = pd.DataFrame.from_dict(stats['emotions'], orient='index', columns=['Count'])
                            st.bar_chart(emotion_df)

                        if 'languages' in stats:
                            st.subheader("🌍 Language Distribution")
                            lang_df = pd.DataFrame.from_dict(stats['languages'], orient='index', columns=['Count'])
                            st.bar_chart(lang_df)

                        # Text statistics
                        if 'total_words' in stats:
                            st.subheader("📝 Text Statistics")
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric("Total Words", stats.get('total_words', 0))
                            with col2:
                                st.metric("Avg Words/Sample", f"{stats.get('avg_words_per_sample', 0):.1f}")
                            with col3:
                                st.metric("Total Characters", stats.get('total_characters', 0))

                    else:
                        st.error("Could not calculate statistics")

                except Exception as e:
                    st.error(f"Error analyzing dataset: {str(e)}")
        else:
            st.info("No datasets available for analysis")
    else:
        st.error("Data directory not found")

if __name__ == "__main__":
    main()
