import bcrypt
from utils.database import execute_query  

class User:
    @staticmethod
    def create_user(name, phone, password, user_type, location, language='Kinyarwanda'):
        """Create a new user"""
        # Hash password - FIX: decode to string
        password_hash = bcrypt.hashpw(
            password.encode('utf-8'), 
            bcrypt.gensalt()
        ).decode('utf-8')  # ← ADDED .decode('utf-8')
        
        query = """
        INSERT INTO users (name, phone, password_hash, user_type, location, language)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        params = (name, phone, password_hash, user_type, location, language)
        
        user_id = execute_query(query, params)
        return user_id
    
    @staticmethod
    def get_user_by_phone(phone):
        """Get user by phone number"""
        query = "SELECT * FROM users WHERE phone = ?"
        users = execute_query(query, (phone,))
        return users[0] if users else None
    
    @staticmethod
    def get_user_by_id(user_id):  # ← NEW METHOD ADDED
        """Get user by user_id"""
        query = "SELECT * FROM users WHERE user_id = ?"
        users = execute_query(query, (user_id,))
        return users[0] if users else None  # ← Return first user or None
    
    @staticmethod
    def verify_password(password, password_hash):
        """Verify password against hash"""
        # Handle both string and bytes
        if isinstance(password_hash, str):
            password_hash = password_hash.encode('utf-8')
        return bcrypt.checkpw(password.encode('utf-8'), password_hash)