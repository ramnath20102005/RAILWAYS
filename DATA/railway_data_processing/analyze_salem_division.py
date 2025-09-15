import json
import os
import pandas as pd
from pprint import pprint

# Set paths
DATA_DIR = os.path.dirname(os.path.abspath(__file__))
SALEM_TOPO_FILE = os.path.join(DATA_DIR, '..', 'salem_division_topology_final.json')
OPERATIONAL_RULES_FILE = os.path.join(DATA_DIR, 'enhanced_data', 'operational_rules.json')
OUTPUT_DIR = os.path.join(DATA_DIR, 'salem_division')
os.makedirs(OUTPUT_DIR, exist_ok=True)

def load_json_file(file_path):
    """Load and return JSON data from file"""
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {file_path}: {e}")
        return None

def analyze_topology(topo_data):
    """Analyze the Salem Division topology data"""
    print("\n=== Salem Division Topology Analysis ===")
    
    # Extract components
    stations = topo_data.get('stations', {})
    sections = topo_data.get('sections', {})
    train_routes = topo_data.get('train_routes', {})
    
    # Basic info
    print(f"\nStations: {len(stations)}")
    print(f"Track sections: {len(sections)}")
    print(f"Train routes: {len(train_routes)}")
    
    # Analyze stations
    if stations:
        sample_station = next(iter(stations.values()))
        print("\nSample station structure:")
        for key, value in sample_station.items():
            if key not in ['platforms', 'tracks']:
                print(f"- {key}: {value}")
        
        # Count platforms
        platform_counts = [len(station.get('platforms', [])) for station in stations.values()]
        print(f"\nPlatforms per station: {min(platform_counts)} (min) - {max(platform_counts)} (max)")
    
    # Analyze sections
    if sections:
        sample_section = next(iter(sections.values()))
        print("\nSample track section structure:")
        for key, value in sample_section.items():
            if key not in ['nodes']:  # Skip long node lists
                print(f"- {key}: {value}")
    
    return {
        'stations': stations,
        'sections': sections,
        'train_routes': train_routes
    }

def load_operational_rules(rules_file):
    """Load and analyze operational rules"""
    print("\n=== Operational Rules ===")
    rules = load_json_file(rules_file)
    
    if not rules:
        print("Could not load operational rules")
        return None
    
    print("\nTrain Priorities:")
    for train_type, priority in rules.get('train_priority', {}).items():
        print(f"- {train_type}: {priority}")
    
    print("\nPlatform Occupancy Times:")
    for train_type, time in rules.get('platform_occupancy_time', {}).items():
        print(f"- {train_type}: {time} minutes")
    
    return rules

def main():
    # Load Salem Division topology
    print(f"Loading Salem Division topology from {SALEM_TOPO_FILE}")
    topo_data = load_json_file(SALEM_TOPO_FILE)
    
    if not topo_data:
        print("Failed to load topology data. Exiting.")
        return
    
    # Analyze topology
    analysis = analyze_topology(topo_data)
    
    # Load operational rules
    rules = load_operational_rules(OPERATIONAL_RULES_FILE)
    
    # Save analysis results
    output_file = os.path.join(OUTPUT_DIR, 'salem_analysis_report.txt')
    with open(output_file, 'w') as f:
        f.write("=== Salem Division Analysis Report ===\n\n")
        f.write(f"Stations: {len(analysis['stations'])}\n")
        f.write(f"Track segments: {len(analysis['tracks'])}\n\n")
        
        f.write("Track Types:\n")
        for ttype, count in analysis['track_types'].items():
            f.write(f"- {ttype}: {count}\n")
        
        f.write("\nSample Stations:\n")
        for name, count in list(analysis['platform_counts'].items())[:10]:
            f.write(f"- {name}: {count} platforms\n")
    
    print(f"\nAnalysis complete! Report saved to {output_file}")

if __name__ == "__main__":
    main()
