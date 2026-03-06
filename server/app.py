from flask import request, Response, Flask, jsonify, session, send_from_directory
from flask_mail import Mail, Message
from flask_cors import CORS, cross_origin
from blueprints.auth.auth import auth_bp
from blueprints.accident.accident import accident_bp
from blueprints.public.public import public_bp
from blueprints.emails.emails import emails

# AUTH AND MONGODB
from bson import ObjectId
from pymongo import MongoClient
from flask_jwt_extended import JWTManager, create_access_token, get_jwt_identity, jwt_required
import datetime
import os
from dotenv import load_dotenv

load_dotenv()

# Create upload folder if it doesn't exist
UPLOAD_FOLDER = 'static/videos'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
    print(f"✅ Created upload folder: {UPLOAD_FOLDER}")

# MongoDB Connection
try:
    client = MongoClient("localhost", 27017, serverSelectionTimeoutMS=2000)
    client.server_info()  # Test connection
    mongo_db = client.flask_database
    print("✅ MongoDB connected successfully")
except Exception as e:
    print(f"⚠️ MongoDB connection failed: {e}")
    print("⚠️ The app will run but database operations will fail")
    mongo_db = None

# CLOUDINARY
import cloudinary
import cloudinary.api

app = Flask(__name__, static_folder='static')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# JWT... 
jwt = JWTManager(app)
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = datetime.timedelta(days=1)

# MAIL...
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 465
app.config['MAIL_USERNAME'] = os.getenv('EMAIL')
app.config['MAIL_PASSWORD'] = os.getenv('PASSWORD')
app.config['MAIL_USE_TLS'] = False
app.config['MAIL_USE_SSL'] = True
mail = Mail(app)

# ALL BLUEPRINTS...
app.register_blueprint(auth_bp)
app.register_blueprint(accident_bp)
app.register_blueprint(public_bp)
app.register_blueprint(emails)

# Setup collections if MongoDB is available
if mongo_db:
    accidents_collection = mongo_db.accidents
    users_collection = mongo_db.users
else:
    accidents_collection = None
    users_collection = None

# CORS Configuration
CORS(app, 
     origins=["http://localhost:3000", "http://localhost:3001", "http://localhost:3002", "http://localhost:3003", "http://localhost:3004", "http://localhost:3005", 
              "http://127.0.0.1:3000", "http://127.0.0.1:3001", "http://127.0.0.1:3002", "http://127.0.0.1:3003", "http://127.0.0.1:3004", "http://127.0.0.1:3005"],
     supports_credentials=True,
     allow_headers=['Content-Type', 'Authorization'],
     methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'])

if __name__ == '__main__':
    print("\n" + "="*50)
    print("🚀 Starting Accident Detection Server")
    print("="*50)
    print(f"📁 Upload folder: {os.path.abspath(UPLOAD_FOLDER)}")
    print("🔗 Server: http://127.0.0.1:8080")
    print("="*50 + "\n")
    app.run(debug=True, port=8080)