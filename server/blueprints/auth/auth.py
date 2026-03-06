import hashlib
from flask import Blueprint, jsonify, request
from flask_cors import cross_origin
from bson import ObjectId
from flask_jwt_extended import create_access_token
from pymongo import MongoClient

auth_bp = Blueprint('auth', __name__, url_prefix='/api/v1/auth')

# Try to connect to MongoDB
try:
    client = MongoClient("localhost", 27017, serverSelectionTimeoutMS=2000)
    client.server_info()
    mongo_db = client.flask_database
    users_collection = mongo_db.users
    accidents_collection = mongo_db.accidents
    mongodb_available = True
    print("✅ MongoDB connected for auth")
except Exception as e:
    print(f"⚠️ MongoDB not available for auth: {e}")
    print("ℹ️ Using development demo credentials")
    mongodb_available = False
    users_collection = None
    accidents_collection = None

# Development/Demo credentials when MongoDB is not available
DEMO_USERS = {
    'gurungebraj22@gmail.com': hashlib.sha256('Test@1234'.encode('utf-8')).hexdigest(),
    'test@example.com': hashlib.sha256('Test@1234'.encode('utf-8')).hexdigest(),
    'admin': hashlib.sha256('admin123'.encode('utf-8')).hexdigest(),
    'admin@gmail.com': hashlib.sha256('admin123'.encode('utf-8')).hexdigest(),
}

# Route for the user to login...
@auth_bp.route('/login', methods=['POST', 'OPTIONS'])
@cross_origin(supports_credentials=True)
def login():
    if request.method == 'OPTIONS':
        return '', 204
        
    login_details = request.get_json()
    username = login_details.get('username', '')
    password = login_details.get('password', '')
    
    if not username or not password:
        return jsonify({'msg': 'Username and password required'}), 400
    
    # Try MongoDB first if available
    if mongodb_available:
        try:
            user_from_db = users_collection.find_one({'username': username})
            if user_from_db:
                encrypted_password = hashlib.sha256(password.encode('utf-8')).hexdigest()
                if encrypted_password == user_from_db['password']:
                    access_token = create_access_token(identity=user_from_db['username'])
                    return jsonify(access_token=access_token), 200
                else:
                    return jsonify({'msg': 'The username or password is incorrect'}), 401
            else:
                return jsonify({'msg': "User does not exist"}), 404
        except Exception as e:
            print(f"❌ MongoDB query error: {e}")
            return jsonify({'msg': 'Database error'}), 500
    else:
        # Use demo credentials for development
        encrypted_password = hashlib.sha256(password.encode('utf-8')).hexdigest()
        if username in DEMO_USERS and encrypted_password == DEMO_USERS[username]:
            access_token = create_access_token(identity=username)
            print(f"✅ Demo login successful for {username}")
            return jsonify(access_token=access_token), 200
        else:
            print(f"❌ Demo login failed for {username}")
            return jsonify({'msg': 'The username or password is incorrect'}), 401

# Route for the user to register...
@auth_bp.route('/register', methods=['POST', 'OPTIONS'])
@cross_origin(supports_credentials=True)
def register():
    if request.method == 'OPTIONS':
        return '', 204
        
    if not mongodb_available:
        return jsonify({'msg': 'Registration not available in development mode without MongoDB'}), 503
    
    new_user = request.get_json()
    if not new_user.get('username') or not new_user.get('password'):
        return jsonify({'msg': 'Username and password required'}), 400
    
    new_user['password'] = hashlib.sha256(new_user["password"].encode('utf-8')).hexdigest()
    doc = users_collection.find_one({"username": new_user["username"]})
    if not doc:
        users_collection.insert_one(new_user)
        return jsonify({'msg': 'User created successfully'}), 201
    else:
        return jsonify({'msg': 'User already exists'}), 409
