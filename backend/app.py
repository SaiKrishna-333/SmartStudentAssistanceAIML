"""
Smart Classroom Assistant - Flask Backend API
Main application with all routes
"""
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sys
import os

# Add parent directory to path
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)

# Import from parent directory
import app.database as database_module
import app.utils as utils_module
from backend.utils.auth import create_token, verify_token, hash_password, verify_password
from PIL import Image
import io
import base64
from datetime import datetime

# Create database instance
db = database_module.db

# Create Flask app
flask_app = Flask(__name__, static_folder='../frontend')
CORS(flask_app)

# Load ML models on startup
models = utils_module.load_models()

# ==================== FRONTEND ROUTES ====================

@flask_app.route('/')
def index():
    """Serve login page"""
    return send_from_directory('../frontend', 'index.html')

@flask_app.route('/teacher/dashboard.html')
def teacher_dashboard():
    """Serve teacher dashboard"""
    return send_from_directory('../frontend/teacher', 'dashboard.html')

@flask_app.route('/student/dashboard.html')
def student_dashboard():
    """Serve student dashboard"""
    return send_from_directory('../frontend/student', 'dashboard.html')

@flask_app.route('/assets/<path:filename>')
def serve_assets(filename):
    """Serve CSS and JS files"""
    return send_from_directory('../frontend/assets', filename)

# ==================== AUTHENTICATION ROUTES ====================

@flask_app.route('/api/auth/login', methods=['POST'])
def login():
    """User login"""
    data = request.json
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({'error': 'Email and password required'}), 400
    
    user = db.authenticate_user(email, password)
    if user:
        token = create_token(user)
        return jsonify({
            'token': token,
            'user': user
        })
    
    return jsonify({'error': 'Invalid credentials'}), 401

@flask_app.route('/api/auth/verify', methods=['POST'])
def verify_auth():
    """Verify token"""
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    user = verify_token(token)
    
    if user:
        return jsonify({'user': user})
    
    return jsonify({'error': 'Invalid token'}), 401

# ==================== TEACHER ROUTES ====================

@flask_app.route('/api/teacher/upload-photo', methods=['POST'])
def upload_classroom_photo():
    """Upload classroom photo and detect students with attention analysis"""
    if 'image' not in request.files:
        return jsonify({'error': 'No image provided'}), 400
    
    file = request.files['image']
    image = Image.open(file.stream)
    
    if 'cnn' in models:
        result = utils_module.detect_students(image, models['cnn'])
        
        # Save to database
        today = datetime.now().strftime('%Y-%m-%d')
        db.save_class_attendance_log(today, result['student_count'])
        
        return jsonify({
            'student_count': int(result['student_count']),
            'attention_level': result['attention_level'],
            'class_status': result['class_status'],
            'date': today
        })
    
    return jsonify({'error': 'CNN model not loaded'}), 500

@flask_app.route('/api/teacher/attendance', methods=['POST'])
def save_attendance():
    """Save student attendance"""
    data = request.json
    student_id = data.get('student_id')
    date = data.get('date')
    attendance_pct = data.get('attendance_pct')
    
    success = db.save_student_attendance(student_id, date, attendance_pct)
    
    if success:
        return jsonify({'message': 'Attendance saved'})
    
    return jsonify({'error': 'Failed to save attendance'}), 500

@flask_app.route('/api/teacher/marks', methods=['POST'])
def save_marks():
    """Save student marks"""
    data = request.json
    
    success = db.save_marks(
        student_id=data['student_id'],
        subject=data['subject'],
        marks=data['marks'],
        max_marks=data['max_marks'],
        exam_type=data['exam_type'],
        date=data['date']
    )
    
    if success:
        return jsonify({'message': 'Marks saved'})
    
    return jsonify({'error': 'Failed to save marks'}), 500

@flask_app.route('/api/teacher/students', methods=['GET'])
def get_students():
    """Get all students"""
    students = db.get_all_students()
    return jsonify(students)

@flask_app.route('/api/teacher/analytics', methods=['GET'])
def get_analytics():
    """Get class analytics"""
    analytics = db.get_class_analytics()
    return jsonify(analytics)

@flask_app.route('/api/teacher/at-risk', methods=['GET'])
def get_at_risk_students():
    """Get at-risk students"""
    at_risk = db.get_at_risk_students()
    return jsonify(at_risk)

@flask_app.route('/api/teacher/feedbacks', methods=['GET'])
def get_feedbacks():
    """Get all feedbacks"""
    limit = request.args.get('limit', 50, type=int)
    feedbacks = db.get_all_feedbacks(limit)
    return jsonify(feedbacks)

@flask_app.route('/api/teacher/attendance-logs', methods=['GET'])
def get_attendance_logs():
    """Get class attendance logs"""
    limit = request.args.get('limit', 30, type=int)
    logs = db.get_class_attendance_logs(limit)
    return jsonify(logs)

# ==================== STUDENT ROUTES ====================

@flask_app.route('/api/student/feedback', methods=['POST'])
def submit_feedback():
    """Submit student feedback with enhanced analysis"""
    data = request.json
    student_id = data.get('student_id')
    feedback_text = data.get('feedback_text')
    
    # Analyze mood with enhanced features
    if 'nb' in models and 'tfidf' in models:
        mood_data = utils_module.analyze_mood(feedback_text, models['tfidf'], models['nb'])
        mood = mood_data['mood']
    else:
        mood_data = {'mood': 'Neutral', 'topic': 'General', 'intensity': 'Medium', 'summary': 'Neutral - General'}
        mood = 'Neutral'
    
    # Save to database
    today = datetime.now().strftime('%Y-%m-%d')
    success = db.save_feedback(student_id, feedback_text, mood, today)
    
    if success:
        return jsonify({
            'message': 'Feedback submitted',
            'mood': mood,
            'topic': mood_data.get('topic', 'General'),
            'intensity': mood_data.get('intensity', 'Medium'),
            'summary': mood_data.get('summary', f'{mood} - General')
        })
    
    return jsonify({'error': 'Failed to save feedback'}), 500

@flask_app.route('/api/student/dashboard/<student_id>', methods=['GET'])
def get_student_dashboard(student_id):
    """Get student dashboard data"""
    data = db.get_student_dashboard_data(student_id)
    return jsonify(data)

@flask_app.route('/api/student/marks/<student_id>', methods=['GET'])
def get_student_marks(student_id):
    """Get student marks"""
    marks = db.get_student_marks(student_id)
    return jsonify(marks)

@flask_app.route('/api/student/attendance/<student_id>', methods=['GET'])
def get_student_attendance(student_id):
    """Get student attendance"""
    attendance = db.get_student_attendance(student_id)
    return jsonify({'attendance': attendance})

@flask_app.route('/api/student/prediction/<student_id>', methods=['GET'])
def get_student_prediction(student_id):
    """Get student prediction"""
    prediction = db.get_student_prediction(student_id)
    return jsonify(prediction if prediction else {})

@flask_app.route('/api/student/health-score/<student_id>', methods=['GET'])
def get_health_score(student_id):
    """Get academic health score for student"""
    try:
        # Get student data
        attendance = db.get_student_attendance(student_id)
        prediction = db.get_student_prediction(student_id)
        
        if prediction:
            predicted_score = prediction['predicted_score']
            assignments = prediction.get('assignments_completed', 80)
            
            # Get mood from recent feedbacks
            feedbacks = db.get_student_feedbacks(student_id, limit=5)
            mood_counts = {'Positive': 0, 'Neutral': 0, 'Negative': 0}
            for fb in feedbacks:
                mood_counts[fb['mood']] = mood_counts.get(fb['mood'], 0) + 1
            mood = max(mood_counts, key=lambda k: mood_counts[k]) if feedbacks else 'Neutral'
            
            health = utils_module.calculate_health_score(attendance, predicted_score, mood, assignments)
            return jsonify(health)
        
        return jsonify({'error': 'No prediction data available'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@flask_app.route('/api/student/suggestions/<student_id>', methods=['GET'])
def get_suggestions(student_id):
    """Get smart study suggestions for student"""
    try:
        attendance = db.get_student_attendance(student_id)
        prediction = db.get_student_prediction(student_id)
        
        if prediction:
            # Get recent mood
            feedbacks = db.get_student_feedbacks(student_id, limit=5)
            mood_counts = {'Positive': 0, 'Neutral': 0, 'Negative': 0}
            for fb in feedbacks:
                mood_counts[fb['mood']] = mood_counts.get(fb['mood'], 0) + 1
            mood = max(mood_counts, key=lambda k: mood_counts[k]) if feedbacks else 'Neutral'
            
            suggestions = utils_module.generate_smart_suggestions(
                attendance,
                prediction['predicted_score'],
                mood,
                prediction['risk_level']
            )
            
            return jsonify({'suggestions': suggestions})
        
        return jsonify({'suggestions': ['Complete your profile first']})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@flask_app.route('/api/teacher/alerts', methods=['GET'])
def get_teacher_alerts():
    """Get automatic alerts for teacher"""
    try:
        alerts = []
        
        # At-risk students
        at_risk = db.get_at_risk_students()
        if at_risk:
            alerts.append({
                'type': 'warning',
                'message': f'{len(at_risk)} student(s) are at risk',
                'students': [s['student_id'] for s in at_risk]
            })
        
        # Negative mood trend
        feedbacks = db.get_all_feedbacks(limit=50)
        negative_count = sum(1 for f in feedbacks if f['mood'] == 'Negative')
        if negative_count > len(feedbacks) * 0.3:
            alerts.append({
                'type': 'info',
                'message': f'{negative_count} negative feedbacks in recent submissions'
            })
        
        # Low attendance
        students = db.get_all_students()
        low_attendance_students = []
        for student in students:
            att = db.get_student_attendance(student['student_id'])
            if att < 75:
                low_attendance_students.append(student['student_id'])
        
        if low_attendance_students:
            alerts.append({
                'type': 'warning',
                'message': f'{len(low_attendance_students)} student(s) with attendance below 75%',
                'students': low_attendance_students
            })
        
        return jsonify({'alerts': alerts})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@flask_app.route('/api/teacher/class-mood', methods=['GET'])
def get_class_mood():
    """Get overall class mood and engagement"""
    try:
        feedbacks = db.get_all_feedbacks(limit=100)
        
        if not feedbacks:
            return jsonify({'error': 'No feedback data'}), 404
        
        mood_counts = {'Positive': 0, 'Neutral': 0, 'Negative': 0}
        for fb in feedbacks:
            mood_counts[fb['mood']] = mood_counts.get(fb['mood'], 0) + 1
        
        total = sum(mood_counts.values())
        happiness_score = ((mood_counts['Positive'] * 2 + mood_counts['Neutral']) / (total * 2)) * 100
        
        engagement_level = 'High' if happiness_score > 70 else 'Medium' if happiness_score > 40 else 'Low'
        
        return jsonify({
            'happiness_score': round(happiness_score, 1),
            'engagement_level': engagement_level,
            'mood_distribution': mood_counts,
            'total_feedbacks': total
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ==================== ML PREDICTION ROUTES ====================

@flask_app.route('/api/ml/generate-predictions', methods=['POST'])
def generate_predictions():
    """Generate predictions for all students"""
    students = db.get_all_students()
    count = 0
    
    for student in students:
        student_id = student['student_id']
        
        # Get student data
        attendance = db.get_student_attendance(student_id)
        avg_marks = db.get_student_average_marks(student_id)
        
        # Get additional data from request or defaults
        study_hours = request.json.get('study_hours', 20.0)
        assignments = request.json.get('assignments_completed', 80.0)
        
        # Predict score
        if 'linear_reg' in models:
            predicted_score = predict_score(
                study_hours, attendance, avg_marks, assignments, models['linear_reg']
            )
        else:
            predicted_score = (attendance + avg_marks) / 2
        
        # Predict risk
        if 'classifier' in models:
            mood_encoded = 1  # Neutral by default
            risk_level = predict_risk_level(
                1, "Neutral", predicted_score, attendance, avg_marks, models['classifier']
            )
        else:
            if predicted_score < 50:
                risk_level = "At Risk"
            elif predicted_score < 70:
                risk_level = "Needs Improvement"
            else:
                risk_level = "Safe"
        
        # Save prediction
        db.save_prediction(
            student_id, predicted_score, risk_level, study_hours, assignments
        )
        count += 1
    
    return jsonify({
        'message': f'Predictions generated for {count} students',
        'count': count
    })

# ==================== ERROR HANDLERS ====================

@flask_app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404

@flask_app.errorhandler(500)
def server_error(error):
    return jsonify({'error': 'Server error'}), 500

if __name__ == '__main__':
    print("="*70)
    print("SMART CLASSROOM ASSISTANT - Backend Server")
    print("="*70)
    print(f"Models loaded: {list(models.keys())}")
    print("Server starting on http://localhost:5000")
    print("="*70)
    flask_app.run(debug=True, host='0.0.0.0', port=5000)
