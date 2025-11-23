from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from config import Config
from routes.auth import auth_bp
from routes.crops import crops_bp
from routes.inquiries import inquiries_bp
from routes.payments import payments_bp

app = Flask(__name__)
app.config.from_object(Config)

# JWT Configuration
app.config['JWT_TOKEN_LOCATION'] = ['headers']
app.config['JWT_HEADER_NAME'] = 'Authorization'
app.config['JWT_HEADER_TYPE'] = 'Bearer'
app.config['JWT_IDENTITY_CLAIM'] = 'sub'

# Enable CORS - Allow all for development
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Initialize JWT
jwt = JWTManager(app)

# JWT Error Handlers - THESE WILL SHOW US THE PROBLEM
@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    print("❌ JWT ERROR: Token has expired")
    return jsonify({'error': 'Token has expired'}), 401

@jwt.invalid_token_loader
def invalid_token_callback(error):
    print(f"❌ JWT ERROR: Invalid token - {error}")
    return jsonify({'error': f'Invalid token: {error}'}), 422

@jwt.unauthorized_loader
def unauthorized_callback(error):
    print(f"❌ JWT ERROR: No authorization header - {error}")
    return jsonify({'error': f'Missing authorization: {error}'}), 401

@jwt.revoked_token_loader
def revoked_token_callback(jwt_header, jwt_payload):
    print("❌ JWT ERROR: Token has been revoked")
    return jsonify({'error': 'Token has been revoked'}), 401

# Log all incoming requests
@app.before_request
def log_request():
    print(f"\n{'='*60}")
    print(f"📥 {request.method} {request.path}")
    print(f"Headers: {dict(request.headers)}")
    if request.data:
        print(f"Body: {request.get_data(as_text=True)[:200]}")
    print(f"{'='*60}\n")

# Register blueprints
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(crops_bp, url_prefix='/api/crops')
app.register_blueprint(inquiries_bp, url_prefix='/api/inquiries')
app.register_blueprint(payments_bp, url_prefix='/api/payments')

@app.route('/')
def home():
    return {'message': 'HarvestHub API is running!'}, 200

if __name__ == '__main__':
    app.run(debug=True, port=5000, host='127.0.0.1')