# ---------------- VEHICLE + AMBULANCE DETECTION MODULE ----------------

from ultralytics import YOLO
import cv2
import torch
import os

# ---------------- GPU SETTINGS ----------------
torch.backends.cudnn.benchmark = True

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# ---------------- MODEL SETTINGS ----------------
VEHICLE_MODEL_NAME = "yolov8s.pt"
AMBULANCE_MODEL_PATH = r"C:\stss\Model\ambulance_model\best.pt"

CONF = 0.30
IOU = 0.4
IMG_SIZE = 960

VEHICLE_CLASSES = ["car", "bus", "truck", "motorcycle"]

print("Loading vehicle detection model...")
vehicle_model = YOLO(VEHICLE_MODEL_NAME)
vehicle_model.to(DEVICE)

print("Loading ambulance detection model...")
ambulance_model = YOLO(AMBULANCE_MODEL_PATH)
ambulance_model.to(DEVICE)

print("Running on:", DEVICE)


# ---------------- FRAME EXTRACTION ----------------
def extract_frame(video_path):

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        print("❌ Could not open:", video_path)
        return None

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    if total_frames == 0:
        cap.release()
        return None

    middle_frame = total_frames // 2
    cap.set(cv2.CAP_PROP_POS_FRAMES, middle_frame)

    ret, frame = cap.read()
    cap.release()

    if not ret:
        return None

    return frame


# ---------------- LOAD IMAGE ----------------
def load_image(image_path):

    frame = cv2.imread(image_path)

    if frame is None:
        print("❌ Could not read image:", image_path)

    return frame


# ---------------- AMBULANCE DETECTION ----------------
def detect_ambulance(frame_rgb):

    results = ambulance_model(frame_rgb, conf=0.4)

    ambulances = []

    for r in results:
        for box in r.boxes:

            x1, y1, x2, y2 = map(int, box.xyxy[0])
            confidence = float(box.conf)

            ambulances.append({
                "bbox": (x1, y1, x2, y2),
                "confidence": confidence
            })

    return ambulances


# ---------------- VEHICLE DETECTION ----------------
def detect_vehicles(file_path, visualize=False):

    if not os.path.exists(file_path):
        print("❌ File not found:", file_path)
        return {"count": 0, "vehicles": []}

    ext = file_path.lower().split(".")[-1]

    if ext in ["jpg", "jpeg", "png", "bmp"]:
        frame = load_image(file_path)
    else:
        frame = extract_frame(file_path)

    if frame is None:
        print("❌ Frame extraction failed")
        return {"count": 0, "vehicles": []}

    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    results = vehicle_model(
        frame_rgb,
        conf=CONF,
        iou=IOU,
        imgsz=IMG_SIZE,
        device=DEVICE
    )

    vehicle_count = 0
    detected_vehicles = []

    for r in results:
        for box in r.boxes:

            cls_id = int(box.cls)
            cls_name = vehicle_model.names[cls_id]

            if cls_name in VEHICLE_CLASSES:

                vehicle_count += 1

                x1, y1, x2, y2 = map(int, box.xyxy[0])

                detected_vehicles.append({
                    "type": cls_name,
                    "bbox": (x1, y1, x2, y2)
                })

                if visualize:
                    cv2.rectangle(frame_rgb, (x1, y1), (x2, y2), (0,255,0), 2)
                    cv2.putText(
                        frame_rgb,
                        cls_name,
                        (x1, y1-10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        (0,255,0),
                        2
                    )

    if visualize:
        frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
        cv2.imshow("Vehicle Detection", frame_bgr)
        cv2.waitKey(0)
        cv2.destroyAllWindows()

    return {
        "count": vehicle_count,
        "vehicles": detected_vehicles
    }


# ---------------- EMERGENCY VEHICLE DETECTION ----------------
def detect_emergency_vehicles(file_path, visualize=False):

    if not os.path.exists(file_path):
        print("❌ File not found:", file_path)
        return {
            "emergency_count": 0,
            "emergency_vehicles": [],
            "regular_count": 0,
            "regular_vehicles": [],
            "total_count": 0
        }

    ext = file_path.lower().split(".")[-1]

    if ext in ["jpg", "jpeg", "png", "bmp"]:
        frame = load_image(file_path)
    else:
        frame = extract_frame(file_path)

    if frame is None:
        print("❌ Frame extraction failed")
        return {
            "emergency_count": 0,
            "emergency_vehicles": [],
            "regular_count": 0,
            "regular_vehicles": [],
            "total_count": 0
        }

    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    # Detect vehicles
    vehicle_results = vehicle_model(
        frame_rgb,
        conf=CONF,
        iou=IOU,
        imgsz=IMG_SIZE,
        device=DEVICE
    )

    # Detect ambulances
    ambulances = detect_ambulance(frame_rgb)

    emergency_count = 0
    emergency_vehicles = []
    regular_count = 0
    regular_vehicles = []

    for r in vehicle_results:
        for box in r.boxes:

            cls_id = int(box.cls)
            cls_name = vehicle_model.names[cls_id]

            if cls_name in VEHICLE_CLASSES:

                x1, y1, x2, y2 = map(int, box.xyxy[0])
                confidence = float(box.conf)

                is_emergency = False
                emergency_type = None

                # Check overlap with ambulance boxes
                for amb in ambulances:

                    ax1, ay1, ax2, ay2 = amb["bbox"]

                    if not (x2 < ax1 or x1 > ax2 or y2 < ay1 or y1 > ay2):
                        is_emergency = True
                        emergency_type = "Ambulance"
                        break

                vehicle_data = {
                    "type": cls_name,
                    "bbox": (x1, y1, x2, y2),
                    "confidence": confidence,
                    "is_emergency": is_emergency,
                    "emergency_type": emergency_type
                }

                if is_emergency:
                    emergency_count += 1
                    emergency_vehicles.append(vehicle_data)

                    if visualize:
                        cv2.rectangle(frame_rgb, (x1,y1), (x2,y2), (255,0,0), 3)
                        cv2.putText(
                            frame_rgb,
                            "🚨 AMBULANCE",
                            (x1, y1-15),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.7,
                            (255,0,0),
                            2
                        )

                else:
                    regular_count += 1
                    regular_vehicles.append(vehicle_data)

                    if visualize:
                        cv2.rectangle(frame_rgb, (x1,y1), (x2,y2), (0,255,0), 2)
                        cv2.putText(
                            frame_rgb,
                            cls_name,
                            (x1, y1-10),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.5,
                            (0,255,0),
                            2
                        )

    if visualize:

        summary = f"Emergency: {emergency_count} | Regular: {regular_count}"

        cv2.putText(
            frame_rgb,
            summary,
            (10,30),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0,0,255),
            2
        )

        frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)

        cv2.imshow("Emergency Vehicle Detection", frame_bgr)
        cv2.waitKey(0)
        cv2.destroyAllWindows()

    return {
        "emergency_count": emergency_count,
        "emergency_vehicles": emergency_vehicles,
        "regular_count": regular_count,
        "regular_vehicles": regular_vehicles,
        "total_count": emergency_count + regular_count
    }


# ---------------- COMBINED VIDEO DETECTION (VEHICLES + AMBULANCES) ----------------
def detect_vehicles_and_ambulances_in_video(video_path, output_path="detected_output.mp4", visualize=True):
    """
    Process video with both vehicle and ambulance detection combined.
    Detects vehicles and ambulances, marks ambulances that match vehicle detections.
    
    Args:
        video_path: Path to input video file
        output_path: Path for output video with detections
        visualize: Whether to show live preview window
    
    Returns:
        Dictionary with detection statistics and results
    """
    
    if not os.path.exists(video_path):
        print("❌ Video not found:", video_path)
        return None
    
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print("❌ Could not open video:", video_path)
        return None
    
    # Get video properties
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    # Create video writer
    out = cv2.VideoWriter(
        output_path,
        cv2.VideoWriter_fourcc(*'mp4v'),
        fps,
        (width, height)
    )
    
    if not out.isOpened():
        print("❌ Could not create output video writer")
        cap.release()
        return None
    
    print("🚀 Starting combined vehicle & ambulance detection...")
    print(f"📊 Total frames: {total_frames}")
    
    # DETECT AMBULANCES FROM SINGLE MIDDLE FRAME (optimization)
    print("🔍 Scanning for ambulances in middle frame...")
    middle_frame_num = total_frames // 2
    cap.set(cv2.CAP_PROP_POS_FRAMES, middle_frame_num)
    ret_middle, middle_frame = cap.read()
    ambulances_global = []
    
    if ret_middle:
        middle_frame_rgb = cv2.cvtColor(middle_frame, cv2.COLOR_BGR2RGB)
        ambulance_results = ambulance_model(
            middle_frame_rgb,
            conf=0.4,
            device=DEVICE
        )
        
        for r in ambulance_results:
            for box in r.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                confidence = float(box.conf)
                ambulances_global.append({
                    "bbox": (x1, y1, x2, y2),
                    "confidence": confidence
                })
    
    print(f"✓ Found {len(ambulances_global)} ambulance(s) in middle frame\n")
    
    # Reset video to beginning for vehicle detection
    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
    
    frame_count = 0
    total_vehicles = 0
    total_ambulances = len(ambulances_global)
    ambulances_found = 0
    
    # Detection loop
    while True:
        ret, frame = cap.read()
        
        if not ret:
            break
        
        frame_count += 1
        
        # Convert BGR to RGB for model inference
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Detect vehicles
        vehicle_results = vehicle_model(
            frame_rgb,
            conf=CONF,
            iou=IOU,
            imgsz=IMG_SIZE,
            device=DEVICE
        )
        
        # Use ambulances detected from middle frame
        ambulances = ambulances_global
        
        # Parse vehicle detections and match with ambulances
        frame_vehicles = 0
        ambulances_in_frame = 0
        
        for r in vehicle_results:
            for box in r.boxes:
                
                cls_id = int(box.cls)
                cls_name = vehicle_model.names[cls_id]
                
                if cls_name in VEHICLE_CLASSES:
                    
                    frame_vehicles += 1
                    total_vehicles += 1
                    
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    confidence = float(box.conf)
                    
                    # Check if this vehicle matches an ambulance
                    is_ambulance = False
                    for amb in ambulances:
                        ax1, ay1, ax2, ay2 = amb["bbox"]
                        
                        # Check bounding box overlap
                        if not (x2 < ax1 or x1 > ax2 or y2 < ay1 or y1 > ay2):
                            is_ambulance = True
                            ambulances_in_frame += 1
                            break
                    
                    # Draw bounding box and label
                    if is_ambulance:
                        # Ambulance - Red color with thick border
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 3)
                        cv2.putText(
                            frame,
                            f"🚑 AMBULANCE ({confidence:.2f})",
                            (x1, y1 - 15),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.7,
                            (0, 0, 255),
                            2
                        )
                    else:
                        # Regular vehicle - Green color
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                        cv2.putText(
                            frame,
                            f"{cls_name} ({confidence:.2f})",
                            (x1, y1 - 10),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.5,
                            (0, 255, 0),
                            2
                        )
        
        # Draw summary statistics
        summary = f"Frame: {frame_count}/{total_frames} | Vehicles: {frame_vehicles} | Ambulances: {ambulances_in_frame}"
        cv2.putText(
            frame,
            summary,
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 0, 255),
            2
        )
        
        # Save frame to output video
        out.write(frame)
        
        # Show preview if requested
        if visualize:
            cv2.imshow("Vehicle & Ambulance Detection", frame)
            if cv2.waitKey(1) == 27:  # ESC to exit
                break
        
        # Print progress
        if frame_count % 30 == 0:
            print(f"✓ Processed {frame_count}/{total_frames} frames")
    
    # Cleanup
    cap.release()
    out.release()
    cv2.destroyAllWindows()
    
    print("✅ Detection finished!")
    print(f"📊 Statistics:")
    print(f"   Total vehicles detected: {total_vehicles}")
    print(f"   Total ambulances detected: {total_ambulances}")
    print(f"📁 Output saved: {os.path.abspath(output_path)}")
    
    return {
        "total_frames": frame_count,
        "total_vehicles": total_vehicles,
        "total_ambulances": total_ambulances,
        "output_path": os.path.abspath(output_path)
    }


# ============================================
# HELPER FUNCTION - GET VIDEO DURATION
# ============================================

def get_video_duration(video_path):
    """Get duration of video in seconds"""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return 0
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    
    if fps == 0:
        return 0
    
    return total_frames / fps


# ============================================
# TEST AMBULANCE DETECTION SEPARATELY
# ============================================

def test_ambulance_detection():
    """Test ambulance detection model on a single road"""
    
    ROADS_FOLDER = r"C:\stss\Input\roads"
    
    print("\n" + "="*60)
    print("🚑 AMBULANCE DETECTION MODEL TEST")
    print("="*60)
    
    # Get all road videos
    road_videos = [
        f for f in os.listdir(ROADS_FOLDER)
        if f.lower().endswith((".mp4", ".avi", ".mov"))
    ]
    
    if not road_videos:
        print("❌ No road videos found")
        return
    
    # Test each road
    for video_file in sorted(road_videos):
        road_name = os.path.splitext(video_file)[0]
        video_path = os.path.join(ROADS_FOLDER, video_file)
        
        print(f"\n{'─'*60}")
        print(f"Testing: {road_name.upper()}")
        print(f"{'─'*60}")
        
        # Extract middle frame
        cap = cv2.VideoCapture(video_path)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        middle_frame_num = total_frames // 2
        
        cap.set(cv2.CAP_PROP_POS_FRAMES, middle_frame_num)
        ret, frame = cap.read()
        cap.release()
        
        if not ret:
            print("❌ Could not read frame")
            continue
        
        # Detect ambulances
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        print("🔍 Running ambulance detection...")
        ambulance_results = ambulance_model(
            frame_rgb,
            conf=0.4,
            device=DEVICE
        )
        
        ambulance_count = 0
        for r in ambulance_results:
            for box in r.boxes:
                ambulance_count += 1
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                confidence = float(box.conf)
                
                print(f"  ✓ Ambulance found at: ({x1}, {y1}, {x2}, {y2})")
                print(f"    Confidence: {confidence:.2f}")
        
        if ambulance_count == 0:
            print("  ✓ No ambulances detected")
        else:
            print(f"  ✓ Total ambulances: {ambulance_count}")
    
    print("\n" + "="*60)
    print("✅ AMBULANCE DETECTION TEST COMPLETE")
    print("="*60)


# ============================================
# MAIN EXECUTION - PROCESS ALL ROADS
# ============================================

if __name__ == "__main__":
    
    # Define paths
    ROADS_FOLDER = r"C:\stss\Input\roads"
    OUTPUT_FOLDER = r"C:\stss\Output"
    
    # Ensure output folder exists
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    
    print("\n" + "="*60)
    print("🚦 SCANNING ALL ROADS - COLLECTING DATA")
    print("="*60)
    
    # Get all road videos
    if not os.path.exists(ROADS_FOLDER):
        print(f"❌ Roads folder not found: {ROADS_FOLDER}")
    else:
        road_videos = [
            f for f in os.listdir(ROADS_FOLDER)
            if f.lower().endswith((".mp4", ".avi", ".mov"))
        ]
        
        if not road_videos:
            print("❌ No road videos found in roads folder")
        else:
            print(f"✅ Found {len(road_videos)} road(s)\n")
            
            all_roads_data = {}
            
            # Scan each road once to collect data
            for video_file in sorted(road_videos):
                road_name = os.path.splitext(video_file)[0]
                video_path = os.path.join(ROADS_FOLDER, video_file)
                
                print(f"\n{'─'*60}")
                print(f"🛣️  SCANNING: {road_name.upper()}")
                print(f"{'─'*60}")
                
                # Detect vehicles and ambulances from single frame
                result = detect_emergency_vehicles(video_path, visualize=False)
                
                if result:
                    regular_vehicles = result["regular_count"]
                    ambulances = result["emergency_count"]
                    total_vehicles = result["total_count"]
                    
                    # Calculate vehicle density
                    video_duration = get_video_duration(video_path)
                    density = total_vehicles / video_duration if video_duration > 0 else 0
                    
                    road_data = {
                        "road_name": road_name,
                        "regular_vehicles": regular_vehicles,
                        "ambulances": ambulances,
                        "total_vehicles": total_vehicles,
                        "vehicle_density": density,
                        "has_ambulance": ambulances > 0,
                        "video_path": video_path
                    }
                    
                    all_roads_data[road_name] = road_data
                    
                    # Display collected data
                    print(f"\n✅ {road_name.upper()} - DATA COLLECTED")
                    print(f"   📊 Total Vehicles: {total_vehicles}")
                    print(f"   🚗 Regular Vehicles: {regular_vehicles}")
                    print(f"   🚑 Ambulances Detected: {ambulances}")
                    print(f"   📈 Vehicle Density: {density:.2f} vehicles/sec")
                    
                    if ambulances > 0:
                        print(f"   🚨 AMBULANCE PRESENT ⚠️")
                    else:
                        print(f"   ✓ No ambulance")
                else:
                    print(f"❌ {road_name.upper()} - DATA COLLECTION FAILED")
            
            # Print summary report
            print("\n" + "="*60)
            print("📋 ROAD TRAFFIC SUMMARY REPORT")
            print("="*60)
            
            for road_name, data in all_roads_data.items():
                ambulance_indicator = "🚑" if data["has_ambulance"] else "  "
                print(f"{ambulance_indicator} {data['road_name'].upper():10} | Vehicles: {data['total_vehicles']:2} | Density: {data['vehicle_density']:.2f} | Status: {'🚨 AMBULANCE' if data['has_ambulance'] else '✓ Clear'}")
            
            print("\n" + "="*60)
            print("✅ ALL ROADS SCANNED SUCCESSFULLY!")
            print("="*60)