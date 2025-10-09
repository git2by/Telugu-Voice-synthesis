import os
import pandas as pd
import streamlit as st
from pathlib import Path
from config.settings import DATA_DIR
import json

class TeluguDatasetHandler:
    def __init__(self):
        self.data_dir = DATA_DIR
        
        # Ensure directories exist
        self.data_dir.mkdir(exist_ok=True)
    
    def load_huggingface_dataset(self, dataset_name=None):
        """Load Telugu dataset from HuggingFace"""
        try:
            from datasets import load_dataset
            
            if dataset_name is None:
                dataset_name = 'Telugu-LLM-Labs/telugu_all_books'
            
            dataset = load_dataset(dataset_name, cache_dir=str(self.data_dir / 'huggingface'))
            
            # Convert to pandas DataFrame for compatibility
            if 'train' in dataset:
                df_train = dataset['train'].to_pandas()
                df_val = dataset['validation'].to_pandas() if 'validation' in dataset else None
                
                if df_val is not None:
                    df = pd.concat([df_train, df_val], ignore_index=True)
                else:
                    df = df_train
                
                # Add default emotion column if missing
                if 'emotion' not in df.columns:
                    df['emotion'] = 'shantha'
                
                return df
            else:
                return dataset.to_pandas()
            
        except ImportError:
            st.warning("HuggingFace datasets library not installed. Please install with `pip install datasets` or upload custom datasets.")
            return None
        except Exception as e:
            st.error(f"Error loading dataset: {str(e)}")
            return None
    
    def process_uploaded_dataset(self, uploaded_files):
        """Process uploaded audio and transcript files"""
        try:
            dataset_entries = []
            transcripts = {}
            
            # First, collect all transcript files content
            for uploaded_file in uploaded_files:
                file_extension = Path(uploaded_file.name).suffix.lower()
                if file_extension == '.txt':
                    transcripts[uploaded_file.name] = uploaded_file.read().decode('utf-8').strip()
            
            for uploaded_file in uploaded_files:
                file_path = self.data_dir / uploaded_file.name
                
                # Save uploaded file
                with open(file_path, 'wb') as f:
                    f.write(uploaded_file.read())
                
                # Determine file type
                file_extension = file_path.suffix.lower()
                
                if file_extension in ['.wav', '.mp3', '.m4a', '.flac']:
                    # Audio file
                    transcript_name = file_path.with_suffix('.txt').name
                    transcript = transcripts.get(transcript_name, "")
                    
                    dataset_entries.append({
                        'audio_path': str(file_path),
                        'transcript': transcript,
                        'filename': uploaded_file.name,
                        'duration': self._get_audio_duration(file_path),
                        'language': 'te'
                    })
                
                elif file_extension == '.json':
                    # JSON metadata file
                    with open(file_path, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                    
                    if isinstance(metadata, list):
                        for entry in metadata:
                            if 'audio_path' in entry and 'transcript' in entry:
                                dataset_entries.append({
                                    'audio_path': entry['audio_path'],
                                    'transcript': entry['transcript'],
                                    'filename': entry.get('filename', ''),
                                    'duration': entry.get('duration', 0),
                                    'language': entry.get('language', 'te'),
                                    'emotion': entry.get('emotion', 'shantha')
                                })
            
            if dataset_entries:
                # Create DataFrame
                df = pd.DataFrame(dataset_entries)
                
                # Save processed dataset
                dataset_path = self.data_dir / 'processed_dataset.csv'
                df.to_csv(dataset_path, index=False, encoding='utf-8')
                
                st.success(f"Processed {len(dataset_entries)} dataset entries")
                return df
            else:
                st.warning("No valid dataset entries found")
                return None
                
        except Exception as e:
            st.error(f"Error processing uploaded dataset: {str(e)}")
            return None
    
    def _get_audio_duration(self, file_path):
        """Get duration of audio file"""
        try:
            import librosa
            audio, sr = librosa.load(file_path, sr=None)
            return len(audio) / sr
        except:
            return 0.0
    
    def create_training_dataset(self, df, test_split=0.1):
        """Create training and validation datasets"""
        try:
            # Split data
            train_size = int(len(df) * (1 - test_split))
            train_df = df[:train_size]
            val_df = df[train_size:]
            
            # Save datasets as CSV
            dataset_path = self.data_dir / 'training_dataset'
            dataset_path.mkdir(exist_ok=True)
            
            train_df.to_csv(dataset_path / 'train.csv', index=False)
            val_df.to_csv(dataset_path / 'validation.csv', index=False)
            
            dataset_dict = {
                'train': train_df,
                'validation': val_df
            }
            
            return dataset_dict
            
        except Exception as e:
            st.error(f"Error creating training dataset: {str(e)}")
            return None
    
    def load_saved_dataset(self, dataset_name='training_dataset'):
        """Load previously saved dataset"""
        try:
            dataset_path = self.data_dir / dataset_name
            if dataset_path.exists():
                train_path = dataset_path / 'train.csv'
                val_path = dataset_path / 'validation.csv'
                
                dataset_dict = {}
                if train_path.exists():
                    dataset_dict['train'] = pd.read_csv(train_path)
                if val_path.exists():
                    dataset_dict['validation'] = pd.read_csv(val_path)
                
                return dataset_dict if dataset_dict else None
            else:
                st.warning(f"Dataset {dataset_name} not found")
                return None
        except Exception as e:
            st.error(f"Error loading saved dataset: {str(e)}")
            return None
    
    def validate_dataset(self, df):
        """Validate dataset for TTS training"""
        issues = []
        
        # Check required columns
        required_columns = ['audio_path', 'transcript']
        for col in required_columns:
            if col not in df.columns:
                issues.append(f"Missing required column: {col}")
        
        # Check file existence
        missing_files = 0
        for idx, row in df.iterrows():
            if not os.path.exists(row['audio_path']):
                missing_files += 1
        
        if missing_files > 0:
            issues.append(f"{missing_files} audio files not found")
        
        # Check transcript quality
        empty_transcripts = df['transcript'].isnull().sum() + (df['transcript'] == '').sum()
        if empty_transcripts > 0:
            issues.append(f"{empty_transcripts} empty transcripts found")
        
        # Check duration distribution
        if 'duration' in df.columns:
            avg_duration = df['duration'].mean()
            if avg_duration < 1.0:
                issues.append("Average audio duration very short (< 1s)")
            elif avg_duration > 10.0:
                issues.append("Average audio duration very long (> 10s)")
        
        return issues
    
    def get_dataset_statistics(self, df):
        """Get statistics about the dataset"""
        try:
            stats = {}
            
            stats['total_samples'] = len(df)
            
            if 'duration' in df.columns:
                stats['total_duration'] = df['duration'].sum() / 3600  # hours
                stats['avg_duration'] = df['duration'].mean()
                stats['min_duration'] = df['duration'].min()
                stats['max_duration'] = df['duration'].max()
            
            if 'transcript' in df.columns:
                # Text statistics
                df['word_count'] = df['transcript'].str.split().str.len()
                stats['total_words'] = df['word_count'].sum()
                stats['avg_words_per_sample'] = df['word_count'].mean()
                
                # Character statistics
                df['char_count'] = df['transcript'].str.len()
                stats['total_characters'] = df['char_count'].sum()
                stats['avg_chars_per_sample'] = df['char_count'].mean()
            
            if 'language' in df.columns:
                stats['languages'] = df['language'].value_counts().to_dict()
            
            if 'emotion' in df.columns:
                stats['emotions'] = df['emotion'].value_counts().to_dict()
            
            return stats
            
        except Exception as e:
            st.error(f"Error calculating dataset statistics: {str(e)}")
            return {}
    
    def export_dataset(self, df, export_format='csv'):
        """Export dataset in different formats"""
        try:
            timestamp = pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')
            
            if export_format == 'csv':
                filename = f'telugu_dataset_{timestamp}.csv'
                output_path = self.data_dir / filename
                df.to_csv(output_path, index=False, encoding='utf-8')
                
            elif export_format == 'json':
                filename = f'telugu_dataset_{timestamp}.json'
                output_path = self.data_dir / filename
                df.to_json(output_path, orient='records', force_ascii=False, indent=2)
                
            elif export_format == 'huggingface':
                # Export as directory with CSV
                dataset_path = self.data_dir / f'hf_dataset_{timestamp}'
                dataset_path.mkdir(exist_ok=True)
                df.to_csv(dataset_path / 'data.csv', index=False)
                output_path = dataset_path
                
            return str(output_path)
            
        except Exception as e:
            st.error(f"Error exporting dataset: {str(e)}")
            return None
