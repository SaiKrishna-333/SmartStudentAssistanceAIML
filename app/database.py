"""
MongoDB Database Configuration and Operations
"""
from pymongo import MongoClient
from datetime import datetime
import bcrypt
import jwt
from typing import Optional, Dict, List
import os

# MongoDB Configuration
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
DB_NAME = 'smart_classroom'
JWT_SECRET = os.getenv('JWT_SECRET', 'your-secret-key-change-in-production')

class Database:
    def __init__(self):
        self.client = MongoClient(MONGO_URI)
        self.db = self.client[DB_NAME]
        
        # Collections
        self.users = self.db.users
        self.students = self.db.students
        self.attendance = self.db.attendance
        self.class_attendance_logs = self.db.class_attendance_logs
        self.marks = self.db.marks
        self.feedbacks = self.db.feedbacks
        self.predictions = self.db.predictions
        
        self._create_indexes()
    
    def _create_indexes(self):
        """Create database indexes for better performance"""
        self.users.create_index('email', unique=True)
        self.students.create_index('student_id', unique=True)
        self.attendance.create_index([('student_id', 1), ('date', 1)])
        self.class_attendance_logs.create_index('date')
        self.marks.create_index([('student_id', 1), ('subject', 1)])
        self.feedbacks.create_index([('student_id', 1), ('date', 1)])
        self.predictions.create_index('student_id')
    
    # ==================== USER MANAGEMENT ====================
    
    def create_user(self, email: str, password: str, role: str, name: str) -> bool:
        """Create new user (teacher or student)"""
        try:
            hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            user_doc = {
                'email': email,
                'password': hashed_password,
                'role': role,  # 'teacher' or 'student'
                'name': name,
                'created_at': datetime.now()
            }
            self.users.insert_one(user_doc)
            return True
        except Exception as e:
            print(f"Error creating user: {e}")
            return False
    
    def authenticate_user(self, email: str, password: str) -> Optional[Dict]:
        """Authenticate user and return user data"""
        user = self.users.find_one({'email': email})
        if user and bcrypt.checkpw(password.encode('utf-8'), user['password']):
            return {
                'email': user['email'],
                'role': user['role'],
                'name': user['name']
            }
        return None
    
    def generate_token(self, user_data: Dict) -> str:
        """Generate JWT token"""
        return jwt.encode(user_data, JWT_SECRET, algorithm='HS256')
    
    def verify_token(self, token: str) -> Optional[Dict]:
        """Verify JWT token"""
        try:
            return jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        except:
            return None
    
    # ==================== STUDENT MANAGEMENT ====================
    
    def create_student(self, student_id: str, name: str, email: str, department: str, year: int) -> bool:
        """Create student profile"""
        try:
            student_doc = {
                'student_id': student_id,
                'name': name,
                'email': email,
                'department': department,
                'year': year,
                'created_at': datetime.now()
            }
            self.students.insert_one(student_doc)
            return True
        except Exception as e:
            print(f"Error creating student: {e}")
            return False
    
    def get_all_students(self) -> List[Dict]:
        """Get all students"""
        return list(self.students.find({}, {'_id': 0}))
    
    def get_student(self, student_id: str) -> Optional[Dict]:
        """Get student by ID"""
        return self.students.find_one({'student_id': student_id}, {'_id': 0})
    
    # ==================== ATTENDANCE ====================
    
    def save_class_attendance_log(self, date: str, cnn_count: int, image_path: Optional[str] = None) -> bool:
        """Save CNN attendance count for the day"""
        try:
            log_doc = {
                'date': date,
                'cnn_count': cnn_count,
                'image_path': image_path,
                'timestamp': datetime.now()
            }
            self.class_attendance_logs.update_one(
                {'date': date},
                {'$set': log_doc},
                upsert=True
            )
            return True
        except Exception as e:
            print(f"Error saving attendance log: {e}")
            return False
    
    def save_student_attendance(self, student_id: str, date: str, attendance_pct: float) -> bool:
        """Save individual student attendance percentage"""
        try:
            attendance_doc = {
                'student_id': student_id,
                'date': date,
                'attendance_pct': attendance_pct,
                'timestamp': datetime.now()
            }
            self.attendance.update_one(
                {'student_id': student_id, 'date': date},
                {'$set': attendance_doc},
                upsert=True
            )
            return True
        except Exception as e:
            print(f"Error saving attendance: {e}")
            return False
    
    def get_student_attendance(self, student_id: str) -> float:
        """Get average attendance for student"""
        records = list(self.attendance.find({'student_id': student_id}))
        if not records:
            return 0.0
        total = sum(r['attendance_pct'] for r in records)
        return total / len(records)
    
    def get_class_attendance_logs(self, limit: int = 30) -> List[Dict]:
        """Get recent class attendance logs"""
        return list(self.class_attendance_logs.find({}, {'_id': 0}).sort('date', -1).limit(limit))
    
    # ==================== MARKS ====================
    
    def save_marks(self, student_id: str, subject: str, marks: float, max_marks: float, exam_type: str, date: str) -> bool:
        """Save student marks"""
        try:
            marks_doc = {
                'student_id': student_id,
                'subject': subject,
                'marks': marks,
                'max_marks': max_marks,
                'exam_type': exam_type,  # 'test', 'assignment', 'exam'
                'date': date,
                'percentage': (marks / max_marks) * 100,
                'timestamp': datetime.now()
            }
            self.marks.insert_one(marks_doc)
            return True
        except Exception as e:
            print(f"Error saving marks: {e}")
            return False
    
    def get_student_marks(self, student_id: str) -> List[Dict]:
        """Get all marks for a student"""
        return list(self.marks.find({'student_id': student_id}, {'_id': 0}).sort('date', -1))
    
    def get_student_average_marks(self, student_id: str) -> float:
        """Get average marks for student"""
        marks_list = self.get_student_marks(student_id)
        if not marks_list:
            return 0.0
        total = sum(m['percentage'] for m in marks_list)
        return total / len(marks_list)
    
    # ==================== FEEDBACK ====================
    
    def save_feedback(self, student_id: str, feedback_text: str, mood: str, date: str) -> bool:
        """Save student feedback with mood classification"""
        try:
            feedback_doc = {
                'student_id': student_id,
                'feedback_text': feedback_text,
                'mood': mood,  # 'Positive', 'Neutral', 'Negative'
                'date': date,
                'timestamp': datetime.now()
            }
            self.feedbacks.insert_one(feedback_doc)
            return True
        except Exception as e:
            print(f"Error saving feedback: {e}")
            return False
    
    def get_student_feedbacks(self, student_id: str, limit: int = 10) -> List[Dict]:
        """Get recent feedbacks for student"""
        return list(self.feedbacks.find({'student_id': student_id}, {'_id': 0}).sort('date', -1).limit(limit))
    
    def get_all_feedbacks(self, limit: int = 50) -> List[Dict]:
        """Get all recent feedbacks"""
        return list(self.feedbacks.find({}, {'_id': 0}).sort('date', -1).limit(limit))
    
    def get_mood_distribution(self) -> Dict:
        """Get mood distribution counts"""
        pipeline = [
            {'$group': {'_id': '$mood', 'count': {'$sum': 1}}}
        ]
        results = list(self.feedbacks.aggregate(pipeline))
        return {r['_id']: r['count'] for r in results}
    
    # ==================== PREDICTIONS ====================
    
    def save_prediction(self, student_id: str, predicted_score: float, risk_level: str, 
                       study_hours: float, assignments_completed: float) -> bool:
        """Save ML prediction results"""
        try:
            prediction_doc = {
                'student_id': student_id,
                'predicted_score': predicted_score,
                'risk_level': risk_level,  # 'Safe', 'Needs Improvement', 'At Risk'
                'study_hours': study_hours,
                'assignments_completed': assignments_completed,
                'date': datetime.now().strftime('%Y-%m-%d'),
                'timestamp': datetime.now()
            }
            self.predictions.update_one(
                {'student_id': student_id},
                {'$set': prediction_doc},
                upsert=True
            )
            return True
        except Exception as e:
            print(f"Error saving prediction: {e}")
            return False
    
    def get_student_prediction(self, student_id: str) -> Optional[Dict]:
        """Get latest prediction for student"""
        return self.predictions.find_one({'student_id': student_id}, {'_id': 0})
    
    def get_all_predictions(self) -> List[Dict]:
        """Get all student predictions"""
        return list(self.predictions.find({}, {'_id': 0}))
    
    def get_at_risk_students(self) -> List[Dict]:
        """Get students at risk"""
        return list(self.predictions.find({'risk_level': 'At Risk'}, {'_id': 0}))
    
    def get_risk_distribution(self) -> Dict:
        """Get risk level distribution"""
        pipeline = [
            {'$group': {'_id': '$risk_level', 'count': {'$sum': 1}}}
        ]
        results = list(self.predictions.aggregate(pipeline))
        return {r['_id']: r['count'] for r in results}
    
    # ==================== ANALYTICS ====================
    
    def get_class_analytics(self) -> Dict:
        """Get overall class analytics"""
        total_students = self.students.count_documents({})
        
        # Attendance stats
        avg_attendance = 0
        attendance_records = list(self.attendance.find({}))
        if attendance_records:
            avg_attendance = sum(r['attendance_pct'] for r in attendance_records) / len(attendance_records)
        
        # Mood distribution
        mood_dist = self.get_mood_distribution()
        
        # Risk distribution
        risk_dist = self.get_risk_distribution()
        
        # Average predicted score
        predictions = self.get_all_predictions()
        avg_predicted_score = 0
        if predictions:
            avg_predicted_score = sum(p['predicted_score'] for p in predictions) / len(predictions)
        
        return {
            'total_students': total_students,
            'average_attendance': avg_attendance,
            'mood_distribution': mood_dist,
            'risk_distribution': risk_dist,
            'average_predicted_score': avg_predicted_score,
            'at_risk_count': len(self.get_at_risk_students())
        }
    
    def get_student_dashboard_data(self, student_id: str) -> Dict:
        """Get complete dashboard data for a student"""
        student = self.get_student(student_id)
        attendance = self.get_student_attendance(student_id)
        marks = self.get_student_marks(student_id)
        avg_marks = self.get_student_average_marks(student_id)
        feedbacks = self.get_student_feedbacks(student_id)
        prediction = self.get_student_prediction(student_id)
        
        return {
            'student': student,
            'attendance': attendance,
            'marks': marks,
            'average_marks': avg_marks,
            'feedbacks': feedbacks,
            'prediction': prediction
        }

# Initialize database instance
db = Database()
