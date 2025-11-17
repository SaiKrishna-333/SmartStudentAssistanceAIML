"""
Utility functions for Smart Classroom Assistant
"""
import numpy as np
import pandas as pd
import cv2
from PIL import Image
import joblib
import os

# Try to import tensorflow (optional for CNN)
try:
    from tensorflow import keras
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False
    keras = None
    print("Warning: TensorFlow not available. CNN model will not work.")

# Load all pre-trained models
def load_models():
    """Load all trained models"""
    models = {}
    model_dir = os.path.join(os.path.dirname(__file__), '..', 'models')
    
    # CNN Model for attendance
    cnn_path = os.path.join(model_dir, 'cnn_model.h5')
    if os.path.exists(cnn_path) and TENSORFLOW_AVAILABLE:
        models['cnn'] = keras.models.load_model(cnn_path)
    
    # Naive Bayes Model for mood detection
    nb_path = os.path.join(model_dir, 'nb_model.pkl')
    if os.path.exists(nb_path):
        models['nb'] = joblib.load(nb_path)
    
    # TF-IDF Vectorizer
    tfidf_path = os.path.join(model_dir, 'tfidf_vectorizer.pkl')
    if os.path.exists(tfidf_path):
        models['tfidf'] = joblib.load(tfidf_path)
    
    # Linear Regression Model
    lr_path = os.path.join(model_dir, 'linear_reg.pkl')
    if os.path.exists(lr_path):
        models['linear_reg'] = joblib.load(lr_path)
    
    # Classification Model
    clf_path = os.path.join(model_dir, 'classifier.pkl')
    if os.path.exists(clf_path):
        models['classifier'] = joblib.load(clf_path)
    
    return models

def preprocess_image(image, target_size=(128, 128)):
    """Preprocess image for CNN model"""
    if isinstance(image, np.ndarray):
        img = Image.fromarray(image)
    else:
        img = image
    
    img = img.resize(target_size)
    img_array = np.array(img) / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    return img_array

def detect_students(image, model):
    """Detect number of students using CNN with attention analysis"""
    processed_img = preprocess_image(image)
    prediction = model.predict(processed_img, verbose=0)
    student_count = int(np.round(prediction[0][0]))
    
    # Calculate attention level based on image brightness variance (proxy for activity)
    img_array = np.array(image)
    brightness = np.mean(img_array)
    variance = np.var(img_array)
    
    # Attention heuristic: higher variance = more movement/activity
    attention_level = min(100, max(30, (variance / 100) * 100))
    
    return {
        'student_count': max(0, student_count),
        'attention_level': round(attention_level, 1),
        'class_status': 'Active & Focused' if attention_level > 60 else 'Low Engagement'
    }

def analyze_mood(text, tfidf_vectorizer, nb_model):
    """Analyze student mood with topic categorization"""
    text_vectorized = tfidf_vectorizer.transform([text])
    mood = nb_model.predict(text_vectorized)[0]
    mood_map = {0: 'Negative', 1: 'Neutral', 2: 'Positive'}
    mood_label = mood_map.get(mood, 'Neutral')
    
    # Categorize topic
    text_lower = text.lower()
    topic = 'General'
    if any(word in text_lower for word in ['confus', 'don\'t understand', 'difficult', 'hard']):
        topic = 'Confusion'
    elif any(word in text_lower for word in ['stress', 'overwhelm', 'pressure', 'anxious']):
        topic = 'Stress'
    elif any(word in text_lower for word in ['assignment', 'homework', 'project']):
        topic = 'Assignment Issue'
    elif any(word in text_lower for word in ['doubt', 'question', 'clarify']):
        topic = 'Doubt'
    elif any(word in text_lower for word in ['enjoy', 'great', 'excellent', 'good']):
        topic = 'Positive Feedback'
    
    # Intensity (simplified)
    intensity = 'High' if any(word in text_lower for word in ['very', 'really', 'extremely']) else 'Medium'
    
    return {
        'mood': mood_label,
        'topic': topic,
        'intensity': intensity,
        'summary': f"{intensity} {mood_label} - {topic}"
    }

def predict_score(study_hours, attendance_pct, previous_marks, assignments_completed, lr_model):
    """Predict student performance score"""
    features = np.array([[study_hours, attendance_pct, previous_marks, assignments_completed]])
    predicted_score = lr_model.predict(features)[0]
    return max(0, min(100, predicted_score))

def predict_risk_level(student_count, mood, predicted_score, attendance_pct, previous_marks, classifier):
    """Predict student risk level with detailed explanation"""
    # Encode mood
    mood_encoding = {'Negative': 0, 'Neutral': 1, 'Positive': 2}
    mood_encoded = mood_encoding.get(mood, 1)
    
    # Create feature vector
    features = np.array([[student_count, mood_encoded, predicted_score, attendance_pct, previous_marks]])
    
    # Predict risk
    risk = classifier.predict(features)[0]
    risk_map = {0: 'At Risk', 1: 'Needs Improvement', 2: 'Safe'}
    risk_level = risk_map.get(risk, 'Needs Improvement')
    
    # Generate explanation
    reasons = []
    if attendance_pct < 75:
        reasons.append(f"Low attendance ({attendance_pct:.1f}%)")
    if previous_marks < 50:
        reasons.append(f"Previous marks below 50 ({previous_marks:.1f})")
    if mood == 'Negative':
        reasons.append("Negative mood pattern")
    if predicted_score < 60:
        reasons.append(f"Predicted score below 60 ({predicted_score:.1f})")
    
    if not reasons and risk_level == 'Safe':
        reasons.append("Good overall performance")
    
    return {
        'risk_level': risk_level,
        'reasons': reasons,
        'explanation': ' • '.join(reasons) if reasons else 'No specific concerns'
    }

def generate_student_report(image, text, study_hours, attendance_pct, previous_marks, assignments, models):
    """Generate complete student analysis report"""
    report = {}
    
    # CNN - Attendance Detection
    if 'cnn' in models:
        student_count = detect_students(image, models['cnn'])
        report['students_detected'] = student_count
    else:
        report['students_detected'] = 'Model not loaded'
    
    # Naive Bayes - Mood Detection
    if 'nb' in models and 'tfidf' in models:
        mood = analyze_mood(text, models['tfidf'], models['nb'])
        report['mood'] = mood
    else:
        report['mood'] = 'Model not loaded'
    
    # Linear Regression - Score Prediction
    if 'linear_reg' in models:
        predicted_score = predict_score(study_hours, attendance_pct, previous_marks, assignments, models['linear_reg'])
        report['predicted_score'] = round(predicted_score, 2)
    else:
        report['predicted_score'] = 'Model not loaded'
    
    # Classification - Risk Prediction
    if 'classifier' in models and isinstance(report['students_detected'], int) and isinstance(report['predicted_score'], (int, float)):
        risk_level = predict_risk_level(
            report['students_detected'],
            report['mood'],
            report['predicted_score'],
            attendance_pct,
            previous_marks,
            models['classifier']
        )
        report['risk_level'] = risk_level
    else:
        report['risk_level'] = 'Model not loaded'
    
    # Generate explanation
    report['explanation'] = generate_explanation(report)
    
    return report

def calculate_health_score(attendance, predicted_score, mood, assignments_completed):
    """Calculate academic health score (0-100)"""
    # Weighted components
    attendance_score = (attendance / 100) * 30
    marks_score = (predicted_score / 100) * 35
    mood_score = {'Positive': 15, 'Neutral': 10, 'Negative': 5}.get(mood, 10)
    assignment_score = (assignments_completed / 100) * 20
    
    total = attendance_score + marks_score + mood_score + assignment_score
    
    return {
        'total': round(total, 1),
        'components': {
            'attendance': round(attendance_score, 1),
            'marks': round(marks_score, 1),
            'mood': mood_score,
            'assignments': round(assignment_score, 1)
        },
        'grade': 'Excellent' if total >= 80 else 'Good' if total >= 65 else 'Average' if total >= 50 else 'Poor'
    }

def generate_smart_suggestions(attendance, predicted_score, mood, risk_level):
    """Generate AI-powered study suggestions"""
    suggestions = []
    
    if attendance < 75:
        suggestions.append("📅 Improve attendance - aim for at least 75%")
    if predicted_score < 60:
        suggestions.append("📚 Dedicate +2 hours daily for focused study")
    if mood == 'Negative':
        suggestions.append("💭 Consider discussing concerns with your teacher")
        suggestions.append("🧘 Practice stress management techniques")
    if risk_level == 'At Risk':
        suggestions.append("🚨 URGENT: Schedule meeting with academic advisor")
        suggestions.append("👥 Join study groups for peer support")
    
    # Positive reinforcement
    if predicted_score >= 75 and attendance >= 85:
        suggestions.append("⭐ Great performance! Maintain your study routine")
    
    if not suggestions:
        suggestions.append("✓ Keep up the good work!")
    
    return suggestions

def generate_explanation(report):
    """Generate human-readable explanation"""
    explanation = []
    
    if isinstance(report.get('students_detected'), dict):
        data = report['students_detected']
        explanation.append(f"✓ Detected {data['student_count']} student(s) in the classroom.")
        explanation.append(f"✓ Attention Level: {data['attention_level']}% - {data['class_status']}")
    elif isinstance(report.get('students_detected'), int):
        explanation.append(f"✓ Detected {report['students_detected']} student(s) in the classroom.")
    
    if isinstance(report.get('mood'), dict):
        mood_data = report['mood']
        explanation.append(f"✓ Mood: {mood_data['mood']} ({mood_data['topic']})")
        explanation.append(f"   Summary: {mood_data['summary']}")
    elif report.get('mood') != 'Model not loaded':
        explanation.append(f"✓ Student mood: {report['mood']}")
    
    if isinstance(report.get('predicted_score'), (int, float)):
        explanation.append(f"✓ Predicted performance score: {report['predicted_score']}/100")
    
    if isinstance(report.get('risk_level'), dict):
        risk_data = report['risk_level']
        level = risk_data['risk_level']
        if level == 'At Risk':
            explanation.append(f"⚠️ ALERT: Student is at risk!")
        elif level == 'Needs Improvement':
            explanation.append(f"⚠️ Student needs improvement.")
        else:
            explanation.append(f"✓ Student is performing well.")
        explanation.append(f"   Reasons: {risk_data['explanation']}")
    elif report.get('risk_level') != 'Model not loaded':
        if report['risk_level'] == 'At Risk':
            explanation.append("⚠️ ALERT: Student is at risk! Immediate intervention recommended.")
        elif report['risk_level'] == 'Needs Improvement':
            explanation.append("⚠️ Student needs improvement. Monitor closely.")
        else:
            explanation.append("✓ Student is performing well. Keep up the good work!")
    
    return '\n'.join(explanation)
