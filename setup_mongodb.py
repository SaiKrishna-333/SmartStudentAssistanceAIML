"""
MongoDB Setup and Initial Data Loader
Run this script to initialize the database with demo data
"""
from app.database import db
from datetime import datetime, timedelta
import random

def create_demo_users():
    """Create demo teacher and student accounts"""
    print("Creating demo users...")
    
    try:
        # Create teacher
        db.create_user(
            email="teacher@demo.com",
            password="teacher123",
            role="teacher",
            name="Demo Teacher"
        )
        print("✓ Teacher account created: teacher@demo.com / teacher123")
    except Exception as e:
        print(f"  Teacher account may already exist")
    
    # Create students
    students_data = [
        ("S001", "Amit Kumar", "amit@demo.com", "Computer Science", 3),
        ("S002", "Priya Sharma", "priya@demo.com", "Computer Science", 3),
        ("S003", "John Doe", "john@demo.com", "Computer Science", 3),
        ("S004", "Sneha Patel", "sneha@demo.com", "Information Technology", 3),
        ("S005", "Rahul Verma", "rahul@demo.com", "Computer Science", 3),
    ]
    
    for sid, name, email, dept, year in students_data:
        try:
            db.create_user(
                email=email,
                password="student123",
                role="student",
                name=name
            )
            db.create_student(
                student_id=sid,
                name=name,
                email=email,
                department=dept,
                year=year
            )
            print(f"✓ Student created: {name} ({email} / student123)")
        except Exception as e:
            print(f"  {name} may already exist")

def load_demo_attendance():
    """Load demo attendance data"""
    print("\nLoading demo attendance data...")
    
    students = db.get_all_students()
    
    # Generate attendance for last 30 days
    for i in range(30):
        date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
        
        # CNN count
        cnn_count = random.randint(18, 25)
        db.save_class_attendance_log(date, cnn_count)
        
        # Individual attendance
        for student in students:
            attendance_pct = random.uniform(70, 98)
            db.save_student_attendance(student['student_id'], date, attendance_pct)
    
    print(f"✓ Loaded 30 days of attendance for {len(students)} students")

def load_demo_marks():
    """Load demo marks data"""
    print("\nLoading demo marks data...")
    
    students = db.get_all_students()
    subjects = ["DBMS", "Machine Learning", "Software Engineering", "Computer Networks"]
    exam_types = ["Test", "Assignment", "Exam"]
    
    count = 0
    for student in students:
        for subject in subjects:
            for exam_type in exam_types:
                marks = random.uniform(40, 95)
                max_marks = 100
                date = (datetime.now() - timedelta(days=random.randint(1, 60))).strftime('%Y-%m-%d')
                
                db.save_marks(
                    student_id=student['student_id'],
                    subject=subject,
                    marks=marks,
                    max_marks=max_marks,
                    exam_type=exam_type,
                    date=date
                )
                count += 1
    
    print(f"✓ Loaded {count} marks entries")

def load_demo_feedbacks():
    """Load demo feedbacks"""
    print("\nLoading demo feedbacks...")
    
    students = db.get_all_students()
    
    feedbacks = [
        ("I enjoyed today's lecture and understood the concepts well", "Positive"),
        ("The class was okay, nothing special", "Neutral"),
        ("I didn't understand the topic clearly", "Negative"),
        ("Great explanation! Very helpful", "Positive"),
        ("I'm confused about this subject", "Negative"),
        ("The pace was good and I could follow along", "Positive"),
        ("It was an average class session", "Neutral"),
        ("I struggled to understand the examples", "Negative"),
        ("Loved the practical demonstrations", "Positive"),
        ("Need more time to grasp these concepts", "Neutral"),
    ]
    
    count = 0
    for student in students:
        # Add 5-10 feedbacks per student
        for _ in range(random.randint(5, 10)):
            feedback_text, mood = random.choice(feedbacks)
            date = (datetime.now() - timedelta(days=random.randint(1, 30))).strftime('%Y-%m-%d')
            
            db.save_feedback(
                student_id=student['student_id'],
                feedback_text=feedback_text,
                mood=mood,
                date=date
            )
            count += 1
    
    print(f"✓ Loaded {count} feedback entries")

def generate_predictions():
    """Generate ML predictions for students"""
    print("\nGenerating ML predictions...")
    
    students = db.get_all_students()
    
    for student in students:
        # Get student data
        attendance = db.get_student_attendance(student['student_id'])
        avg_marks = db.get_student_average_marks(student['student_id'])
        
        # Simulate ML prediction
        study_hours = random.uniform(5, 35)
        assignments_completed = random.uniform(50, 100)
        
        # Calculate predicted score (simplified logic)
        predicted_score = (
            0.3 * attendance +
            0.4 * avg_marks +
            0.2 * study_hours * 2 +
            0.1 * assignments_completed
        )
        predicted_score = min(100, max(0, predicted_score + random.uniform(-10, 10)))
        
        # Determine risk level
        if predicted_score < 50 or attendance < 65:
            risk_level = "At Risk"
        elif predicted_score < 70 or attendance < 75:
            risk_level = "Needs Improvement"
        else:
            risk_level = "Safe"
        
        db.save_prediction(
            student_id=student['student_id'],
            predicted_score=predicted_score,
            risk_level=risk_level,
            study_hours=study_hours,
            assignments_completed=assignments_completed
        )
    
    print(f"✓ Generated predictions for {len(students)} students")

def main():
    """Main setup function"""
    print("="*70)
    print("SMART CLASSROOM ASSISTANT - MongoDB Setup")
    print("="*70)
    print("\nThis script will initialize the database with demo data")
    print("\nMake sure MongoDB is running before proceeding!")
    print("  - Local: mongod should be running")
    print("  - Atlas: Check connection string in database.py")
    print("="*70)
    
    response = input("\nProceed with setup? (yes/no): ").strip().lower()
    if response not in ['yes', 'y']:
        print("Setup cancelled.")
        return
    
    try:
        # Test connection
        db.users.find_one()
        print("\n✓ MongoDB connection successful!\n")
    except Exception as e:
        print(f"\n✗ MongoDB connection failed: {e}")
        print("\nPlease ensure MongoDB is running and try again.")
        return
    
    # Run setup functions
    create_demo_users()
    load_demo_attendance()
    load_demo_marks()
    load_demo_feedbacks()
    generate_predictions()
    
    print("\n" + "="*70)
    print("SETUP COMPLETE!")
    print("="*70)
    print("\nDemo Credentials:")
    print("  Teacher: teacher@demo.com / teacher123")
    print("  Students: amit@demo.com, priya@demo.com, john@demo.com (all use: student123)")
    print("\nYou can now run the Streamlit app:")
    print("  streamlit run app/streamlit_app.py")
    print("="*70)

if __name__ == "__main__":
    main()
