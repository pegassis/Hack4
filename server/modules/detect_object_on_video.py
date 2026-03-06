from ultralytics import YOLO
import cv2
import math
import cvzone
import os
import numpy as np

# Import SORT tracker from local modules directory
import os
import sys

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(__file__))
from sort import Sort

# Global variables for accident tracking
_accident_events = []
_tracker = None
_model = None

# Vehicle classes in COCO format (car, motorbike, bus, truck)
VEHICLE_CLASSES = [2, 3, 5, 7]  # car, motorbike, bus, truck
VEHICLE_NAMES = {2: "car", 3: "motorbike", 5: "bus", 7: "truck"}

# Collision detection threshold (IOU) - higher value means collision is detected only when vehicles actually collide
COLLISION_IOU_THRESHOLD = 2

# Tracker IOU threshold for SORT algorithm
TRACKER_IOU_THRESHOLD = 0.3

# Motion analysis threshold
SUDDEN_STOP_THRESHOLD = 0.368  # If velocity drops by this factor in 3 frames

# Confidence threshold - lowered to detect more objects
CONFIDENCE_THRESHOLD = 0.1

# Initialize model and tracker
def init_model_and_tracker():
    global _model, _tracker
    if _model is None:
        _model = YOLO('./models/yolov8n.pt')  # Use standard YOLOv8 model
    if _tracker is None:
        _tracker = Sort(max_age=20, min_hits=3, iou_threshold=TRACKER_IOU_THRESHOLD)
    return _model, _tracker

def calculate_iou(box1, box2):
    """Calculate Intersection over Union between two boxes [x1, y1, x2, y2]"""
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])
    
    intersection = max(0, x2 - x1) * max(0, y2 - y1)
    
    box1_area = (box1[2] - box1[0]) * (box1[3] - box1[1])
    box2_area = (box2[2] - box2[0]) * (box2[3] - box2[1])
    
    union = box1_area + box2_area - intersection
    
    if union == 0:
        return 0
    return intersection / union

def detect_collision(boxes, vehicle_indices):
    """Detect collisions between vehicles using IOU"""
    collisions = []
    for i in range(len(vehicle_indices)):
        for j in range(i + 1, len(vehicle_indices)):
            idx1, idx2 = vehicle_indices[i], vehicle_indices[j]
            iou = calculate_iou(boxes[idx1], boxes[idx2])
            if iou > COLLISION_IOU_THRESHOLD:
                collisions.append((idx1, idx2, iou))
    return collisions

class VehicleTracker:
    """Track vehicle motion to detect sudden stops/impacts"""
    def __init__(self, max_history=5):
        self.tracks = {}  # track_id -> list of (center_x, center_y, timestamp)
        self.max_history = max_history
        self.velocities = {}  # track_id -> velocity history
        
    def update(self, tracker_results):
        """Update track history and detect sudden velocity changes"""
        new_velocities = {}
        
        for result in tracker_results:
            x1, y1, x2, y2, track_id = result
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            
            if track_id not in self.tracks:
                self.tracks[track_id] = []
                self.velocities[track_id] = []
            
            # Add position to history
            self.tracks[track_id].append((cx, cy))
            if len(self.tracks[track_id]) > self.max_history:
                self.tracks[track_id].pop(0)
            
            # Calculate velocity if we have enough history
            if len(self.tracks[track_id]) >= 2:
                history = self.tracks[track_id]
                dx = history[-1][0] - history[-2][0]
                dy = history[-1][1] - history[-2][1]
                velocity = math.sqrt(dx**2 + dy**2)
                self.velocities[track_id].append(velocity)
                if len(self.velocities[track_id]) > 3:
                    self.velocities[track_id].pop(0)
                new_velocities[track_id] = velocity
        
        # Detect sudden stops (potential accidents)
        sudden_stops = []
        for track_id, velocities in self.velocities.items():
            if len(velocities) >= 3:
                avg_velocity = sum(velocities[:-1]) / len(velocities[:-1])
                current_velocity = velocities[-1]
                if avg_velocity > 5 and current_velocity < avg_velocity * SUDDEN_STOP_THRESHOLD:
                    sudden_stops.append(track_id)
        
        return sudden_stops

# Global vehicle tracker
_vehicle_tracker = None

def get_vehicle_tracker():
    global _vehicle_tracker
    if _vehicle_tracker is None:
        _vehicle_tracker = VehicleTracker()
    return _vehicle_tracker

def reset_accident_detection():
    """Reset accident events for new video"""
    global _accident_events, _tracker, _vehicle_tracker
    _accident_events = []
    _tracker = None
    _vehicle_tracker = None
    init_model_and_tracker()

def get_accident_events():
    """Get all detected accident events"""
    return _accident_events

def detect_object_on_video(video_path):
    global _accident_events
    video_capture = video_path
    cap = cv2.VideoCapture(video_capture)
    frame_width = int(cap.get(3))
    frame_height = int(cap.get(4))

    # Initialize model and tracker
    model, tracker = init_model_and_tracker()
    vehicle_tracker = get_vehicle_tracker()
    
    # Reset accident events
    _accident_events = []
    
    print(f"🎬 Starting video processing: {video_path}")
    print(f"⚡ Video will CONTINUE even after accident detection - no early termination")
    
    # Class names from COCO
    classNames = ["person", "bicycle", "car", "motorbike", "bus", "train", "truck", "boat",
                  "traffic light", "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat",
                  "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe", "backpack", "umbrella",
                  "handbag", "tie", "suitcase", "frisbee", "skis", "snowboard", "sports ball", "kite", "baseball bat",
                  "baseball glove", "skateboard", "surfboard", "tennis racket", "bottle", "wine glass", "cup",
                  "fork", "knife", "spoon", "bowl", "banana", "apple", "sandwich", "orange", "broccoli",
                  "carrot", "hot dog", "pizza", "donut", "cake", "chair", "sofa", "pottedplant", "bed",
                  "diningtable", "toilet", "tvmonitor", "laptop", "mouse", "remote", "keyboard", "cell phone",
                  "microwave", "oven", "toaster", "sink", "refrigerator", "book", "clock", "vase", "scissors",
                  "teddy bear", "hair drier", "toothbrush"
                  ]
    
    frame_count = 0
    accident_frame_count = 0
    draw_skip_counter = 0
    DRAW_EVERY_N_FRAMES = 5  # Only draw bounding boxes every 5 frames for better performance
    
    # Dictionary to track vehicle types by track ID
    track_id_to_vehicle_type = {}
    
    while True:
        sucess, img = cap.read()
        if not sucess:
            break
        frame_count += 1
        
        # Skip drawing on every frame to improve performance - only draw every N frames
        draw_skip_counter += 1
        should_draw = draw_skip_counter >= DRAW_EVERY_N_FRAMES
        if should_draw:
            draw_skip_counter = 0
        
        results = model(img, stream=True)
        
        # Prepare detections
        detections = np.empty((0, 5))
        vehicle_boxes = []
        vehicle_indices = []
        detection_classes = []  # Track class for each detection
        box_to_class = {}  # Map detection box coordinates to class
        
        det_index = 0
        for r in results:
            boxes = r.boxes
            for box in boxes:
                x1, y1, x2, y2 = box.xyxy[0]
                x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                w, h = x2 - x1, y2 - y1

                conf = math.ceil((box.conf[0] * 100)) / 100
                cls = int(box.cls[0])
                
                # Only track vehicles
                if cls in VEHICLE_CLASSES:
                    label = classNames[cls].upper()
                    
                    if conf > CONFIDENCE_THRESHOLD:  # Use variable threshold
                        # Only draw detection boxes every N frames for performance
                        if should_draw:
                            cvzone.cornerRect(img, (x1, y1, w, h))
                            cvzone.putTextRect(img, f'{label} {conf}', (max(0, x1), max(35, y1)), colorR=(0, 165, 255))
                        
                        currentArray = np.array([x1, y1, x2, y2, conf])
                        detections = np.vstack((detections, currentArray))
                        vehicle_boxes.append([x1, y1, x2, y2])
                        vehicle_indices.append(len(detections) - 1)
                        detection_classes.append(cls)  # Track the class for this detection
                        box_to_class[det_index] = cls  # Map index to class
                        det_index += 1
        
        # Update tracker
        trackerResults = tracker.update(detections)
        
        # Update vehicle type information for tracked vehicles
        for result in trackerResults:
            x1, y1, x2, y2, track_id = result
            track_id = int(track_id)
            x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
            
            # Find which detection this tracker result came from by matching all coordinates
            best_match_idx = -1
            best_match_dist = float('inf')
            
            for det_idx, det in enumerate(detections):
                det_x1, det_y1, det_x2, det_y2, conf = det
                det_x1, det_y1, det_x2, det_y2 = int(det_x1), int(det_y1), int(det_x2), int(det_y2)
                # Calculate distance between boxes (sum of squared differences)
                distance = (x1 - det_x1)**2 + (y1 - det_y1)**2 + (x2 - det_x2)**2 + (y2 - det_y2)**2
                if distance < best_match_dist:
                    best_match_dist = distance
                    best_match_idx = det_idx
            
            # Update vehicle type if we found a good match
            if best_match_idx >= 0 and best_match_dist < 100:  # Distance threshold
                if best_match_idx in box_to_class:
                    track_id_to_vehicle_type[track_id] = box_to_class[best_match_idx]
        
        # Update vehicle tracker for motion analysis
        sudden_stops = vehicle_tracker.update(trackerResults)
        
        # Detect collisions
        collisions = detect_collision(vehicle_boxes, vehicle_indices) if len(vehicle_boxes) > 1 else []
        
        # Check for accidents
        is_accident = len(collisions) > 0 or len(sudden_stops) > 0
        
        # Draw tracked vehicles
        if should_draw:
            for result in trackerResults:
                x1, y1, x2, y2, id = result
                x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                id = int(id)
                w, h = x2 - x1, y2 - y1
                
                # Get vehicle type from tracking dictionary
                vehicle_type = classNames[track_id_to_vehicle_type.get(id, 2)].upper() if id in track_id_to_vehicle_type else "VEHICLE"
                
                # Draw bounding box with vehicle type
                if id in sudden_stops:
                    # Red for sudden stop
                    cvzone.cornerRect(img, (x1, y1, w, h), colorR=(255, 0, 0), thickness=3)
                    cvzone.putTextRect(img, f'{vehicle_type} SUDDEN STOP!', (max(0, x1), max(35, y1)), colorR=(255, 0, 0), scale=1.5)
                else:
                    # Green for normal tracking
                    cvzone.cornerRect(img, (x1, y1, w, h), colorR=(0, 255, 0))
                    cvzone.putTextRect(img, f'{vehicle_type}', (max(0, x1), max(35, y1)), colorR=(0, 255, 0))
                
                # Draw center point
                cx, cy = x1 + w // 2, y1 + h // 2
                cv2.circle(img, (cx, cy), 5, (0, 255, 0), cv2.FILLED)
            
            # Draw collision boxes
            for idx1, idx2, iou in collisions:
                box1 = vehicle_boxes[vehicle_indices.index(idx1)]
                box2 = vehicle_boxes[vehicle_indices.index(idx2)]
                
                # Draw red rectangle around colliding vehicles
                cv2.rectangle(img, (box1[0], box1[1]), (box1[2], box1[3]), (0, 0, 255), 3)
                cv2.rectangle(img, (box2[0], box2[1]), (box2[2], box2[3]), (0, 0, 255), 3)
                
                # Draw collision indicator
                mid_x = (box1[0] + box2[2]) // 2
                mid_y = (box1[1] + box2[3]) // 2
                cv2.putText(img, f'COLLISION! IOU:{iou:.2f}', (mid_x - 50, mid_y - 20), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)
        
        # If accident detected, add alert overlay - BUT only on FIRST detection to avoid slowing down video
        if is_accident:
            accident_frame_count += 1
            
            # Log accident detection but CONTINUE processing the video
            print(f"⚠️ Accident detected at frame {frame_count} - CONTINUING video processing...")
            
            # Only draw warning banner on FIRST accident frame to keep video flowing smoothly
            # This prevents the video from appearing to pause due to heavy processing on every frame
            if accident_frame_count == 1:
                # Draw warning banner only once
                overlay = img.copy()
                cv2.rectangle(overlay, (0, 0), (frame_width, 80), (0, 0, 255), -1)
                cv2.addWeighted(overlay, 0.5, img, 0.5, 0, img)
                
                # Add warning text
                cv2.putText(img, '⚠️ ACCIDENT DETECTED! ⚠️', (frame_width // 2 - 200, 50), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)
            
            # Add to accident events (debounce - only add every 30 frames)
            if accident_frame_count % 30 == 1:
                _accident_events.append({
                    'frame': frame_count,
                    'type': 'collision' if len(collisions) > 0 else 'sudden_stop',
                    'timestamp': cv2.getTickCount() / cv2.getTickFrequency()
                })
        else:
            # Log normal processing to confirm video is continuing
            if frame_count % 100 == 0:
                print(f"📹 Processing frame {frame_count} - Video continuing normally...")
        
        # NOTE: Video continues processing regardless of accident detection
        # No break statement here - the video will continue until all frames are processed
        
        # Add frame counter
        cv2.putText(img, f'Frame: {frame_count}', (10, frame_height - 20), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        yield img

cv2.destroyAllWindows()

