from flask import Blueprint, jsonify, request
from datetime import datetime
from bson import ObjectId
from pymongo import MongoClient
import base64
from flask_cors import cross_origin

# Blueprint and the mongo db collection setup...
accident_bp = Blueprint('accident', __name__, url_prefix='/api/v1/accident')

# Try to connect to MongoDB
try:
    client = MongoClient("localhost", 27017, serverSelectionTimeoutMS=2000)
    client.server_info()
    mongo_db = client.flask_database
    accidents_collection = mongo_db.accidents
    users_collection = mongo_db.users
    mongodb_available = True
    print("✅ MongoDB connected for accidents")
except Exception as e:
    print(f"⚠️ MongoDB not available for accidents: {e}")
    print("ℹ️ Using demo accident data")
    mongodb_available = False
    accidents_collection = None
    users_collection = None

# Demo accident data when MongoDB is not available
DEMO_ACCIDENTS = [
    {
        "id": "demo_accident_001",
        "address": "Main Street, Downtown Area",
        "city": "Kathmandu",
        "latitude": 27.7172,
        "longitude": 85.3240,
        "severityInPercentage": 85.5,
        "severity": "High",
        "date": datetime.now(),
        "image_url": "https://via.placeholder.com/400x300?text=Accident+Detection+Sample+1"
    },
    {
        "id": "demo_accident_002",
        "address": "Ring Road, East Side",
        "city": "Kathmandu",
        "latitude": 27.7245,
        "longitude": 85.3410,
        "severityInPercentage": 72.3,
        "severity": "Medium",
        "date": datetime.now(),
        "image_url": "https://via.placeholder.com/400x300?text=Accident+Detection+Sample+2"
    },
    {
        "id": "demo_accident_003",
        "address": "Thamel Street, Tourist Zone",
        "city": "Kathmandu",
        "latitude": 27.7160,
        "longitude": 85.2845,
        "severityInPercentage": 92.1,
        "severity": "Critical",
        "date": datetime.now(),
        "image_url": "https://via.placeholder.com/400x300?text=Accident+Detection+Sample+3"
    },
    {
        "id": "demo_accident_004",
        "address": "Lazimpat, North Area",
        "city": "Kathmandu",
        "latitude": 27.7320,
        "longitude": 85.3180,
        "severityInPercentage": 65.8,
        "severity": "Medium",
        "date": datetime.now(),
        "image_url": "https://via.placeholder.com/400x300?text=Accident+Detection+Sample+4"
    },
    {
        "id": "demo_accident_005",
        "address": "Bhaktapur Road, Heritage Area",
        "city": "Bhaktapur",
        "latitude": 27.6735,
        "longitude": 85.4280,
        "severityInPercentage": 78.4,
        "severity": "High",
        "date": datetime.now(),
        "image_url": "https://via.placeholder.com/400x300?text=Accident+Detection+Sample+5"
    },
]

# CLOUDINARY
import cloudinary
import cloudinary.api
import cloudinary.uploader
import os
from dotenv import load_dotenv
load_dotenv()

# Create route
@accident_bp.route('/create', methods=['POST', 'OPTIONS'])
@cross_origin(supports_credentials=True)
def create_accident():
    if request.method == 'OPTIONS':
        return '', 204
        
    if request.method == 'POST':
        try:
            accident_data = request.get_json()

            if not mongodb_available:
                print("⚠️ MongoDB unavailable - accident data not saved to database")
                return jsonify({
                    "status": "success",
                    "message": "Accident logged (database unavailable in development mode)",
                    'image_url': "https://via.placeholder.com/400x300?text=Simulated+Detection"
                }), 201

            frame_base64 = accident_data.get('frame', '')
            frame_bytes = base64.b64decode(frame_base64)
            
            try:
                cloudinary.config(cloud_name = os.getenv('CLOUD_NAME'), api_key=os.getenv('API_KEY'), api_secret=os.getenv('API_SECRET'))
                cloudinary_response = cloudinary.uploader.upload(frame_bytes, folder="accident_frames")
                image_url = cloudinary_response['url']
            except Exception as e:
                print(f'Error uploading image to Cloudinary: {str(e)}')
                image_url = "https://via.placeholder.com/400x300?text=Detection+Frame"
                
            # framebytes = base64.b64decode(frame_base64)
            accidents_collection.insert_one({
                "address" : accident_data['address'],
                "city" : accident_data['city'],
                "latitude" : accident_data['latitude'],
                "longitude" : accident_data['longitude'],
                "severityInPercentage" : accident_data['severityInPercentage'],
                "severity" : accident_data['severity'],
                "date": datetime.now(),
                "image_url": image_url
            })
            return jsonify({
                "status": "success",
                "message": "Accident data saved successfully.",
                'image_url': image_url
            }), 201
        except Exception as e:
            print(f"❌ Error creating accident: {e}")
            return jsonify({
                "status": 'error',
                "message": str(e)
            }), 500
    else:
        return jsonify({
            "status": 'error',
            "message": 'Something went wrong.'
        }), 404

# List Route
@accident_bp.route('/all', methods=['GET'])
@cross_origin()
def get_all_accidents():
    try:
        if mongodb_available:
            allDatas = accidents_collection.find()
            return jsonify({
                "status": "success",
                "datas": [
                    {
                        "id": str(data['_id']),
                        "address": data['address'],
                        "city": data['city'],
                        "latitude": data['latitude'],
                        "longitude": data['longitude'],
                        "severityInPercentage": data['severityInPercentage'],
                        "severity": data['severity'],
                        "date": data['date'],
                        "image_url": data['image_url']
                    } for data in allDatas
                ]
            })
        else:
            # Return demo accident data for development
            print("📊 Returning demo accident data")
            return jsonify({
                "status": "success",
                "datas": DEMO_ACCIDENTS
            })
    except Exception as e:
        print(f"❌ Error fetching accidents: {e}")
        # Fallback to demo data
        return jsonify({
            "status": "success",
            "datas": DEMO_ACCIDENTS
        })


# Individual Accident Route
@accident_bp.route('/<accidentId>', methods=['GET', 'OPTIONS'])
@cross_origin()
def get_single_accident(accidentId):
    if request.method == 'OPTIONS':
        return '', 204
        
    try:
        if not mongodb_available:
            # Return demo accident data
            for demo in DEMO_ACCIDENTS:
                if demo["id"] == accidentId:
                    return jsonify({
                        "status": "success",
                        "data": demo
                    })
            return jsonify({
                "status": "error",
                "message": "Accident not found"
            }), 404

        accident_id = ObjectId(accidentId)
        accident = accidents_collection.find_one({"_id": accident_id})
        if accident:
            return jsonify({
                "status": "success",
                "data": {
                    "id": str(accident['_id']),
                    "address": accident['address'],
                    "city": accident['city'],
                    "latitude": accident['latitude'],
                    "longitude": accident['longitude'],
                    "severityInPercentage": accident['severityInPercentage'],
                    "severity": accident['severity'],
                    "date": accident['date'],
                    "image_url": accident['image_url']
                }
            })
        else:
            return jsonify({
                "status": "error",
                "message": "Accident not found"
            }), 404
    except Exception as e:
        print(f"❌ Error fetching accident: {e}")
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500
