# 🔌 Smart Traffic Control System - API Documentation

## Base URL

```
http://localhost:5000
```

---

## Endpoints

### 1. Dashboard HTML

**GET** `/`

Returns the main dashboard interface.

**Response:** HTML page

---

### 2. Real-Time Signal Data

**GET** `/api/signal_data`

Get current traffic signal states and vehicle data.

**Response:**
```json
{
  "cycle": 42,
  "signals": {
    "N": "G",
    "S": "R",
    "E": "R",
    "W": "Y"
  },
  "ambulances": {
    "N": false,
    "S": true,
    "E": false,
    "W": false
  },
  "active": "north",
  "total_vehicles": 25,
  "road_stats": {
    "N": {"vehicles": 8, "wait_time": 0, "avg_speed": 0, "congestion": 8},
    "S": {"vehicles": 6, "wait_time": 0, "avg_speed": 0, "congestion": 6},
    "E": {"vehicles": 5, "wait_time": 0, "avg_speed": 0, "congestion": 5},
    "W": {"vehicles": 6, "wait_time": 0, "avg_speed": 0, "congestion": 6}
  },
  "emergency_priority": {"N": false, "S": true, "E": false, "W": false},
  "signal_timings": {"N": 30, "S": 30, "E": 30, "W": 30}
}
```

---

### 3. Analytics Report

**GET** `/api/analytics`

Get comprehensive traffic analytics.

**Response:**
```json
{
  "timestamp": "2026-03-13T19:30:45.123456",
  "uptime": "0:15:30.123456",
  "total_ambulances": 1,
  "roads_with_ambulance": 1,
  "high_density_roads": 2,
  "total_vehicles": 25,
  "roads": {
    "N": {
      "current_vehicles": 8,
      "congestion_level": 8.0,
      "avg_congestion": 7.5,
      "signal_timing": 30,
      "wait_time": 0,
      "emergency_active": false,
      "trend": "stable"
    }
  }
}
```

---

### 4. Heatmap Data

**GET** `/api/heatmap`

Get congestion history for visualization.

**Response:**
```json
{
  "N": [5, 6, 7, 8, 7, 6, 5, ...],
  "S": [4, 5, 6, 7, 6, 5, 4, ...],
  "E": [6, 7, 8, 9, 8, 7, 6, ...],
  "W": [5, 6, 7, 8, 7, 6, 5, ...]
}
```

---

### 5. Road Comparison

**GET** `/api/comparison`

Compare all roads by congestion and ranking.

**Response:**
```json
{
  "N": {
    "vehicles": 8,
    "congestion": 8.0,
    "rank": 2
  },
  "S": {
    "vehicles": 6,
    "congestion": 6.0,
    "rank": 4
  },
  "E": {
    "vehicles": 5,
    "congestion": 5.0,
    "rank": 3
  },
  "W": {
    "vehicles": 10,
    "congestion": 10.0,
    "rank": 1
  }
}
```

---

### 6. Road Details

**GET** `/api/road/<road_name>`

Get detailed information for a specific road.

**Parameters:**
- `road_name` - Road identifier (N, S, E, W, north, south, east, west)

**Response:**
```json
{
  "road": "north",
  "total_vehicles": 8,
  "ambulances": 0,
  "has_ambulance": false,
  "regular_vehicles": 8
}
```

---

### 7. Video Stream

**GET** `/video_feed/<road>`

Stream MJPEG video with detection overlays.

**Parameters:**
- `road` - Road code (N, S, E, W)

**Response:** MJPEG video stream

**Content-Type:** `multipart/x-mixed-replace; boundary=frame`

---

### 8. Emergency Control

**GET** `/api/emergency/<road>`

Toggle emergency mode for a road (manual ambulance priority).

**Parameters:**
- `road` - Road code (N, S, E, W)

**Response:**
```json
{
  "status": "success",
  "emergency": true
}
```

---

### 9. Traffic Prediction

**GET** `/api/prediction`

Get traffic predictions for next 30 minutes.

**Response:**
```json
{
  "N": {
    "predicted_vehicles": 12,
    "confidence": 85,
    "recommendation": "Normal"
  }
}
```

---

### 10. All Roads List

**GET** `/api/roads`

Get list of all detected roads.

**Response:**
```json
{
  "roads": ["north", "south", "east", "west"],
  "total_roads": 4
}
```

---

### 11. Debug State

**GET** `/api/debug/state`

Get raw system state (debugging only).

**Response:**
```json
{
  "raw_state": { ... },
  "traffic_analysis": { ... }
}
```

---

## Error Responses

### 400 Bad Request
```json
{
  "status": "error",
  "message": "Invalid road code"
}
```

### 404 Not Found
```json
{
  "error": "Road not found"
}
```

### 500 Internal Server Error
```json
{
  "error": "Internal server error"
}
```

---

## Usage Examples

### JavaScript/Fetch

```javascript
// Get signal data
fetch('http://localhost:5000/api/signal_data')
  .then(response => response.json())
  .then(data => console.log(data));

// Trigger emergency
fetch('http://localhost:5000/api/emergency/N')
  .then(response => response.json())
  .then(data => console.log('Emergency set:', data));
```

### Python/Requests

```python
import requests

# Get analytics
response = requests.get('http://localhost:5000/api/analytics')
data = response.json()
print(data)

# Get specific road
response = requests.get('http://localhost:5000/api/road/north')
data = response.json()
print(data)
```

### cURL

```bash
# Get signal data
curl http://localhost:5000/api/signal_data

# Get road details
curl http://localhost:5000/api/road/north

# Toggle emergency
curl http://localhost:5000/api/emergency/N
```

---

## Rate Limiting

No rate limiting currently implemented. The API is designed for continuous polling at 500ms intervals.

---

## Authentication

Currently no authentication is required. For production deployment, consider adding API key authentication.

---

## WebSocket Support

Not currently implemented. For real-time updates without polling, consider WebSocket integration.
