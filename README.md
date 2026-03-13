# 🚦 Intelligent Traffic Control System

A complete AI-powered traffic signal management system with real-time vehicle and ambulance detection using YOLOv8.

## Features

✅ **Vehicle Detection**: Detects cars, buses, trucks, and motorcycles  
✅ **Ambulance Detection**: Custom-trained model for emergency vehicle detection  
✅ **Real-Time Dashboard**: Beautiful web interface with live updates  
✅ **Adaptive Signal Control**: Green time based on traffic density  
✅ **Emergency Priority**: Automatic priority when ambulances detected  
✅ **Analytics**: Traffic statistics and reporting  
✅ **REST API**: Full API for integrations  
✅ **Multi-Road Support**: Handles 4-way intersections  

---

## System Architecture

```
Input/roads/
├── North.mp4
├── South.mp4
├── East.mp4
└── West.mp4

Main System/
├── traffic_server.py       # Flask web server & REST API
├── traffic_controller.py   # Core traffic control logic
├── vehicle_detection.py    # Detection models & inference
├── integrated_traffic_system.py  # Legacy (reference only)
├── templates/
│   └── index.html          # Dashboard UI
├── requirements.txt        # Python dependencies
└── config.ini              # Configuration settings

Output/
├── traffic_state.json      # Current system state
└── [detection_videos]      # Generated annotated videos (optional)
```

---

## Installation

### 1. Prerequisites
- Python 3.8+
- CUDA 11.x (for GPU acceleration, optional but recommended)
- 4GB+ RAM

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Verify Models
- `yolov8s.pt` - Vehicle detection (auto-downloaded on first run)
- `C:\stss\Model\ambulance_model\best.pt` - Custom ambulance detection model

---

## Usage

### Quick Start

```bash
python traffic_server.py
```

Then open your browser and navigate to:
```
http://127.0.0.1:5000
```

### What Happens

1. **Server starts** on port 5000
2. **Background controller** scans all roads
3. **Dashboard** shows real-time traffic state
4. **Signals cycle** automatically based on traffic density & emergencies
5. **API endpoints** available for integration

---

## API Endpoints

### Status & Monitoring

**GET `/api/status`**  
```json
{
  "status": "running",
  "cycle": 5,
  "signals": {"N": "G", "S": "R", "E": "Y", "W": "R"},
  "density": {"N": "HIGH", "S": "LOW", "E": "MEDIUM", "W": "LOW"},
  "ambulances": {"N": false, "S": true, "E": false, "W": false},
  "active_road": "south"
}
```

**GET `/api/traffic`**  
Complete traffic state with timestamps

**GET `/api/analytics`**  
```json
{
  "total_roads": 4,
  "total_vehicles": 85,
  "total_ambulances": 2,
  "roads_with_ambulance": 1,
  "high_density_roads": 2,
  "by_road": {...}
}
```

### Road Details

**GET `/api/roads`**  
List all detected roads

**GET `/api/road/<road_name>`**  
Details for specific road (north, south, east, west)

```json
{
  "road": "north",
  "total_vehicles": 23,
  "regular_vehicles": 21,
  "ambulances": 2,
  "has_ambulance": true
}
```

### Manual Control

**POST `/api/control/scan`**  
Manually trigger road scanning

**POST `/api/control/cycle`**  
Manually trigger one complete traffic cycle

---

## Dashboard Features

### 🚦 Traffic Signals
- Live signal state (Red/Yellow/Green)
- Color-coded indicators
- Ambulance alerts per road

### 📊 Analytics
- Total vehicles detection
- Ambulance count
- High-density road identification
- Emergency zones

### 📍 Road Details
- Vehicle count per road
- Traffic density classification
- Real-time ambulance detection
- Auto-updating every 2 seconds

### 🎮 Controls
- Manual scan trigger
- Manual cycle execution
- Data refresh

---

## Configuration

Edit `config.ini` to customize:

```ini
# Signal timings
MIN_GREEN = 15        # Minimum green light (seconds)
MAX_GREEN = 60        # Maximum green light (seconds)
YELLOW_TIME = 4       # Yellow light duration
ALL_RED_TIME = 2      # Safety all-red duration

# Traffic thresholds
HIGH_DENSITY_THRESHOLD = 15  # vehicles
MEDIUM_DENSITY_THRESHOLD = 6 # vehicles

# System
CONTINUOUS_CYCLES = 999  # Run count (999 = infinite)
API_PORT = 5000           # Web server port
```

---

## Signal Priority Logic

1. **Ambulance Present** → Highest priority (GREEN immediately)
2. **High Density** (≥15 vehicles) → HIGH priority (full green time)
3. **Medium Density** (6-14 vehicles) → MEDIUM priority
4. **Low Density** (<6 vehicles) → LOW priority (short green)

### Allowed Movements

When road gets **GREEN** signal:

- **North**: North→South (Straight), North→East (Right), North→West (Left)
- **South**: South→North (Straight), South→East (Left), South→West (Right)
- **East**: East→West (Straight), East→North (Right), East→South (Left)
- **West**: West→East (Straight), West→North (Left), West→South (Right)

---

## File Tree

```
c:\stss\
├── Main System/
│   ├── traffic_server.py          ← Run this!
│   ├── traffic_controller.py       ← Core logic
│   ├── vehicle_detection.py        ← Detection models
│   ├── test_ambulance.py           ← Test ambulance detection
│   ├── templates/
│   │   └── index.html              ← Dashboard
│   ├── yolov8s.pt                  ← Vehicle model
│   ├── requirements.txt            ← Dependencies
│   └── config.ini                  ← Settings
│
├── Model/
│   └── ambulance_model/
│       └── best.pt                 ← Ambulance model
│
├── Input/
│   └── roads/
│       ├── North.mp4
│       ├── South.mp4
│       ├── East.mp4
│       └── West.mp4
│
└── Output/
    ├── traffic_state.json
    └── [detection videos]
```

---

## Troubleshooting

### Issue: "Internal Server Error 500"
**Solution**: 
- Check console for error messages
- Verify template folder exists: `c:\stss\Main System\templates\`
- Check Flask is installed: `pip install flask`

### Issue: "Model not found"
**Solution**:
- Vehicle model (`yolov8s.pt`) auto-downloads on first run
- Ambulance model must exist at: `C:\stss\Model\ambulance_model\best.pt`
- Check paths in `traffic_controller.py`

### Issue: "No roads detected"
**Solution**:
- Ensure video files are in: `C:\stss\Input\roads\`
- Support formats: `.mp4`, `.avi`, `.mov`
- Check file names: `north.mp4`, `south.mp4`, `east.mp4`, `west.mp4` (case-insensitive)

### Issue: "CUDA not available"
**Solution**:
- System will fall back to CPU automatically
- Install CUDA 11.x for GPU acceleration (optional)
- Check: `python -c "import torch; print(torch.cuda.is_available())"`

---

## Performance

- **Vehicle Detection**: ~100ms per frame (GPU)
- **Ambulance Detection**: ~600ms per frame (single frame scan)
- **Dashboard Refresh**: 2-second interval
- **Signal Cycle**: ~30 seconds (4 roads × 8s avg)

---

## Development

### Run Tests

```bash
# Test ambulance detection separately
python test_ambulance.py

# Test vehicle detection
python -c "from vehicle_detection import detect_emergency_vehicles; print(detect_emergency_vehicles('path/to/video.mp4'))"
```

### View Logs

All operations print to console:
- Detection results
- Signal transitions
- Traffic analysis
- Error messages

### Generate Detection Videos

Uncomment in `traffic_controller.py`:
```python
# In generate_detection_videos()
# Uncomment to enable video generation
```

---

## API Examples

### Using cURL

```bash
# Get current status
curl http://127.0.0.1:5000/api/status | python -m json.tool

# Get analytics
curl http://127.0.0.1:5000/api/analytics | python -m json.tool

# Manual scan
curl -X POST http://127.0.0.1:5000/api/control/scan

# Manual cycle
curl -X POST http://127.0.0.1:5000/api/control/cycle
```

### Using Python

```python
import requests

# Get status
response = requests.get('http://127.0.0.1:5000/api/status')
data = response.json()
print(data['signals'])  # Current signals

# Trigger manual cycle
requests.post('http://127.0.0.1:5000/api/control/cycle')
```

---

## System Requirements

### Minimum
- CPU: Intel i3 / AMD Ryzen 3
- RAM: 4GB
- Python 3.8+

### Recommended
- CPU: Intel i5/i7 or AMD Ryzen 5/7
- GPU: NVIDIA GTX 1050+
- RAM: 8GB+
- Python 3.9+

---

## License

Internal Project - Do Not Distribute

---

## Support

For issues or questions:
1. Check console output for error messages
2. Verify all model files exist
3. Ensure video files are in correct folders
4. Check API endpoints: `http://127.0.0.1:5000/api/status`

---

**Last Updated**: March 12, 2026  
**Version**: 2.0 (Complete System)