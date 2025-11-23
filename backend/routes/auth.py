from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from models.user import User

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    data = request.get_json()
    
    print(f"=== REGISTRATION ATTEMPT ===")
    print(f"Data: {data}")
    
    # Validate input
    required_fields = ['name', 'phone', 'password', 'user_type', 'location']
    if not all(field in data for field in required_fields):
        print(f"ERROR: Missing required fields")
        return jsonify({'error': 'Missing required fields'}), 400
    
    # Check if user already exists
    existing_user = User.get_user_by_phone(data['phone'])
    if existing_user:
        print(f"ERROR: Phone {data['phone']} already registered")
        return jsonify({'error': 'Phone number already registered'}), 400
    
    # Create user
    user_id = User.create_user(
        name=data['name'],
        phone=data['phone'],
        password=data['password'],
        user_type=data['user_type'],
        location=data['location'],
        language=data.get('language', 'Kinyarwanda')
    )
    
    if user_id:
        print(f"✅ User registered successfully! ID: {user_id}")
        return jsonify({
            'message': 'Registration successful',
            'user_id': user_id
        }), 201
    else:
        print(f"ERROR: Registration failed")
        return jsonify({'error': 'Registration failed'}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """Login user"""
    data = request.get_json()
    
    print(f"=== LOGIN ATTEMPT ===")
    print(f"Phone: {data.get('phone')}")
    
    # Validate input
    if not data.get('phone') or not data.get('password'):
        print("ERROR: Missing phone or password")
        return jsonify({'error': 'Phone and password required'}), 400
    
    # Get user
    user = User.get_user_by_phone(data['phone'])
    print(f"User found: {user is not None}")
    
    if not user:
        print("ERROR: User not found in database")
        return jsonify({'error': 'Invalid phone or password'}), 401
    
    print(f"User details: {user['name']}, Type: {user['user_type']}")
    
    # Verify password
    password_valid = User.verify_password(data['password'], user['password_hash'])
    print(f"Password valid: {password_valid}")
    
    if not password_valid:
        print("ERROR: Invalid password")
        return jsonify({'error': 'Invalid phone or password'}), 401
    
    # Create access token
    access_token = create_access_token(identity=str(user['user_id']))
    print(f"✅ LOGIN SUCCESSFUL! Token created for user_id: {user['user_id']}")
    print(f"✅ Returning access_token in response")
    
    return jsonify({
        'message': 'Login successful',
        'access_token': access_token,
        'user': {
            'user_id': user['user_id'],
            'name': user['name'],
            'phone': user['phone'],
            'user_type': user['user_type'],
            'location': user['location'],
            'language': user['language']
        }
    }), 200