# 📖 Smart Traffic Control System - Usage Guide

## Starting the Application

```bash
python src/advanced_app.py
```

Access the dashboard at: **http://localhost:5000**

## Dashboard Overview

### 1. 🚦 Intersection Tab

Visual representation of the 4-way intersection with real-time traffic signals:
- **Green (🟢)** - Traffic allowed
- **Yellow (🟡)** - Prepare to stop
- **Red (🔴)** - Traffic stopped

**Center Display:**
- Current cycle number
- Total vehicles detected

### 2. 📹 Live Video Tab

Real-time video streams from all 4 roads with detection overlays:
- **Green boxes** - Detected vehicles
- **Red boxes** - Detected ambulances
- **Confidence scores** - Detection accuracy
- **Vehicle count** - Number of vehicles per road

### 3. 📊 Analytics Tab

Charts showing:
- **Vehicle Count Graph** - Vehicles on each road over time
- **Congestion Percentage** - Real-time congestion levels

### 4. 🔥 Heatmap Tab

Historical congestion visualization for all roads (last 50 cycles)

### 5. 📈 Comparison Tab

Ranked comparison of all roads by:
- Vehicle count
- Congestion level
- Ranking (#1 = most congested)

### 6. 🚑 Emergency Tab

Manual emergency mode control:
- Click buttons to prioritize specific roads
- Active button shows priority is enabled
- Emergency vehicles get extended green time

---

## Key Features

### Real-Time Traffic Detection

The system automatically detects:
- **Vehicles** - Cars, buses, trucks, motorcycles
- **Ambulances** - Emergency vehicles with priority handling

### Intelligent Signal Control

- Adaptive timing based on traffic density
- Automatic emergency vehicle priority
- Congestion optimization
- Fair rotation among roads

### System Header Stats

- **Total Vehicles** - All vehicles detected across intersection
- **Avg Congestion** - Average congestion percentage
- **Current Cycle** - Active traffic signal cycle
- **Emergencies** - Number of ambulances detected

---

## Video Input Configuration

### Supported Formats
- `.mp4`
- `.avi`
- `.mov`
- `.mkv`

### Video Placement
```
data/input/roads/
├── North.mp4
├── South.mp4
├── East.mp4
└── West.mp4
```

### Video Requirements
- **Minimum Resolution:** 640x480
- **Recommended Resolution:** 1920x1080
- **Format:** H.264 codec
- **Frame Rate:** 24-30 FPS

---

## Output Files

Detected videos are saved in `data/output/`:
- `North_detected.mp4`
- `South_detected.mp4`
- `East_detected.mp4`
- `West_detected.mp4`

Traffic state snapshots: `traffic_state.json`

---

## Tips & Best Practices

1. **For Best Results:**
   - Use clear, daytime videos
   - Ensure adequate lighting
   - Place cameras perpendicular to traffic flow

2. **Performance Optimization:**
   - Use GPU for faster processing
   - Start with sampling a few frames
   - Increase confidence threshold if false positives occur

3. **Emergency Testing:**
   - Use Emergency tab to test priority signals
   - Monitor green light extension for selected roads

4. **Monitoring:**
   - Check Analytics tab for congestion trends
   - Use Heatmap for historical patterns
   - Review Comparison for road rankings

---

## API Endpoints

See [API.md](API.md) for complete API documentation and integration guide.
