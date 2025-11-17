"""
Authentication utilities for JWT token management
"""
import jwt
import bcrypt
from datetime import datetime, timedelta

SECRET_KEY = 'your-secret-key-change-in-production'

def create_token(user_data):
    """Create JWT token"""
    payload = {
        'email': user_data['email'],
        'role': user_data['role'],
        'name': user_data['name'],
        'exp': datetime.utcnow() + timedelta(days=1)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm='HS256')

def verify_token(token):
    """Verify JWT token"""
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
    except:
        return None

def hash_password(password):
    """Hash password"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

def verify_password(password, hashed):
    """Verify password"""
    return bcrypt.checkpw(password.encode('utf-8'), hashed)
