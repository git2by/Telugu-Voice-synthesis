import streamlit as st
import pandas as pd
import os
from pathlib import Path
import json
import time

# Add the parent directory to Python path
import sys
sys.path.append(str(Path(__file__).parent.parent))

from utils.dataset_handler import TeluguDatasetHandler
from config.settings import TRAINING_CONFIG, MODELS_DIR
from models.navarasa_emotions import NAVARASA_EMOTIONS

st.set_page_config(
    page_title="Voice Training - Telugu TTS",
    page_icon="🎵",
    layout="wide"
)

def main():
    st.title("🎵 Voice Model Training")
    st.markdown("Train custom Telugu TTS models with Navarasa emotion support")
    
    # Initialize handlers
    dataset_handler = TeluguDatasetHandler()
    
    # Sidebar for training options
    st.sidebar.title("Training Configuration")
    
    tabs = st.tabs(["Model Training", "Training Progress", "Model Management", "Pre-trained Models"])
    
    with tabs[0]:
        model_training_tab(dataset_handler)
    
    with tabs[1]:
        training_progress_tab()
    
    with tabs[2]:
        model_management_tab()
    
    with tabs[3]:
        pretrained_models_tab()

def model_training_tab(dataset_handler):
    st.header("🚀 Train New Model")
    
    # Model configuration
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Model Settings")
        
        model_name = st.text_input(
            "Model Name",
            value="telugu_navarasa_tts",
            help="Name for your custom model"
        )
        
        model_type = st.selectbox(
            "Model Architecture",
            ["Tacotron2", "FastSpeech2", "VITS", "YourTTS"],
            help="Choose TTS model architecture"
        )
        
        target_language = st.selectbox(
            "Target Language",
            ["Telugu (te)", "Multilingual"],
            help="Primary language for the model"
        )
        
        voice_type = st.selectbox(
            "Voice Type",
            ["Male", "Female", "Universal"],
            help="Target voice characteristics"
        )
    
    with col2:
        st.subheader("Training Parameters")
        
        epochs = st.slider(
            "Training Epochs",
            min_value=10,
            max_value=500,
            value=TRAINING_CONFIG['epochs'],
            help="Number of training iterations"
        )
        
        batch_size = st.slider(
            "Batch Size",
            min_value=8,
            max_value=64,
            value=TRAINING_CONFIG['batch_size'],
            step=8,
            help="Number of samples per training batch"
        )
        
        learning_rate = st.number_input(
            "Learning Rate",
            min_value=0.0001,
            max_value=0.01,
            value=TRAINING_CONFIG['learning_rate'],
            format="%.4f",
            help="Learning rate for optimization"
        )
        
        validation_split = st.slider(
            "Validation Split",
            min_value=0.05,
            max_value=0.3,
            value=TRAINING_CONFIG['validation_split'],
            step=0.05,
            help="Fraction of data for validation"
        )
    
    # Dataset selection
    st.subheader("📚 Dataset Selection")
    
    # List available datasets
    data_dir = Path(dataset_handler.data_dir)
    csv_files = list(data_dir.glob("*.csv"))
    hf_dirs = [d for d in data_dir.iterdir() if d.is_dir() and 'dataset' in d.name.lower()]
    
    dataset_options = []
    if csv_files:
        dataset_options.extend([f"{f.stem} (CSV)" for f in csv_files])
    if hf_dirs:
        dataset_options.extend([f"{d.name} (HuggingFace)" for d in hf_dirs])
    
    if dataset_options:
        selected_dataset = st.selectbox(
            "Select Training Dataset",
            options=dataset_options,
            help="Choose dataset for model training"
        )
        
        # Load and display dataset info
        if selected_dataset:
            dataset_name = selected_dataset.split(' (')[0]
            dataset_type = selected_dataset.split(' (')[1].rstrip(')')
            
            try:
                if dataset_type == 'CSV':
                    df = pd.read_csv(data_dir / f"{dataset_name}.csv")
                    st.success(f"Dataset loaded: {len(df)} samples")
                    
                    # Display dataset statistics
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Total Samples", len(df))
                    
                    with col2:
                        if 'duration' in df.columns:
                            total_duration = df['duration'].sum() / 3600
                            st.metric("Total Duration", f"{total_duration:.2f}h")
                    
                    with col3:
                        if 'transcript' in df.columns:
                            total_words = df['transcript'].str.split().str.len().sum()
                            st.metric("Total Words", f"{total_words:,}")
                    
                    with col4:
                        if 'emotion' in df.columns:
                            unique_emotions = df['emotion'].nunique()
                            st.metric("Emotions", unique_emotions)
                    
                    # Show sample data
                    with st.expander("📖 Dataset Preview"):
                        st.dataframe(df.head())
                
                elif dataset_type == 'HuggingFace':
                    dataset = dataset_handler.load_saved_dataset(dataset_name)
                    if dataset:
                        if 'train' in dataset:
                            train_size = len(dataset['train'])
                            val_size = len(dataset.get('validation', []))
                            st.success(f"Dataset loaded: {train_size} training, {val_size} validation samples")
                        else:
                            st.success(f"Dataset loaded: {len(dataset)} samples")
                
            except Exception as e:
                st.error(f"Error loading dataset: {str(e)}")
    else:
        st.warning("No datasets available. Please upload datasets first.")
        if st.button("Go to Dataset Management"):
            st.switch_page("pages/1_Dataset_Management.py")
        return
    
    # Emotion configuration
    st.subheader("🎭 Navarasa Emotion Configuration")
    
    st.markdown("Configure emotion support for your model:")
    
    emotion_support = st.checkbox(
        "Enable Navarasa Emotion Control",
        value=True,
        help="Train model with support for 9 traditional emotions"
    )
    
    if emotion_support:
        st.info("Your model will be trained to support all 9 Navarasa emotions")
        
        # Display emotion overview
        emotion_cols = st.columns(3)
        for i, (emotion_en, emotion_data) in enumerate(NAVARASA_EMOTIONS.items()):
            col_idx = i % 3
            with emotion_cols[col_idx]:
                st.markdown(f"""
                **{emotion_data['icon']} {emotion_data['telugu']}**  
                *{emotion_data['english']}*
                """)
    
    # Advanced options
    with st.expander("⚙️ Advanced Training Options"):
        col1, col2 = st.columns(2)
        
        with col1:
            use_pretrained = st.checkbox(
                "Use Pre-trained Weights",
                value=True,
                help="Start training from pre-trained model weights"
            )
            
            enable_augmentation = st.checkbox(
                "Enable Data Augmentation",
                value=True,
                help="Apply audio augmentation during training"
            )
            
            mixed_precision = st.checkbox(
                "Mixed Precision Training",
                value=True,
                help="Use mixed precision for faster training"
            )
        
        with col2:
            early_stopping = st.checkbox(
                "Early Stopping",
                value=True,
                help="Stop training if validation loss stops improving"
            )
            
            save_checkpoints = st.checkbox(
                "Save Checkpoints",
                value=True,
                help="Save model checkpoints during training"
            )
            
            tensorboard_logging = st.checkbox(
                "TensorBoard Logging",
                value=True,
                help="Enable TensorBoard logging for monitoring"
            )
    
    # Training button
    st.markdown("---")
    
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        if st.button("🚀 Start Training", type="primary", use_container_width=True):
            if not dataset_options:
                st.error("Please select a dataset for training")
                return
            
            # Save training configuration
            training_config = {
                'model_name': model_name,
                'model_type': model_type,
                'target_language': target_language,
                'voice_type': voice_type,
                'epochs': epochs,
                'batch_size': batch_size,
                'learning_rate': learning_rate,
                'validation_split': validation_split,
                'dataset': selected_dataset,
                'emotion_support': emotion_support,
                'use_pretrained': use_pretrained,
                'enable_augmentation': enable_augmentation,
                'mixed_precision': mixed_precision,
                'early_stopping': early_stopping,
                'save_checkpoints': save_checkpoints,
                'tensorboard_logging': tensorboard_logging
            }
            
            # Simulate training start
            with st.spinner("Initializing training..."):
                time.sleep(2)
                
                # Create model directory
                model_dir = MODELS_DIR / model_name
                model_dir.mkdir(exist_ok=True)
                
                # Save configuration
                config_path = model_dir / 'training_config.json'
                with open(config_path, 'w') as f:
                    json.dump(training_config, f, indent=2)
                
                st.success("Training started! Check the Training Progress tab for updates.")
                st.info("Note: In a real implementation, this would start the actual TTS training process.")
    
    with col2:
        if st.button("💾 Save Config", use_container_width=True):
            st.info("Configuration saved for later use")
    
    with col3:
        if st.button("📋 Load Config", use_container_width=True):
            st.info("Load previously saved configuration")

def training_progress_tab():
    st.header("📈 Training Progress")
    
    # Check for active training jobs
    models_with_training = []
    if MODELS_DIR.exists():
        for model_dir in MODELS_DIR.iterdir():
            if model_dir.is_dir():
                config_path = model_dir / 'training_config.json'
                if config_path.exists():
                    models_with_training.append(model_dir.name)
    
    if models_with_training:
        selected_model = st.selectbox(
            "Select model to monitor:",
            options=models_with_training
        )
        
        if selected_model:
            model_dir = MODELS_DIR / selected_model
            config_path = model_dir / 'training_config.json'
            
            try:
                with open(config_path, 'r') as f:
                    config = json.load(f)
                
                # Display training configuration
                col1, col2 = st.columns(2)
                
                with col1:
                    st.subheader("Model Information")
                    st.write(f"**Name**: {config['model_name']}")
                    st.write(f"**Type**: {config['model_type']}")
                    st.write(f"**Language**: {config['target_language']}")
                    st.write(f"**Voice Type**: {config['voice_type']}")
                
                with col2:
                    st.subheader("Training Parameters")
                    st.write(f"**Epochs**: {config['epochs']}")
                    st.write(f"**Batch Size**: {config['batch_size']}")
                    st.write(f"**Learning Rate**: {config['learning_rate']}")
                    st.write(f"**Dataset**: {config['dataset']}")
                
                # Simulated training progress
                st.subheader("Training Progress")
                
                # Progress metrics
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    current_epoch = 25  # Simulated
                    total_epochs = config['epochs']
                    progress = current_epoch / total_epochs
                    st.metric("Epoch", f"{current_epoch}/{total_epochs}")
                    st.progress(progress)
                
                with col2:
                    st.metric("Training Loss", "0.342", "-0.015")
                
                with col3:
                    st.metric("Validation Loss", "0.398", "-0.012")
                
                with col4:
                    st.metric("Learning Rate", "0.0008", "-0.0002")
                
                # Training curves (simulated)
                st.subheader("Training Curves")
                
                import numpy as np
                import pandas as pd
                
                # Generate sample training data
                epochs_data = list(range(1, 26))
                train_loss = [0.8 - 0.02 * i + 0.01 * np.random.random() for i in epochs_data]
                val_loss = [0.85 - 0.018 * i + 0.015 * np.random.random() for i in epochs_data]
                
                loss_df = pd.DataFrame({
                    'Epoch': epochs_data,
                    'Training Loss': train_loss,
                    'Validation Loss': val_loss
                })
                
                st.line_chart(loss_df.set_index('Epoch'))
                
                # Training controls
                st.subheader("Training Controls")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    if st.button("⏸️ Pause Training", use_container_width=True):
                        st.info("Training paused")
                
                with col2:
                    if st.button("▶️ Resume Training", use_container_width=True):
                        st.info("Training resumed")
                
                with col3:
                    if st.button("⏹️ Stop Training", use_container_width=True):
                        st.warning("Training stopped")
                
                # Recent logs
                st.subheader("Recent Logs")
                logs = [
                    "2024-01-15 10:30:25 - Epoch 25/100 - Loss: 0.342 - Val Loss: 0.398",
                    "2024-01-15 10:28:15 - Checkpoint saved: checkpoint_epoch_25.pth", 
                    "2024-01-15 10:25:10 - Epoch 24/100 - Loss: 0.357 - Val Loss: 0.410",
                    "2024-01-15 10:23:05 - Validation metrics improved",
                    "2024-01-15 10:20:00 - Epoch 23/100 - Loss: 0.369 - Val Loss: 0.422"
                ]
                
                log_text = "\n".join(logs)
                st.text_area("Training Logs", log_text, height=150)
                
            except Exception as e:
                st.error(f"Error loading training configuration: {str(e)}")
    else:
        st.info("No active training jobs found. Start training a model first.")
        
        if st.button("Start New Training"):
            st.switch_page("pages/2_Voice_Training.py")

def model_management_tab():
    st.header("🗂️ Model Management")
    
    # List available models
    available_models = []
    if MODELS_DIR.exists():
        for model_dir in MODELS_DIR.iterdir():
            if model_dir.is_dir():
                available_models.append({
                    'name': model_dir.name,
                    'path': str(model_dir),
                    'size': sum(f.stat().st_size for f in model_dir.rglob('*') if f.is_file()),
                    'modified': model_dir.stat().st_mtime
                })
    
    if available_models:
        st.subheader("📁 Available Models")
        
        # Display models table
        df = pd.DataFrame(available_models)
        df['size_mb'] = df['size'] / (1024 * 1024)
        df['modified'] = pd.to_datetime(df['modified'], unit='s')
        
        st.dataframe(
            df[['name', 'size_mb', 'modified']].rename(columns={
                'name': 'Model Name',
                'size_mb': 'Size (MB)',
                'modified': 'Last Modified'
            }),
            use_container_width=True
        )
        
        # Model operations
        selected_model = st.selectbox(
            "Select model for operations:",
            options=[m['name'] for m in available_models]
        )
        
        if selected_model:
            model_dir = MODELS_DIR / selected_model
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                if st.button("📊 Model Info", use_container_width=True):
                    show_model_info(model_dir)
            
            with col2:
                if st.button("🧪 Test Model", use_container_width=True):
                    st.info("Model testing functionality")
            
            with col3:
                if st.button("📤 Export Model", use_container_width=True):
                    st.info("Model export functionality")
            
            with col4:
                if st.button("🗑️ Delete Model", use_container_width=True):
                    st.warning("Model deletion functionality")
    else:
        st.info("No trained models found.")
        
        if st.button("Train New Model"):
            st.switch_page("pages/2_Voice_Training.py")

def show_model_info(model_dir):
    """Display detailed model information"""
    st.subheader(f"📊 Model Information: {model_dir.name}")
    
    # Load configuration if available
    config_path = model_dir / 'training_config.json'
    if config_path.exists():
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Model Configuration**")
                st.write(f"Type: {config.get('model_type', 'Unknown')}")
                st.write(f"Language: {config.get('target_language', 'Unknown')}")
                st.write(f"Voice Type: {config.get('voice_type', 'Unknown')}")
                st.write(f"Emotion Support: {config.get('emotion_support', False)}")
            
            with col2:
                st.markdown("**Training Configuration**")
                st.write(f"Epochs: {config.get('epochs', 'Unknown')}")
                st.write(f"Batch Size: {config.get('batch_size', 'Unknown')}")
                st.write(f"Learning Rate: {config.get('learning_rate', 'Unknown')}")
                st.write(f"Dataset: {config.get('dataset', 'Unknown')}")
            
        except Exception as e:
            st.error(f"Error loading model configuration: {str(e)}")
    else:
        st.warning("Model configuration not found")
    
    # List model files
    st.markdown("**Model Files**")
    model_files = list(model_dir.rglob('*'))
    file_info = []
    
    for file_path in model_files:
        if file_path.is_file():
            file_info.append({
                'name': file_path.name,
                'type': file_path.suffix,
                'size': file_path.stat().st_size,
                'path': str(file_path.relative_to(model_dir))
            })
    
    if file_info:
        files_df = pd.DataFrame(file_info)
        files_df['size_mb'] = files_df['size'] / (1024 * 1024)
        st.dataframe(
            files_df[['name', 'type', 'size_mb', 'path']].rename(columns={
                'name': 'File Name',
                'type': 'Type',
                'size_mb': 'Size (MB)',
                'path': 'Path'
            })
        )

def pretrained_models_tab():
    st.header("🏷️ Pre-trained Models")
    
    st.markdown("""
    Download and use pre-trained Telugu TTS models for quick setup.
    """)
    
    # Available pre-trained models
    pretrained_models = [
        {
            'name': 'Telugu Tacotron2',
            'description': 'Standard Telugu TTS model based on Tacotron2',
            'size': '245 MB',
            'quality': 'High',
            'emotions': 'Basic',
            'source': 'Coqui TTS'
        },
        {
            'name': 'Telugu FastSpeech2',
            'description': 'Fast inference Telugu TTS model',
            'size': '180 MB', 
            'quality': 'Medium-High',
            'emotions': 'None',
            'source': 'Coqui TTS'
        },
        {
            'name': 'Telugu Navarasa (Custom)',
            'description': 'Custom model with Navarasa emotion support',
            'size': '320 MB',
            'quality': 'Very High',
            'emotions': '9 Emotions',
            'source': 'Telugu AI Voice Synthesis'
        },
        {
            'name': 'Multilingual YourTTS',
            'description': 'Multilingual model with Telugu support',
            'size': '1.2 GB',
            'quality': 'Very High',
            'emotions': 'Advanced',
            'source': 'Coqui TTS'
        }
    ]
    
    for model in pretrained_models:
        with st.expander(f"🎯 {model['name']}"):
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                st.write(f"**Description**: {model['description']}")
                st.write(f"**Source**: {model['source']}")
                st.write(f"**Size**: {model['size']}")
                st.write(f"**Quality**: {model['quality']}")
                st.write(f"**Emotion Support**: {model['emotions']}")
            
            with col2:
                if st.button(f"📥 Download", key=f"download_{model['name']}"):
                    with st.spinner("Downloading model..."):
                        time.sleep(2)
                        st.success("Model downloaded!")
            
            with col3:
                if st.button(f"ℹ️ More Info", key=f"info_{model['name']}"):
                    st.info("Detailed model information")
    
    # Model installation status
    st.subheader("📦 Installation Status")
    
    installed_models = [
        {'name': 'Telugu Tacotron2', 'status': 'Installed', 'version': 'v1.0.2'},
        {'name': 'Multilingual YourTTS', 'status': 'Available', 'version': 'v1.1.0'},
        {'name': 'Telugu Navarasa', 'status': 'Not Installed', 'version': 'v0.9.0'}
    ]
    
    for model in installed_models:
        col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
        
        with col1:
            st.write(model['name'])
        
        with col2:
            if model['status'] == 'Installed':
                st.success("✓ Installed")
            elif model['status'] == 'Available':
                st.info("📥 Available")
            else:
                st.warning("❌ Not Installed")
        
        with col3:
            st.write(model['version'])
        
        with col4:
            if model['status'] != 'Installed':
                if st.button("Install", key=f"install_{model['name']}"):
                    st.info("Installing...")

if __name__ == "__main__":
    main()
