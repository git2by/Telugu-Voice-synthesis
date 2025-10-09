"""
Navarasa - The Nine Emotions in Indian Aesthetics
Telugu AI Voice Synthesis emotional parameter definitions
"""

NAVARASA_EMOTIONS = {
    'shringara': {
        'telugu': 'శృంగారం',
        'english': 'Love/Romance',
        'description': 'Love, beauty, devotion, romance',
        'icon': '💕',
        'voice_params': {
            'pitch_modifier': 0.1,
            'speed_modifier': 0.9,
            'emotion_weight': 0.8,
            'warmth': 0.9,
            'softness': 0.8
        },
        'keywords': ['ప్రేమ', 'అందం', 'మనసు', 'హృదయం', 'స్నేహం']
    },
    'hasya': {
        'telugu': 'హాస్యం',
        'english': 'Laughter/Comedy',
        'description': 'Joy, humor, laughter, comedy',
        'icon': '😄',
        'voice_params': {
            'pitch_modifier': 0.2,
            'speed_modifier': 1.1,
            'emotion_weight': 0.9,
            'brightness': 0.9,
            'energy': 0.9
        },
        'keywords': ['నవ్వు', 'ఆనందం', 'కామెడీ', 'సంతోషం', 'ఉల్లాసం']
    },
    'karuna': {
        'telugu': 'కరుణ',
        'english': 'Sorrow/Compassion',
        'description': 'Sadness, grief, compassion, sympathy',
        'icon': '😢',
        'voice_params': {
            'pitch_modifier': -0.15,
            'speed_modifier': 0.8,
            'emotion_weight': 0.9,
            'melancholy': 0.8,
            'gentleness': 0.9
        },
        'keywords': ['దుఃఖం', 'కరుణ', 'జాలి', 'వేదన', 'కన్నీరు']
    },
    'raudra': {
        'telugu': 'రౌద్రం',
        'english': 'Anger/Fury',
        'description': 'Anger, rage, fury, violence',
        'icon': '😡',
        'voice_params': {
            'pitch_modifier': 0.15,
            'speed_modifier': 1.2,
            'emotion_weight': 1.0,
            'intensity': 0.9,
            'sharpness': 0.8
        },
        'keywords': ['కోపం', 'రోషం', 'క్రోధం', 'ఆగ్రహం', 'గుర్రుమన్న']
    },
    'veera': {
        'telugu': 'వీరం',
        'english': 'Heroism/Courage',
        'description': 'Valor, heroism, courage, pride',
        'icon': '🦸',
        'voice_params': {
            'pitch_modifier': 0.05,
            'speed_modifier': 1.0,
            'emotion_weight': 0.9,
            'strength': 0.9,
            'confidence': 0.95
        },
        'keywords': ['వీరత్వం', 'ధైర్యం', 'సాహసం', 'పరాక్రమం', 'గర్వం']
    },
    'bhayanaka': {
        'telugu': 'భయానకం',
        'english': 'Fear/Terror',
        'description': 'Fear, terror, anxiety, dread',
        'icon': '😨',
        'voice_params': {
            'pitch_modifier': -0.1,
            'speed_modifier': 0.7,
            'emotion_weight': 0.8,
            'tremor': 0.3,
            'uncertainty': 0.7
        },
        'keywords': ['భయం', 'భీతి', 'భయానకం', 'టెన్షన్', 'వణుకు']
    },
    'bibhatsya': {
        'telugu': 'బీభత్సం',
        'english': 'Disgust/Revulsion',
        'description': 'Disgust, revulsion, aversion',
        'icon': '🤢',
        'voice_params': {
            'pitch_modifier': -0.05,
            'speed_modifier': 0.9,
            'emotion_weight': 0.7,
            'distaste': 0.8,
            'rejection': 0.7
        },
        'keywords': ['అసహ్యం', 'అరుచి', 'వికారం', 'అసాధారణం']
    },
    'adbutha': {
        'telugu': 'అద్భుతం',
        'english': 'Wonder/Amazement',
        'description': 'Wonder, amazement, curiosity, surprise',
        'icon': '😮',
        'voice_params': {
            'pitch_modifier': 0.12,
            'speed_modifier': 0.95,
            'emotion_weight': 0.85,
            'wonder': 0.9,
            'curiosity': 0.8
        },
        'keywords': ['ఆశ్చర్యం', 'అద్భుతం', 'ఆశ్చర్య', 'అమాయకత్వం', 'కుతూహలం']
    },
    'shantha': {
        'telugu': 'శాంతం',
        'english': 'Peace/Tranquility',
        'description': 'Peace, serenity, neutrality, calm',
        'icon': '😌',
        'voice_params': {
            'pitch_modifier': 0.0,
            'speed_modifier': 0.95,
            'emotion_weight': 0.5,
            'calmness': 0.9,
            'stability': 0.95
        },
        'keywords': ['శాంతి', 'ప్రశాంతత', 'నిర్మలత', 'ప్రశాంత', 'ప్రశాంతుడు']
    }
}

def get_emotion_by_keyword(text):
    """
    Detect emotion from Telugu text based on keywords
    """
    text_lower = text.lower()
    emotion_scores = {}
    
    for emotion, data in NAVARASA_EMOTIONS.items():
        score = 0
        for keyword in data['keywords']:
            if keyword in text_lower:
                score += 1
        emotion_scores[emotion] = score
    
    # Return the emotion with highest score, or 'shantha' as default
    if max(emotion_scores.values()) > 0:
        return max(emotion_scores, key=emotion_scores.get)
    else:
        return 'shantha'

def get_emotion_params(emotion_name):
    """
    Get voice parameters for a specific emotion
    """
    if emotion_name in NAVARASA_EMOTIONS:
        return NAVARASA_EMOTIONS[emotion_name]['voice_params']
    else:
        return NAVARASA_EMOTIONS['shantha']['voice_params']
