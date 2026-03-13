# 🚦 Smart Traffic Control System - Setup Guide

## Prerequisites

- **Python 3.8+**
- **CUDA 11.0+** (for GPU acceleration - optional but recommended)
- **Git**

## Installation Steps

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/Smart-Traffic-Control-System.git
cd Smart-Traffic-Control-System
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Download Models

The system requires two pre-trained models:

**Vehicle Detection Model:**
- `yolov8s.pt` (automatically downloads on first run)

**Ambulance Detection Model:**
- Place `best.pt` in `models/ambulance_model/` folder

### 5. Prepare Input Videos

Place your road videos in `data/input/roads/`:
- `North.mp4`
- `South.mp4`
- `East.mp4`
- `West.mp4`

### 6. Run the Application

```bash
python src/advanced_app.py
```

The dashboard will be available at: **http://localhost:5000**

## System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| RAM | 8GB | 16GB |
| GPU | Any NVIDIA | RTX 3060+ |
| Storage | 10GB | 30GB |
| Bandwidth | N/A | N/A |

## Troubleshooting

### Issue: CUDA Not Available
```bash
# Install CPU version of PyTorch
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
```

### Issue: Models Not Found
- Download YOLOv8s model manually
- Ensure ambulance model is in correct path: `models/ambulance_model/best.pt`

### Issue: Port 5000 Already in Use
```bash
# Change port in advanced_app.py
app.run(host='0.0.0.0', port=5001, debug=False)
```

## Next Steps

- Read [USAGE.md](USAGE.md) for operational guide
- Read [API.md](API.md) for API documentation
