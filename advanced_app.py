#!/usr/bin/env python3
"""
⚡ ADVANCED INTELLIGENT TRAFFIC MANAGEMENT SYSTEM
Features: Video Streaming | AI Optimization | Real-time Analytics | Emergency Priority
"""

from flask import Flask, render_template_string, jsonify, Response, request
from traffic_controller import TrafficController
import cv2
import threading
import json
import time
import os
from datetime import datetime, timedelta
from collections import defaultdict, deque
import numpy as np
from ultralytics import YOLO
import torch

# ============================================
# INITIALIZATION
# ============================================
app = Flask(__name__)
traffic_controller = None

# Load detection models
print("[MODELS] Loading detection models...")
try:
    vehicle_model = YOLO("yolov8s.pt")
    vehicle_model.to("cuda" if torch.cuda.is_available() else "cpu")
    print("[MODELS] ✓ Vehicle detection model loaded")
except Exception as e:
    print(f"[MODELS] ✗ Error loading vehicle model: {e}")
    vehicle_model = None

try:
    ambulance_model = YOLO(r"C:\stss\Model\ambulance_model\best.pt")
    ambulance_model.to("cuda" if torch.cuda.is_available() else "cpu")
    print("[MODELS] ✓ Ambulance detection model loaded")
except Exception as e:
    print(f"[MODELS] ✗ Error loading ambulance model: {e}")
    ambulance_model = None

system_stats = {
    "start_time": datetime.now(),
    "total_vehicles": 0,
    "total_ambulances": 0,
    "congestion_events": 0,
    "emergency_requests": 0,
}

# Store time-series data for analytics
analytics_history = {
    'N': deque(maxlen=100),
    'S': deque(maxlen=100),
    'E': deque(maxlen=100),
    'W': deque(maxlen=100),
}

# Video sources for each road
video_sources = {
    'N': None,
    'S': None,
    'E': None,
    'W': None,
}

# Road-specific counters
road_stats = {
    'N': {'vehicles': 0, 'wait_time': 0, 'avg_speed': 0, 'congestion': 0},
    'S': {'vehicles': 0, 'wait_time': 0, 'avg_speed': 0, 'congestion': 0},
    'E': {'vehicles': 0, 'wait_time': 0, 'avg_speed': 0, 'congestion': 0},
    'W': {'vehicles': 0, 'wait_time': 0, 'avg_speed': 0, 'congestion': 0},
}

emergency_priority = {'N': False, 'S': False, 'E': False, 'W': False}
signal_timings = {'N': 30, 'S': 30, 'E': 30, 'W': 30}  # Adaptive timings

print("[SYSTEM] Advanced Traffic Management System Loading...")

# ============================================
# VIDEO STREAMING FUNCTIONS
# ============================================

def load_video_sources():
    """Load video files from C:\\stss\\Input\\roads folder"""
    input_dir = r"C:\stss\Input\roads"
    video_files = {
        'north': None, 'south': None, 'east': None, 'west': None
    }
    
    if os.path.exists(input_dir):
        for file in os.listdir(input_dir):
            if file.endswith(('.mp4', '.avi', '.mov', '.mkv')):
                path = os.path.join(input_dir, file)
                file_lower = file.lower()
                if 'north' in file_lower:
                    video_files['north'] = path
                elif 'south' in file_lower:
                    video_files['south'] = path
                elif 'east' in file_lower:
                    video_files['east'] = path
                elif 'west' in file_lower:
                    video_files['west'] = path
        
        print(f"[VIDEO LOADER] Found videos: {video_files}")
    else:
        print(f"[VIDEO LOADER] Input directory not found: {input_dir}")
    
    return video_files

def generate_frames(road_code):
    """Generate video frames with detection overlays"""
    global vehicle_model, ambulance_model
    
    video_map = {'N': 'north', 'S': 'south', 'E': 'east', 'W': 'west'}
    video_files = load_video_sources()
    video_file = video_files.get(video_map[road_code])
    
    cap = None
    fallback_frame_count = 0
    max_retries = 3
    retry_count = 0
    
    # Try to open video file ONLY - no webcam fallback
    if video_file and os.path.exists(video_file):
        for attempt in range(max_retries):
            cap = cv2.VideoCapture(video_file)
            if cap.isOpened() and cap.get(cv2.CAP_PROP_FRAME_COUNT) > 0:
                print(f"[VIDEO] ✓ Opened video file for {road_code}: {video_file}")
                break
            else:
                cap.release()
                cap = None
                if attempt < max_retries - 1:
                    time.sleep(0.5)
    else:
        print(f"[VIDEO] ⚠ No input video found for {road_code}. Add video to C:\\stss\\Input\\roads\\")
    
    # If video not found, use placeholder only (no webcam fallback)
    if cap is None or not cap.isOpened():
        cap = None
    
    while True:
        try:
            # Generate frame
            if cap is not None and cap.isOpened():
                ret, frame = cap.read()
                if not ret or frame is None:
                    # Try to reopen video - loop it
                    cap.release()
                    if video_file and os.path.exists(video_file):
                        cap = cv2.VideoCapture(video_file)
                    else:
                        cap = None
                    retry_count += 1
                    if retry_count > 10:
                        cap = None
                        retry_count = 0
                    continue
                retry_count = 0
                
                # Resize for consistent output
                frame = cv2.resize(frame, (640, 480))
                
                # Run vehicle detection
                if vehicle_model:
                    try:
                        vehicle_results = vehicle_model(frame, verbose=False, conf=0.3)
                        if vehicle_results and len(vehicle_results) > 0:
                            vehicle_count = 0
                            for result in vehicle_results:
                                boxes = result.boxes
                                for box in boxes:
                                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                                    conf = float(box.conf[0])
                                    cls = int(box.cls[0])
                                    
                                    # Draw vehicle box (green)
                                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                                    cv2.putText(frame, f"Vehicle {conf:.2f}", (x1, y1-5), 
                                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                                    vehicle_count += 1
                    except Exception as e:
                        print(f"[DETECTION ERROR] Vehicle detection for {road_code}: {e}")
                
                # Run ambulance detection
                if ambulance_model:
                    try:
                        ambulance_results = ambulance_model(frame, verbose=False, conf=0.35)
                        if ambulance_results and len(ambulance_results) > 0:
                            ambulance_count = 0
                            for result in ambulance_results:
                                boxes = result.boxes
                                for box in boxes:
                                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                                    conf = float(box.conf[0])
                                    
                                    # Draw ambulance box (red) - higher priority
                                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 3)
                                    cv2.putText(frame, f"AMBULANCE {conf:.2f}", (x1, y1-10), 
                                              cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                                    ambulance_count += 1
                    except Exception as e:
                        print(f"[DETECTION ERROR] Ambulance detection for {road_code}: {e}")
                
            else:
                # Create placeholder frame
                frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(frame, "No Video Input", (120, 200), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 2)
                cv2.putText(frame, f"Road: {road_code}", (150, 250), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 255), 2)
                cv2.putText(frame, "Add video to C:\\stss\\Input\\roads\\", (50, 300), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 1)
                fallback_frame_count += 1
                time.sleep(0.1)  # Reduce CPU usage for placeholder
            
            # Add signal status overlay
            signal_state = traffic_controller.get_state() if traffic_controller else {}
            signal = signal_state.get('signals', {}).get(road_code, 'R')
            
            color = (0, 255, 0) if signal == 'G' else (0, 255, 255) if signal == 'Y' else (0, 0, 255)
            cv2.rectangle(frame, (10, 10), (120, 70), color, -1)
            cv2.putText(frame, signal, (30, 55), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 2)
            
            ret, buffer = cv2.imencode('.jpg', frame)
            if ret:
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            else:
                time.sleep(0.1)
        
        except Exception as e:
            print(f"[VIDEO ERROR] {road_code}: {str(e)}")
            time.sleep(0.1)
            continue

# ============================================
# ANALYTICS & OPTIMIZATION FUNCTIONS
# ============================================

def calculate_congestion_level(vehicle_count, road_capacity=100):
    """Calculate congestion level (0-100)"""
    level = min(100, (vehicle_count / road_capacity) * 100)
    return level

def predict_next_signal_timing(road_code):
    """AI-based signal timing optimization"""
    vehicles = road_stats[road_code]['vehicles']
    congestion = calculate_congestion_level(vehicles)
    
    # Adaptive timing: more vehicles = longer green light
    base_time = 20
    adaptive_time = int(base_time + (congestion / 100) * 20)
    return min(60, adaptive_time)  # Max 60 seconds

def update_analytics():
    """Update analytics every cycle"""
    if not traffic_controller:
        return
    
    state = traffic_controller.get_state()
    analysis = traffic_controller.traffic_analysis
    
    for road, data in analysis.items():
        road_code = road[0].upper()
        vehicles = data.get('total_vehicles', 0)
        
        road_stats[road_code]['vehicles'] = vehicles
        road_stats[road_code]['congestion'] = calculate_congestion_level(vehicles)
        
        # Update adaptive timing
        signal_timings[road_code] = predict_next_signal_timing(road_code)
        
        # Store in history
        analytics_history[road_code].append({
            'timestamp': datetime.now().isoformat(),
            'vehicles': vehicles,
            'congestion': road_stats[road_code]['congestion'],
            'signal': state.get('signals', {}).get(road_code, 'R')
        })

def get_traffic_report():
    """Generate comprehensive traffic report"""
    report = {
        'timestamp': datetime.now().isoformat(),
        'uptime': str(datetime.now() - system_stats['start_time']),
        'roads': {}
    }
    
    for road_code in ['N', 'S', 'E', 'W']:
        stats = road_stats[road_code]
        history = list(analytics_history[road_code])
        
        avg_congestion = np.mean([h['congestion'] for h in history]) if history else 0
        
        report['roads'][road_code] = {
            'current_vehicles': stats['vehicles'],
            'congestion_level': stats['congestion'],
            'avg_congestion': round(avg_congestion, 2),
            'signal_timing': signal_timings[road_code],
            'wait_time': stats['wait_time'],
            'emergency_active': emergency_priority[road_code],
            'trend': 'increasing' if history and history[-1]['vehicles'] > (history[0]['vehicles'] if history else 0) else 'stable'
        }
    
    return report

# ============================================
# FLASK ROUTES - DASHBOARD & API
# ============================================

@app.route('/')
def dashboard():
    """Main advanced dashboard"""
    try:
        return ADVANCED_DASHBOARD_HTML
    except Exception as e:
        print(f"[ERROR] Dashboard error: {e}")
        import traceback
        traceback.print_exc()
        return f"<h1>Dashboard Error: {e}</h1>", 500

@app.route('/api/signal_data')
def get_signals():
    """Real-time signal data"""
    global traffic_controller
    if traffic_controller is None:
        traffic_controller = TrafficController()
        traffic_controller.scan_all_roads()
    
    update_analytics()
    state = traffic_controller.get_state()
    analysis = traffic_controller.traffic_analysis
    
    # Ensure all signals are initialized
    signals = state.get('signals', {'N': 'R', 'S': 'R', 'E': 'R', 'W': 'R'}).copy()
    for road_code in ['N', 'S', 'E', 'W']:
        if road_code not in signals:
            signals[road_code] = 'R'
    
    ambulances = state.get('ambulances', {})
    
    # Ensure ambulances is a dict with all road codes
    if not isinstance(ambulances, dict):
        ambulances = {'N': False, 'S': False, 'E': False, 'W': False}
    else:
        for road_code in ['N', 'S', 'E', 'W']:
            if road_code not in ambulances:
                ambulances[road_code] = False
    
    # Check for emergency vehicles and log
    for road, has_ambulance in ambulances.items():
        if has_ambulance:
            print(f"[API-AMBULANCE] Road {road} has ambulance: {has_ambulance}")
        if isinstance(road, str) and len(road) > 0:
            emergency_priority[road[0] if len(road) > 0 else road] = has_ambulance
    
    total_vehicles = sum(d.get('total_vehicles', 0) for d in analysis.values())
    system_stats['total_vehicles'] = total_vehicles
    
    # Log current state for debugging
    print(f"[API] Current Signals: {signals}")
    print(f"[API] Current Ambulances: {ambulances}")
    
    return jsonify({
        'cycle': traffic_controller.cycle_count,
        'signals': signals,
        'ambulances': ambulances,
        'active': state.get('active_road'),
        'total_vehicles': total_vehicles,
        'road_stats': road_stats,
        'emergency_priority': emergency_priority,
        'signal_timings': signal_timings
    })

@app.route('/api/debug/state')
def debug_state():
    """Debug endpoint to see raw state"""
    global traffic_controller
    if traffic_controller is None:
        return jsonify({'error': 'no traffic controller'})
    
    state = traffic_controller.get_state()
    analysis = traffic_controller.traffic_analysis
    
    return jsonify({
        'raw_state': state,
        'traffic_analysis': {
            k: {
                'total_vehicles': v.get('total_vehicles'),
                'has_ambulance': v.get('has_ambulance'),
                'ambulances': v.get('ambulances')
            } for k, v in analysis.items()
        }
    })

@app.route('/api/analytics')
def get_analytics():
    """Advanced analytics and statistics"""
    global traffic_controller
    if traffic_controller is None:
        traffic_controller = TrafficController()
    
    report = get_traffic_report()
    
    # Calculate total ambulances and roads with ambulances
    total_ambulances = 0
    roads_with_ambulance = 0
    high_density_roads = 0
    total_vehicles = 0
    
    for road_name, data in traffic_controller.traffic_analysis.items():
        ambulances = data.get('ambulances', 0)
        total_ambulances += ambulances
        if ambulances > 0:
            roads_with_ambulance += 1
        
        total_vehicles += data.get('total_vehicles', 0)
        if data.get('total_vehicles', 0) >= 15:
            high_density_roads += 1
    
    report['total_ambulances'] = total_ambulances
    report['roads_with_ambulance'] = roads_with_ambulance
    report['high_density_roads'] = high_density_roads
    report['total_vehicles'] = total_vehicles
    
    return jsonify(report)

@app.route('/api/prediction')
def get_prediction():
    """Traffic prediction for next 30 minutes"""
    predictions = {}
    for road_code in ['N', 'S', 'E', 'W']:
        history = list(analytics_history[road_code])
        if len(history) > 5:
            recent_trend = np.polyfit(range(len(history)), [h['vehicles'] for h in history], 1)
            predicted = recent_trend[0] * (len(history) + 5) + recent_trend[1]
            predictions[road_code] = {
                'predicted_vehicles': max(0, int(predicted)),
                'confidence': min(100, len(history) * 10),
                'recommendation': 'Increase timing' if predicted > 80 else 'Normal'
            }
    
    return jsonify(predictions)

@app.route('/api/heatmap')
def get_heatmap():
    """Generate heatmap data for congestion"""
    heatmap_data = {}
    for road_code in ['N', 'S', 'E', 'W']:
        history = list(analytics_history[road_code])
        heatmap_data[road_code] = [h['congestion'] for h in history[-50:]]
    
    return jsonify(heatmap_data)

@app.route('/api/emergency/<road>')
def trigger_emergency(road):
    """Trigger emergency signal for specific road"""
    if road.upper() in ['N', 'S', 'E', 'W']:
        emergency_priority[road.upper()] = not emergency_priority[road.upper()]
        system_stats['emergency_requests'] += 1
        return jsonify({'status': 'success', 'emergency': emergency_priority[road.upper()]})
    return jsonify({'status': 'error'}), 400

@app.route('/video_feed/<road>')
def video_feed(road):
    """Stream video for specific road"""
    global traffic_controller
    
    # Ensure traffic controller is initialized
    if traffic_controller is None:
        traffic_controller = TrafficController()
        print(f"[VIDEO ROUTE] Initializing traffic controller for {road}")
    
    if road.upper() not in ['N', 'S', 'E', 'W']:
        return "Invalid road", 400
    
    print(f"[VIDEO ROUTE] Starting video stream for road {road.upper()}")
    return Response(generate_frames(road.upper()), 
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/comparison')
def get_comparison():
    """Compare all roads"""
    comparison = {}
    for road_code in ['N', 'S', 'E', 'W']:
        stats = road_stats[road_code]
        comparison[road_code] = {
            'vehicles': stats['vehicles'],
            'congestion': round(stats['congestion'], 2),
            'rank': 0  # Will be calculated
        }
    
    # Calculate ranks
    ranked = sorted(comparison.items(), key=lambda x: x[1]['congestion'], reverse=True)
    for rank, (road, _) in enumerate(ranked):
        comparison[road]['rank'] = rank + 1
    
    return jsonify(comparison)

@app.route('/api/roads')
def get_roads():
    """Get list of all roads"""
    global traffic_controller
    if traffic_controller is None:
        traffic_controller = TrafficController()
        traffic_controller.scan_all_roads()
    
    roads_list = list(traffic_controller.traffic_analysis.keys())
    
    return jsonify({
        'roads': roads_list,
        'total_roads': len(roads_list)
    })

@app.route('/api/road/<road>')
def get_road_detail(road):
    """Get detailed data for a specific road"""
    global traffic_controller
    if traffic_controller is None:
        traffic_controller = TrafficController()
        traffic_controller.scan_all_roads()
    
    # Find the road (case insensitive)
    road_data = None
    for rd_name, rd_data in traffic_controller.traffic_analysis.items():
        if rd_name.lower().startswith(road.lower()) or road.lower() in rd_name.lower():
            road_data = rd_data
            break
    
    if not road_data:
        return jsonify({'error': 'Road not found'}), 404
    
    return jsonify({
        'road': road_data['road'],
        'total_vehicles': road_data['total_vehicles'],
        'ambulances': road_data['ambulances'],
        'has_ambulance': road_data['has_ambulance'],
        'regular_vehicles': road_data['regular_vehicles']
    })

# ============================================
# BACKGROUND THREADS
# ============================================

def run_traffic_cycles():
    """Run traffic control cycles in background"""
    global traffic_controller
    time.sleep(2)
    
    if traffic_controller is None:
        traffic_controller = TrafficController()
        traffic_controller.scan_all_roads()
        print("[TRAFFIC] Controller initialized and scanning roads...")
    
    while True:
        try:
            traffic_controller.run_cycle()
            update_analytics()
            time.sleep(0.5)
        except Exception as e:
            print(f"[ERROR] Traffic cycle error: {e}")
            time.sleep(1)

# ============================================
# ADVANCED DASHBOARD HTML
# ============================================

ADVANCED_DASHBOARD_HTML = """<!DOCTYPE html>
<html>
<head>
    <title>🚦 Advanced Traffic Control System</title>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
            min-height: 100vh;
            color: white;
            padding: 20px;
        }
        
        .header {
            background: rgba(0,0,0,0.3);
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
            border-left: 5px solid #00ff88;
            box-shadow: 0 8px 32px rgba(0,0,0,0.3);
        }
        
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 0 2px 10px rgba(0,255,136,0.5);
        }
        
        .header-stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }
        
        .stat-box {
            background: rgba(0,255,136,0.1);
            padding: 15px;
            border-radius: 8px;
            border: 1px solid #00ff88;
            text-align: center;
        }
        
        .stat-value { font-size: 1.5em; font-weight: bold; color: #00ff88; }
        .stat-label { font-size: 0.85em; color: #aaa; margin-top: 5px; }
        
        .container { max-width: 1600px; margin: 0 auto; }
        
        /* TAB SYSTEM */
        .tabs {
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }
        
        .tab-btn {
            background: rgba(255,255,255,0.1);
            border: 2px solid #00ff88;
            color: white;
            padding: 12px 20px;
            border-radius: 8px;
            cursor: pointer;
            font-weight: bold;
            transition: all 0.3s ease;
        }
        
        .tab-btn:hover, .tab-btn.active {
            background: #00ff88;
            color: #000;
            box-shadow: 0 0 20px rgba(0,255,136,0.5);
        }
        
        .tab-content { display: none; }
        .tab-content.active { display: block; }
        
        /* INTERSECTION VIEW */
        .intersection {
            display: grid;
            grid-template-columns: 200px 200px 200px;
            grid-template-rows: 200px 200px 200px;
            gap: 15px;
            margin: 20px auto;
            width: fit-content;
        }
        
        .road {
            background: rgba(0,0,0,0.5);
            border-radius: 12px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            border: 2px solid #444;
            position: relative;
            overflow: hidden;
        }
        
        .road.active { border-color: #00ff88; box-shadow: 0 0 20px rgba(0,255,136,0.3); }
        .road.north { grid-column: 2; grid-row: 1; }
        .road.south { grid-column: 2; grid-row: 3; }
        .road.east { grid-column: 3; grid-row: 2; }
        .road.west { grid-column: 1; grid-row: 2; }
        .center { grid-column: 2; grid-row: 2; background: rgba(0,255,136,0.05); }
        
        .road-label { position: absolute; top: 10px; font-weight: bold; font-size: 0.9em; color: #00ff88; }
        
        .traffic-light {
            display: flex;
            flex-direction: column;
            gap: 8px;
            background: rgba(0,0,0,0.6);
            padding: 12px;
            border-radius: 8px;
        }
        
        .light {
            width: 50px;
            height: 50px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.2em;
            background: #333;
            box-shadow: inset 0 2px 5px rgba(0,0,0,0.8);
            transition: all 0.3s ease;
        }
        
        .light.RED { background: #ff3333; box-shadow: 0 0 20px rgba(255,51,51,0.8); }
        .light.YELLOW { background: #ffdd33; box-shadow: 0 0 20px rgba(255,221,51,0.8); }
        .light.GREEN { background: #33ff33; box-shadow: 0 0 20px rgba(51,255,51,0.8); }
        
        /* VIDEO GRID */
        .video-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }
        
        .video-container {
            background: rgba(0,0,0,0.5);
            border-radius: 12px;
            border: 2px solid #00ff88;
            overflow: hidden;
            box-shadow: 0 8px 32px rgba(0,0,0,0.3);
        }
        
        .video-container video, .video-container img {
            width: 100%;
            height: 300px;
            object-fit: cover;
            display: block;
        }
        
        .video-info {
            padding: 15px;
            background: rgba(0,0,0,0.7);
        }
        
        .video-title { font-size: 1.2em; font-weight: bold; color: #00ff88; margin-bottom: 10px; }
        .video-stats { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
        .stat { font-size: 0.9em; }
        .stat-val { color: #ffdd33; font-weight: bold; }
        
        /* ANALYTICS */
        .analytics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }
        
        .chart-container {
            background: rgba(0,0,0,0.5);
            border-radius: 12px;
            border: 2px solid #00ff88;
            padding: 20px;
            position: relative;
            height: 300px;
        }
        
        /* HEATMAP */
        .heatmap {
            display: grid;
            grid-template-columns: repeat(50, 1fr);
            gap: 2px;
            background: rgba(0,0,0,0.5);
            padding: 20px;
            border-radius: 12px;
            border: 2px solid #00ff88;
            margin: 20px 0;
        }
        
        .heatmap-cell {
            aspect-ratio: 1;
            border-radius: 2px;
            transition: all 0.2s ease;
        }
        
        .road-comparison {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }
        
        .comparison-card {
            background: rgba(0,0,0,0.5);
            border-radius: 12px;
            padding: 20px;
            border-left: 4px solid #00ff88;
        }
        
        .comparison-road { font-size: 1.5em; font-weight: bold; color: #00ff88; margin-bottom: 15px; }
        .comparison-stat { padding: 8px 0; border-bottom: 1px solid #444; }
        .comparison-label { color: #aaa; font-size: 0.9em; }
        .comparison-value { color: #ffdd33; font-weight: bold; margin-top: 3px; }
        
        .rank-badge {
            display: inline-block;
            background: #00ff88;
            color: #000;
            padding: 5px 10px;
            border-radius: 20px;
            font-weight: bold;
            margin-left: 10px;
        }
        
        .emergency-btn {
            background: #ff3333;
            border: none;
            color: white;
            padding: 10px 20px;
            border-radius: 8px;
            cursor: pointer;
            font-weight: bold;
            margin: 5px;
            transition: all 0.3s ease;
        }
        
        .emergency-btn:hover { background: #ff5555; }
        .emergency-btn.active { background: #ffaa00; box-shadow: 0 0 20px #ffaa00; }
        
        @keyframes pulse {
            0% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.7; transform: scale(1.1); }
            100% { opacity: 1; transform: scale(1); }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚦 ADVANCED TRAFFIC CONTROL SYSTEM</h1>
            <div class="header-stats">
                <div class="stat-box">
                    <div class="stat-value" id="total-vehicles">0</div>
                    <div class="stat-label">Total Vehicles</div>
                </div>
                <div class="stat-box">
                    <div class="stat-value" id="avg-congestion">0%</div>
                    <div class="stat-label">Avg Congestion</div>
                </div>
                <div class="stat-box">
                    <div class="stat-value" id="cycle-count">0</div>
                    <div class="stat-label">Current Cycle</div>
                </div>
                <div class="stat-box">
                    <div class="stat-value" id="emergency-count">0</div>
                    <div class="stat-label">Emergencies</div>
                </div>
            </div>
        </div>
        
        <div class="tabs">
            <button class="tab-btn active" onclick="showTab('intersection')">🚦 Intersection</button>
            <button class="tab-btn" onclick="showTab('video')">📹 Live Video</button>
            <button class="tab-btn" onclick="showTab('analytics')">📊 Analytics</button>
            <button class="tab-btn" onclick="showTab('heatmap')">🔥 Heatmap</button>
            <button class="tab-btn" onclick="showTab('comparison')">📈 Comparison</button>
            <button class="tab-btn" onclick="showTab('emergency')">🚑 Emergency</button>
        </div>
        
        <!-- INTERSECTION TAB -->
        <div id="intersection" class="tab-content active">
            <div class="intersection">
                <div class="road north" id="road-n">
                    <div class="road-label">NORTH</div>
                    <div id="ambulance-n" style="position: absolute; top: 5px; right: 5px; font-size: 1.5em; display: none;">🚑</div>
                    <div class="traffic-light">
                        <div class="light" id="n-r">🔴</div>
                        <div class="light" id="n-y">🟡</div>
                        <div class="light" id="n-g">🟢</div>
                    </div>
                </div>
                
                <div class="road west" id="road-w">
                    <div class="road-label">WEST</div>
                    <div id="ambulance-w" style="position: absolute; top: 5px; right: 5px; font-size: 1.5em; display: none;">🚑</div>
                    <div class="traffic-light">
                        <div class="light" id="w-r">🔴</div>
                        <div class="light" id="w-y">🟡</div>
                        <div class="light" id="w-g">🟢</div>
                    </div>
                </div>
                
                <div class="center">
                    <div style="font-size: 2em;">🚗 🔄 🚗</div>
                    <div style="margin-top: 10px; font-size: 0.9em;">
                        <div>Cycle: <span id="center-cycle" style="color: #ffdd33;">0</span></div>
                        <div>Vehicles: <span id="center-vehicles" style="color: #00ff88;">0</span></div>
                    </div>
                </div>
                
                <div class="road east" id="road-e">
                    <div id="ambulance-e" style="position: absolute; top: 5px; right: 5px; font-size: 1.5em; display: none;">🚑</div>
                    <div class="road-label">EAST</div>
                    <div class="traffic-light">
                        <div class="light" id="e-r">🔴</div>
                        <div class="light" id="e-y">🟡</div>
                        <div class="light" id="e-g">🟢</div>
                    </div>
                </div>
                
                <div class="road south" id="road-s">
                    <div id="ambulance-s" style="position: absolute; top: 5px; right: 5px; font-size: 1.5em; display: none;">🚑</div>
                    <div class="road-label">SOUTH</div>
                    <div class="traffic-light">
                        <div class="light" id="s-r">🔴</div>
                        <div class="light" id="s-y">🟡</div>
                        <div class="light" id="s-g">🟢</div>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- VIDEO TAB -->
        <div id="video" class="tab-content">
            <div class="video-grid">
                <div class="video-container">
                    <img id="video-n" src="/video_feed/N" alt="North Feed" />
                    <div class="video-info">
                        <div class="video-title">📍 NORTH</div>
                        <div class="video-stats">
                            <div class="stat">Vehicles: <span class="stat-val" id="n-vehicles">0</span></div>
                            <div class="stat">Signal: <span class="stat-val" id="n-signal">RED</span></div>
                        </div>
                    </div>
                </div>
                
                <div class="video-container">
                    <img id="video-e" src="/video_feed/E" alt="East Feed" />
                    <div class="video-info">
                        <div class="video-title">📍 EAST</div>
                        <div class="video-stats">
                            <div class="stat">Vehicles: <span class="stat-val" id="e-vehicles">0</span></div>
                            <div class="stat">Signal: <span class="stat-val" id="e-signal">RED</span></div>
                        </div>
                    </div>
                </div>
                
                <div class="video-container">
                    <img id="video-s" src="/video_feed/S" alt="South Feed" />
                    <div class="video-info">
                        <div class="video-title">📍 SOUTH</div>
                        <div class="video-stats">
                            <div class="stat">Vehicles: <span class="stat-val" id="s-vehicles">0</span></div>
                            <div class="stat">Signal: <span class="stat-val" id="s-signal">RED</span></div>
                        </div>
                    </div>
                </div>
                
                <div class="video-container">
                    <img id="video-w" src="/video_feed/W" alt="West Feed" />
                    <div class="video-info">
                        <div class="video-title">📍 WEST</div>
                        <div class="video-stats">
                            <div class="stat">Vehicles: <span class="stat-val" id="w-vehicles">0</span></div>
                            <div class="stat">Signal: <span class="stat-val" id="w-signal">RED</span></div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- ANALYTICS TAB -->
        <div id="analytics" class="tab-content">
            <div class="analytics-grid">
                <div class="chart-container">
                    <canvas id="vehicleChart"></canvas>
                </div>
                <div class="chart-container">
                    <canvas id="congestionChart"></canvas>
                </div>
            </div>
        </div>
        
        <!-- HEATMAP TAB -->
        <div id="heatmap" class="tab-content">
            <h3 style="margin: 20px 0; color: #00ff88;">Congestion Heatmap (Last 50 Updates)</h3>
            <div id="roads-heatmap"></div>
        </div>
        
        <!-- COMPARISON TAB -->
        <div id="comparison" class="tab-content">
            <div class="road-comparison" id="comparison-grid"></div>
        </div>
        
        <!-- EMERGENCY TAB -->
        <div id="emergency" class="tab-content">
            <div style="background: rgba(0,0,0,0.5); padding: 20px; border-radius: 12px; border: 2px solid #ff3333;">
                <h2 style="margin-bottom: 20px; color: #ff3333;">🚑 EMERGENCY VEHICLE MANAGEMENT</h2>
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px;">
                    <button class="emergency-btn" id="emergency-n" onclick="toggleEmergency('N')">NORTH</button>
                    <button class="emergency-btn" id="emergency-e" onclick="toggleEmergency('E')">EAST</button>
                    <button class="emergency-btn" id="emergency-s" onclick="toggleEmergency('S')">SOUTH</button>
                    <button class="emergency-btn" id="emergency-w" onclick="toggleEmergency('W')">WEST</button>
                </div>
                <div style="margin-top: 20px; padding: 15px; background: rgba(255,51,51,0.1); border-left: 4px solid #ff3333; border-radius: 8px;">
                    <p style="color: #ffaa00; margin-bottom: 10px;">⚠️ When activated, emergency vehicles get priority signal</p>
                    <p style="color: #aaa; font-size: 0.9em;">This extends the green time for the selected road</p>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        let vehicleChart, congestionChart;
        
        function showTab(tabName) {
            document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
            document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
            
            document.getElementById(tabName).classList.add('active');
            event.target.classList.add('active');
            
            if (tabName === 'analytics') {
                initCharts();
            }
        }
        
        async function updateDashboard() {
            try {
                const response = await fetch('/api/signal_data');
                const data = await response.json();
                
                console.log('[DASHBOARD] Full API Response:', data);
                console.log('[DASHBOARD] Ambulances Object:', data.ambulances);
                
                // Update signals
                const roads = {N: 'n', S: 's', E: 'e', W: 'w'};
                for (const [code, prefix] of Object.entries(roads)) {
                    const signal = data.signals[code] || 'R';
                    document.getElementById(prefix + '-r').className = signal === 'R' ? 'light RED' : 'light';
                    document.getElementById(prefix + '-y').className = signal === 'Y' ? 'light YELLOW' : 'light';
                    document.getElementById(prefix + '-g').className = signal === 'G' ? 'light GREEN' : 'light';
                    
                    const roadEl = document.getElementById(`road-${prefix}`);
                    if (signal === 'G') roadEl.classList.add('active');
                    else roadEl.classList.remove('active');
                    
                    // Display ambulance indicator
                    const ambulanceEl = document.getElementById(`ambulance-${prefix}`);
                    const hasAmbulance = data.ambulances && data.ambulances[code];
                    console.log(`[AMBULANCE] ${code}: ambulances[${code}] = ${hasAmbulance} (display: ${hasAmbulance ? 'block' : 'none'})`);
                    
                    if (hasAmbulance) {
                        ambulanceEl.style.display = 'block';
                        ambulanceEl.style.animation = 'pulse 1s infinite';
                        console.log(`  → Showing ambulance on ${code} road`);
                    } else {
                        ambulanceEl.style.display = 'none';
                    }
                }
                
                // Update stats
                document.getElementById('total-vehicles').textContent = data.total_vehicles;
                document.getElementById('cycle-count').textContent = data.cycle;
                document.getElementById('center-cycle').textContent = data.cycle;
                document.getElementById('center-vehicles').textContent = data.total_vehicles;
                
                // Count ambulances
                const ambulanceCount = Object.values(data.ambulances || {}).filter(v => v).length;
                document.getElementById('emergency-count').textContent = ambulanceCount;
                console.log(`[AMBULANCE] Total ambulances detected: ${ambulanceCount}`);
                
                // Update road stats
                for (const [road, stats] of Object.entries(data.road_stats)) {
                    document.getElementById(road.toLowerCase() + '-vehicles').textContent = stats.vehicles;
                    document.getElementById(road.toLowerCase() + '-signal').textContent = 
                        data.signals[road] === 'G' ? 'GREEN' : data.signals[road] === 'Y' ? 'YELLOW' : 'RED';
                }
                
                // Calculate average congestion
                const congestions = Object.values(data.road_stats).map(s => s.congestion);
                const avgCongestion = Math.round(congestions.reduce((a,b) => a+b, 0) / congestions.length);
                document.getElementById('avg-congestion').textContent = avgCongestion + '%';
                
            } catch (e) { console.error('[DASHBOARD ERROR]', e); }
        }
        
        async function updateHeatmap() {
            try {
                const response = await fetch('/api/heatmap');
                const heatmap = await response.json();
                
                let html = '';
                for (const [road, data] of Object.entries(heatmap)) {
                    html += `<div style="margin: 10px 0;"><strong>${road}:</strong> `;
                    for (const value of data) {
                        const intensity = Math.round(value / 100 * 255);
                        const color = `rgb(${intensity}, ${255-intensity}, 50)`;
                        html += `<span style="display:inline-block; width:12px; height:12px; background:${color}; margin:2px;"></span>`;
                    }
                    html += '</div>';
                }
                document.getElementById('roads-heatmap').innerHTML = html;
            } catch (e) { console.error(e); }
        }
        
        async function updateComparison() {
            try {
                const response = await fetch('/api/comparison');
                const comparison = await response.json();
                
                let html = '';
                for (const [road, data] of Object.entries(comparison)) {
                    html += `
                        <div class="comparison-card">
                            <div class="comparison-road">
                                ${{N:'🔵 NORTH', S:'🟠 SOUTH', E:'🟢 EAST', W:'🟣 WEST'}[road]}
                                <span class="rank-badge">#${data.rank}</span>
                            </div>
                            <div class="comparison-stat">
                                <div class="comparison-label">Vehicles</div>
                                <div class="comparison-value">${data.vehicles}</div>
                            </div>
                            <div class="comparison-stat">
                                <div class="comparison-label">Congestion</div>
                                <div class="comparison-value">${data.congestion}%</div>
                            </div>
                        </div>
                    `;
                }
                document.getElementById('comparison-grid').innerHTML = html;
            } catch (e) { console.error(e); }
        }
        
        function initCharts() {
            if (vehicleChart) return;
            
            const ctx1 = document.getElementById('vehicleChart');
            const ctx2 = document.getElementById('congestionChart');
            
            vehicleChart = new Chart(ctx1, {
                type: 'line',
                data: {
                    labels: ['N', 'S', 'E', 'W'],
                    datasets: [{
                        label: 'Vehicles',
                        data: [0, 0, 0, 0],
                        borderColor: '#00ff88',
                        backgroundColor: 'rgba(0,255,136,0.1)',
                        borderWidth: 2,
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { labels: { color: '#fff' } } },
                    scales: {
                        y: { ticks: { color: '#fff' }, grid: { color: '#444' } },
                        x: { ticks: { color: '#fff' }, grid: { color: '#444' } }
                    }
                }
            });
            
            congestionChart = new Chart(ctx2, {
                type: 'bar',
                data: {
                    labels: ['N', 'S', 'E', 'W'],
                    datasets: [{
                        label: 'Congestion %',
                        data: [0, 0, 0, 0],
                        backgroundColor: ['#ff3333', '#ff6666', '#ff9999', '#ffcccc']
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { labels: { color: '#fff' } } },
                    scales: {
                        y: { ticks: { color: '#fff' }, grid: { color: '#444' } },
                        x: { ticks: { color: '#fff' }, grid: { color: '#444' } }
                    }
                }
            });
        }
        
        async function toggleEmergency(road) {
            try {
                const response = await fetch(`/api/emergency/${road}`);
                const data = await response.json();
                const btn = document.getElementById(`emergency-${road.toLowerCase()}`);
                if (data.emergency) btn.classList.add('active');
                else btn.classList.remove('active');
            } catch (e) { console.error(e); }
        }
        
        // Refresh video feeds to ensure continuous streaming
        function refreshVideoFeeds() {
            const roads = {
                'N': 'video-n',
                'E': 'video-e', 
                'S': 'video-s',
                'W': 'video-w'
            };
            
            for (const [roadCode, elementId] of Object.entries(roads)) {
                const img = document.getElementById(elementId);
                if (img) {
                    // For MJPEG streams, the src should remain constant
                    // but we ensure it's set correctly
                    if (!img.src || !img.src.includes(`/video_feed/${roadCode}`)) {
                        img.src = `/video_feed/${roadCode}`;
                    }
                }
            }
        }
        
        // Main update loop
        setInterval(async () => {
            await updateDashboard();
            await updateHeatmap();
            await updateComparison();
            refreshVideoFeeds();
        }, 500);
        
        updateDashboard();
        refreshVideoFeeds();
    </script>
</body>
</html>"""

# ============================================
# START SERVER
# ============================================

if __name__ == '__main__':
    print("[SYSTEM] Starting Advanced Traffic Management System...")
    
    # Start background thread
    bg_thread = threading.Thread(target=run_traffic_cycles, daemon=True)
    bg_thread.start()
    
    app.run(host='0.0.0.0', port=5000, debug=False)
