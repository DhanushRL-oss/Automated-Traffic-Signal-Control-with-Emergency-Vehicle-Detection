# ============================================
# TRAFFIC CONTROLLER - CORE LOGIC
# Manages traffic signals, state, and priority
# ============================================

import os
import json
import time
from datetime import datetime
from vehicle_detection import detect_emergency_vehicles

# ============================================
# CONFIGURATION
# ============================================

ROADS_FOLDER = r"C:\stss\Input\roads"
OUTPUT_FOLDER = r"C:\stss\Output"

MIN_GREEN = 15
MAX_GREEN = 60
YELLOW_TIME = 4
ALL_RED_TIME = 2

MAX_EXPECTED_VEHICLES = 30
AMBULANCE_BOOST = 30

ALLOWED_MOVEMENTS = {
    "north": ["north→south", "north→east", "north→west"],
    "south": ["south→north", "south→east", "south→west"],
    "east": ["east→west", "east→north", "east→south"],
    "west": ["west→east", "west→north", "west→south"]
}

ROAD_ABBREV = {"north": "N", "south": "S", "east": "E", "west": "W"}

# ============================================
# TRAFFIC CONTROLLER CLASS
# ============================================

class TrafficController:
    """Central traffic control system managing signals and priorities"""
    
    def __init__(self):
        self.traffic_state = {
            "signals": {"N": "R", "S": "R", "E": "R", "W": "R"},
            "density": {"N": "LOW", "S": "LOW", "E": "LOW", "W": "LOW"},
            "ambulances": {"N": False, "S": False, "E": False, "W": False},
            "timestamp": datetime.now().isoformat(),
            "active_road": None
        }
        
        self.traffic_analysis = {}
        self.priority_order = []
        self.cycle_count = 0
        
        os.makedirs(OUTPUT_FOLDER, exist_ok=True)
        self.save_state()
    
    def scan_all_roads(self):
        """Scan all roads and collect traffic data"""
        print("\n" + "="*60)
        print("🚦 SCANNING ALL ROADS")
        print("="*60)
        
        if not os.path.exists(ROADS_FOLDER):
            print(f"❌ Roads folder not found: {ROADS_FOLDER}")
            return {}
        
        video_files = [f for f in os.listdir(ROADS_FOLDER) 
                      if f.lower().endswith((".mp4", ".avi", ".mov"))]
        
        if not video_files:
            print("❌ No road videos found")
            return {}
        
        print(f"✅ Found {len(video_files)} road(s)")
        
        self.traffic_analysis = {}
        
        for video_file in sorted(video_files):
            road_name = os.path.splitext(video_file)[0]
            video_path = os.path.join(ROADS_FOLDER, video_file)
            
            print(f"\n🔍 Analyzing: {road_name}")
            
            try:
                result = detect_emergency_vehicles(video_path, visualize=False)
                
                self.traffic_analysis[road_name] = {
                    "road": road_name,
                    "regular_vehicles": result["regular_count"],
                    "ambulances": result["emergency_count"],
                    "total_vehicles": result["total_count"],
                    "has_ambulance": result["emergency_count"] > 0
                }
                
                print(f"  ✓ Regular: {result['regular_count']}, Ambulances: {result['emergency_count']}")
                
            except Exception as e:
                print(f"  ❌ Error analyzing {road_name}: {e}")
                self.traffic_analysis[road_name] = {
                    "road": road_name,
                    "regular_vehicles": 0,
                    "ambulances": 0,
                    "total_vehicles": 0,
                    "has_ambulance": False
                }
        
        return self.traffic_analysis
    
    def calculate_priorities(self):
        """Calculate priority scores for all roads"""
        priority_scores = {}
        
        for road_name, data in self.traffic_analysis.items():
            score = 0
            
            # Ambulance gets highest priority
            if data["has_ambulance"]:
                score += AMBULANCE_BOOST * 10
                print(f"  🚨 {road_name}: AMBULANCE → Priority boost")
            
            # Vehicle density as secondary priority
            score += data["total_vehicles"] * 2
            
            priority_scores[road_name] = score
        
        self.priority_order = sorted(priority_scores.items(), 
                                    key=lambda x: x[1], reverse=True)
        
        return self.priority_order
    
    def update_density_level(self, total_vehicles):
        """Classify traffic density"""
        if total_vehicles >= 15:
            return "HIGH"
        elif total_vehicles >= 6:
            return "MEDIUM"
        else:
            return "LOW"
    
    def set_signal(self, road_name, state):
        """Set signal state for a road (G=Green, Y=Yellow, R=Red)"""
        abbrev = ROAD_ABBREV.get(road_name.lower())
        if abbrev:
            self.traffic_state["signals"][abbrev] = state
            self.traffic_state["timestamp"] = datetime.now().isoformat()
            self.save_state()
    
    def calculate_green_time(self, traffic_data):
        """Calculate adaptive green time based on vehicle count"""
        vehicles = traffic_data["total_vehicles"]
        ratio = min(vehicles / MAX_EXPECTED_VEHICLES, 1)
        green_time = MIN_GREEN + ratio * (MAX_GREEN - MIN_GREEN)
        
        if traffic_data["has_ambulance"]:
            green_time = min(green_time, MIN_GREEN + 5)
        
        return int(green_time)
    
    def run_signal_cycle(self, road_name, traffic_data):
        """Run complete signal cycle for a road"""
        abbrev = ROAD_ABBREV.get(road_name.lower())
        green_time = self.calculate_green_time(traffic_data)
        
        # Green phase
        self.set_signal(road_name, "G")
        self.traffic_state["active_road"] = road_name
        self.save_state()  # Ensure state is saved immediately
        
        print("\n" + "-"*70)
        print(f"🚦 GREEN SIGNAL: {road_name.upper()} ({ROAD_ABBREV.get(road_name.lower())})")
        print(f"   State Updated: {self.traffic_state['signals']}")
        print("-"*70)
        
        # Show movements
        movements = ALLOWED_MOVEMENTS.get(road_name.lower(), [])
        if movements:
            print(f"\n✅ ALLOWED MOVEMENTS:")
            for i, mv in enumerate(movements, 1):
                print(f"   {i}. {mv.upper()}")
        
        # Ambulance alert
        if traffic_data["has_ambulance"]:
            print(f"\n🚨 AMBULANCE DETECTED - PRIORITY CLEARANCE")
        
        # Traffic info
        print(f"\n📊 Vehicles: {traffic_data['total_vehicles']} | Ambulances: {traffic_data['ambulances']}")
        print(f"🟢 GREEN: {green_time}s")
        
        # Non-blocking wait
        start_time = time.time()
        while time.time() - start_time < green_time:
            time.sleep(0.1)  # Small sleep to avoid busy waiting
            self.save_state()  # Keep state fresh
        
        # Yellow phase
        self.set_signal(road_name, "Y")
        self.save_state()  # Ensure state is saved immediately
        print(f"🟡 YELLOW: {YELLOW_TIME}s | State: {self.traffic_state['signals']}")
        
        start_time = time.time()
        while time.time() - start_time < YELLOW_TIME:
            time.sleep(0.1)
            self.save_state()
        
        # Red phase
        self.set_signal(road_name, "R")
        self.save_state()  # Ensure state is saved immediately
        print(f"🔴 RED: {ALL_RED_TIME}s | State: {self.traffic_state['signals']}")
        
        start_time = time.time()
        while time.time() - start_time < ALL_RED_TIME:
            time.sleep(0.1)
            self.save_state()
    
    def run_cycle(self):
        """Run one complete traffic cycle"""
        self.cycle_count += 1
        
        print(f"\n{'█'*70}")
        print(f"█ TRAFFIC CYCLE {self.cycle_count}")
        print(f"{'█'*70}")
        
        # Scan
        self.scan_all_roads()
        
        # Calculate priorities
        self.calculate_priorities()
        
        # Update state for all roads
        for road_name, data in self.traffic_analysis.items():
            abbrev = ROAD_ABBREV.get(road_name.lower())
            density = self.update_density_level(data["total_vehicles"])
            
            self.traffic_state["density"][abbrev] = density
            self.traffic_state["ambulances"][abbrev] = data["has_ambulance"]
            # Initialize all signals to RED at cycle start
            self.traffic_state["signals"][abbrev] = "R"
            
            # Log ambulance tracking
            if data["has_ambulance"]:
                print(f"  [STATE] 🚑 Ambulance detected on {road_name.upper()} ({abbrev})")
        
        # Save initial state
        self.save_state()
        
        # Print final ambulance state before executing cycles
        print(f"\n[CYCLE {self.cycle_count}] Ambulance State Before Execution: {self.traffic_state['ambulances']}")
        
        # Print report
        self.print_report()
        
        # Run signals in priority order
        print("\n" + "="*70)
        print("🚦 EXECUTING TRAFFIC CYCLE")
        print("="*70)
        
        for road_name, score in self.priority_order:
            traffic_data = self.traffic_analysis[road_name]
            self.run_signal_cycle(road_name, traffic_data)
            # Ensure ambulance state is preserved after each road cycle
            abbrev = ROAD_ABBREV.get(road_name.lower())
            self.traffic_state["ambulances"][abbrev] = traffic_data["has_ambulance"]
            self.save_state()
        
        print(f"\n[CYCLE {self.cycle_count}] Final Ambulance State: {self.traffic_state['ambulances']}")
        print("\n✅ CYCLE COMPLETE\n")
        self.save_state()
    
    def print_report(self):
        """Print traffic analysis report"""
        print("\n" + "="*70)
        print("📊 TRAFFIC ANALYSIS REPORT")
        print("="*70)
        
        print("\n📍 ROAD STATUS:")
        print("-" * 70)
        
        for road_name, data in self.traffic_analysis.items():
            abbrev = ROAD_ABBREV.get(road_name.lower())
            ambulance_marker = "🚑" if data["has_ambulance"] else "  "
            density = self.update_density_level(data["total_vehicles"])
            
            print(f"{ambulance_marker} {abbrev} | {road_name:10} | Vehicles: {data['total_vehicles']:2} | Density: {density:6} | Ambulances: {data['ambulances']}")
        
        print("\n🚦 PRIORITY ORDER:")
        print("-" * 70)
        
        for idx, (road_name, score) in enumerate(self.priority_order, 1):
            ambulance_alert = " 🚨 EMERGENCY" if self.traffic_analysis[road_name]["has_ambulance"] else ""
            print(f"{idx}. {road_name.upper():10} (Score: {score:6}){ambulance_alert}")
        
        print("=" * 70)
    
    def save_state(self):
        """Save traffic state to JSON"""
        try:
            state_file = os.path.join(OUTPUT_FOLDER, "traffic_state.json")
            with open(state_file, "w") as f:
                json.dump(self.traffic_state, f, indent=2)
        except Exception as e:
            print(f"⚠️  Could not save state: {e}")
    
    def get_state(self):
        """Get current traffic state"""
        return self.traffic_state
    
    def run_continuous(self, cycles=1):
        """Run traffic control for N cycles"""
        print("\n" + "█"*70)
        print("█ INTELLIGENT TRAFFIC CONTROL SYSTEM STARTED")
        print("█"*70)
        
        for _ in range(cycles):
            try:
                self.run_cycle()
            except Exception as e:
                print(f"❌ Error in cycle: {e}")
                import traceback
                traceback.print_exc()
        
        print("\n" + "█"*70)
        print("█ SYSTEM SHUTDOWN")
        print("█"*70)
