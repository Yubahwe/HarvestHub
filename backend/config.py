import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'your-secret-key-here')
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key-here')
    
    # JWT Configuration - Token lasts 24 hours
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    
    # SQL Server configuration
    DB_SERVER = os.getenv('DB_SERVER', 'DESKTOP-0VSKLP7\\SQLEXPRESS')
    DB_NAME = os.getenv('DB_NAME', 'harvesthub')
    DB_DRIVER = os.getenv('DB_DRIVER', 'ODBC Driver 17 for SQL Server')
    
    # If you have SQL Server authentication (username/password)
    DB_USER = os.getenv('DB_USER', '')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    
    # Set to True if using Windows Authentication (recommended)
    USE_WINDOWS_AUTH = os.getenv('USE_WINDOWS_AUTH', 'True').lower() == 'true'