import json
from flask import Blueprint, Response, jsonify, request, current_app, session
from flask_cors import cross_origin
from modules.detect_object_on_video import detect_object_on_video, get_accident_events, reset_accident_detection
from PIL import Image
import os
from ultralytics import YOLO
from werkzeug.utils import secure_filename
import cv2
import threading

# PUBLIC BLUEPRINT...
public_bp = Blueprint('public',__name__, url_prefix='/api/v1/public')

# Store current video path for accident detection
_current_video_path = None
_processing_lock = threading.Lock()

# DETECT OBJECT ON IMAGE
def detect_object_on_image(image_file):
    # model = YOLO('./models/yolov8n.pt')
    model = YOLO('./models/i1-yolov8s.pt')
    results = model.predict(image_file)
    result = results[0]
    output = []
    for box in result.boxes:
        x1,y1,x2,y2 = [
            round(x) for x in box.xyxy[0].tolist()
        ]
        class_id = box.cls[0].item()
        prob = round(box.conf[0].item(),2)
        output.append([
            x1,y1,x2,y2,result.names[class_id],prob
        ])
    return output

# GENERATE FRAMES
def generate_frames(path_x = ''):
    try:
        print(f"🎬 Processing video: {path_x}")
        yolo_output = detect_object_on_video(path_x)
        frame_count = 0
        for detection_ in yolo_output:
            frame_count += 1
            if frame_count % 30 == 0:
                print(f"📹 Processed {frame_count} frames...")
                
            ref,buffer=cv2.imencode('.jpg',detection_)

            frame=buffer.tobytes()
            yield (b'--frame\r\n'
                        b'Content-Type: image/jpeg\r\n\r\n' + frame +b'\r\n')
        print(f"✅ Completed processing {frame_count} frames")
        print(f"✅ Video continued through all frames - no early termination on accident detection")
    except Exception as e:
        print(f"❌ Error in generate_frames: {str(e)}")
        import traceback
        traceback.print_exc()
        
# ROUTES FOR HOME...
@public_bp.route('/',methods=['GET'])
@cross_origin()
def return_home():
    return jsonify({
        "message": "Welcome to home api page."
    })

# ROUTES FOR APPLY MODEL...
@public_bp.route('/apply-model', methods=['POST', 'OPTIONS'])
@cross_origin()
def detect_object():
    if request.method == 'OPTIONS':
        return '', 204
    
    try:
        if 'image' not in request.files:
            return jsonify({"status": "error", "message": "No file part"}), 400
            
        image_file = request.files['image']
        if image_file.filename == '':
            return jsonify({"status": "error", "message": "No selected file"}), 400
        
        boxes = detect_object_on_image(Image.open(image_file.stream))
        return Response(
            json.dumps(boxes),
            mimetype='application/json'
        )
    except Exception as e:
        print(f"❌ Detection error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "status": 'error',
            'message': str(e)
        }), 500

# ROUTES FOR UPLOAD VIDEO...
@public_bp.route('/upload-video', methods=['POST', 'OPTIONS'])
@cross_origin()
def api_video():
    print('runnnnner on')
    print(f"Request method: {request.method}")
    print(f"Files received: {list(request.files.keys())}")
    
    if request.method == 'OPTIONS':
        return '', 204
    
    try:
        if 'image' not in request.files:
            return jsonify({"status": "error", "message": "No file part"}), 400
        
        video_file = request.files['image']
        
        if video_file.filename == '':
            return jsonify({"status": "error", "message": "No selected file"}), 400
        
        # Sanitize filename - remove special characters that break URLs
        original_filename = video_file.filename
        safe_filename = secure_filename(original_filename)
        
        # If filename becomes empty after sanitization, create a safe one
        if not safe_filename:
            import uuid
            ext = original_filename.split('.')[-1] if '.' in original_filename else 'mp4'
            safe_filename = f"video_{uuid.uuid4().hex[:8]}.{ext}"
        
        print(f"📁 Original filename: {original_filename}")
        print(f"📁 Safe filename: {safe_filename}")
        
        video_file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], safe_filename))
        
        print(f"✅ File saved successfully: {safe_filename}")
        
        return Response(
            json.dumps({
                "status": "success",
                "path": safe_filename,
                "message": "File uploaded successfully"
            }),
            mimetype='application/json'
        ), 200
        
    except Exception as e:
        print(f"❌ Upload error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500
    
# ROUTES FOR SHOW VIDEO...
@public_bp.route('/show-video/static/videos/<path:path>', methods=['GET', 'OPTIONS'])
@cross_origin()
def show_video(path):
    print('🔥🔥🔥🔥🔥🔥🔥🔥🔥🔥 Starting video stream for:', path)
    
    if request.method == 'OPTIONS':
        return '', 204
    
    final_path = 'static/videos/' + path
    
    # Check if file exists
    if not os.path.exists(final_path):
        print(f"❌ File not found: {final_path}")
        return jsonify({"error": f"File not found: {final_path}"}), 404
    
    print(f"✅ File found: {final_path}")
    
    def generate_video_stream():
        try:
            for frame in generate_frames(path_x=final_path):
                yield frame
        except Exception as e:
            print(f"❌ Error generating frames: {str(e)}")
            import traceback
            traceback.print_exc()
    
    response = Response(
        generate_video_stream(), 
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response  
    
# ROUTES FOR WEBCAM...
@public_bp.route('/webcam', methods=['GET'])
@cross_origin()
def api_webcam():
    return Response(generate_frames(path_x=0), mimetype='multipart/x-mixed-replace; boundary=frame')

# ROUTES FOR ACCIDENT NOTIFICATIONS...
@public_bp.route('/accident-notifications', methods=['GET', 'OPTIONS'])
@cross_origin()
def get_accident_notifications():
    """Get accident notifications - polls for new accidents"""
    if request.method == 'OPTIONS':
        return '', 204
    
    try:
        accidents = get_accident_events()
        return jsonify({
            "status": "success",
            "accidents": accidents,
            "count": len(accidents)
        })
    except Exception as e:
        print(f"❌ Error getting accident notifications: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

# ROUTES FOR RESET ACCIDENT DETECTION...
@public_bp.route('/reset-accident-detection', methods=['POST', 'OPTIONS'])
@cross_origin()
def reset_accident():
    """Reset accident detection for new video"""
    if request.method == 'OPTIONS':
        return '', 204
    
    try:
        reset_accident_detection()
        return jsonify({
            "status": "success",
            "message": "Accident detection reset successfully"
        })
    except Exception as e:
        print(f"❌ Error resetting accident detection: {str(e)}")
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500
