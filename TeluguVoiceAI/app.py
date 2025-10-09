import streamlit as st
import os
import sys
from pathlib import Path

# Add the current directory to Python path for imports
current_dir = Path(__file__).parent
sys.path.append(str(current_dir))

from config.settings import APP_CONFIG
from models.navarasa_emotions import NAVARASA_EMOTIONS

def main():
    st.set_page_config(
        page_title="Telugu AI Voice Synthesis - Navarasa Edition",
        page_icon="🎭",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Custom CSS for Telugu text display
    st.markdown("""
        <style>
        .telugu-text {
            font-family: 'Noto Sans Telugu', Arial, sans-serif;
            font-size: 18px;
            line-height: 1.6;
        }
        .emotion-badge {
            display: inline-block;
            padding: 0.25rem 0.75rem;
            margin: 0.25rem;
            background-color: #f0f2f6;
            border-radius: 1rem;
            font-size: 0.875rem;
        }
        .main-header {
            text-align: center;
            padding: 2rem 0;
            background: linear-gradient(90deg, #FF6B35 0%, #F7931E 100%);
            color: white;
            border-radius: 10px;
            margin-bottom: 2rem;
        }
        </style>
    """, unsafe_allow_html=True)
    
    # Main header
    st.markdown("""
        <div class="main-header">
            <h1>🎭 Telugu AI Voice Synthesis</h1>
            <h3>Navarasa Edition - For YouTube Content Creation</h3>
            <p>Create authentic Telugu narration with 9 emotional expressions</p>
        </div>
    """, unsafe_allow_html=True)
    
    # Sidebar navigation
    st.sidebar.title("🎯 Navigation")
    
    # Display Navarasa emotions in sidebar
    st.sidebar.markdown("### 🎭 Navarasa Emotions")
    for emotion_en, emotion_data in NAVARASA_EMOTIONS.items():
        st.sidebar.markdown(f"""
            <div class="emotion-badge">
                {emotion_data['icon']} {emotion_data['telugu']} ({emotion_en.title()})
            </div>
        """, unsafe_allow_html=True)
    
    # Main content area
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("### 🚀 Welcome to Telugu Voice Synthesis System")
        st.markdown("""
            This application helps you create realistic Telugu voice synthesis with emotional expressions
            based on the traditional Navarasa (9 emotions) system. Perfect for YouTube content creators
            who want authentic Telugu narration.
            
            **Features:**
            - 📚 Upload and manage Telugu audio datasets
            - 🎵 Train custom voice models
            - 🗣️ Generate speech with emotional control
            - 📹 Analyze YouTube narration styles
            - 🎭 Support for all 9 Navarasa emotions
            
            **Getting Started:**
            1. Use the sidebar to navigate to different sections
            2. Start with Dataset Management to upload your audio files
            3. Train your voice model or use pre-trained models
            4. Generate speech with emotion controls
        """)
        
        # System status
        st.markdown("### 📊 System Status")
        col_a, col_b, col_c = st.columns(3)
        
        with col_a:
            st.metric("Available Models", "3", "2 new")
        
        with col_b:
            st.metric("Datasets Loaded", "1", "Telugu-LLM-Labs")
        
        with col_c:
            st.metric("Emotions Supported", "9", "Navarasa Complete")
    
    # Quick actions
    st.markdown("### ⚡ Quick Actions")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("📚 Manage Datasets", use_container_width=True):
            st.switch_page("pages/1_Dataset_Management.py")
    
    with col2:
        if st.button("🎵 Train Voice Model", use_container_width=True):
            st.switch_page("pages/2_Voice_Training.py")
    
    with col3:
        if st.button("🗣️ Generate Speech", use_container_width=True):
            st.switch_page("pages/3_Text_to_Speech.py")
    
    with col4:
        if st.button("📹 YouTube Analysis", use_container_width=True):
            st.switch_page("pages/4_YouTube_Analysis.py")
    
    # Footer
    st.markdown("---")
    st.markdown("*Built for authentic Telugu content creation with traditional emotional expressions*")

if __name__ == "__main__":
    main()
