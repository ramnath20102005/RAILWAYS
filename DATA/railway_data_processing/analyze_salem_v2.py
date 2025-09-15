import json
import os
from collections import defaultdict

# Set paths
DATA_DIR = os.path.dirname(os.path.abspath(__file__))
SALEM_TOPO_FILE = os.path.join(DATA_DIR, '..', 'salem_division_topology_final.json')
OUTPUT_DIR = os.path.join(DATA_DIR, 'salem_division')
os.makedirs(OUTPUT_DIR, exist_ok=True)

def load_and_analyze():
    """Load and analyze the Salem Division topology"""
    print(f"Loading data from {SALEM_TOPO_FILE}")
    
    try:
        with open(SALEM_TOPO_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"Error loading file: {e}")
        return None
    
    print("\n=== Salem Division Topology Analysis ===")
    
    # Basic structure
    print("\nTop-level keys:", list(data.keys()))
    
    # Analyze stations
    if 'stations' in data:
        stations = data['stations']
        print(f"\nFound {len(stations)} stations")
        
        if stations:
            # Print sample station
            sample = stations[0]
            print("\nSample station:")
            for key, value in sample.items():
                if key not in ['platforms', 'tracks']:  # These can be large
                    print(f"- {key}: {value}")
            
            # Count platforms
            platform_counts = [len(s.get('platforms', [])) for s in stations]
            print(f"\nPlatforms per station: {min(platform_counts)} (min) - {max(platform_counts)} (max)")
    
    # Analyze sections
    if 'sections' in data:
        sections = data['sections']
        print(f"\nFound {len(sections)} track sections")
        
        if sections:
            # Print sample section
            sample = sections[0]
            print("\nSample track section:")
            for key, value in sample.items():
                if key != 'nodes':  # Can be long
                    print(f"- {key}: {value}")
    
    # Analyze train routes
    if 'train_routes' in data:
        routes = data['train_routes']
        print(f"\nFound train routes data (type: {type(routes)})")
        
        if isinstance(routes, list) and routes:
            print(f"Found {len(routes)} train routes")
            sample_route = routes[0]
            print("\nSample train route:")
            if isinstance(sample_route, dict):
                for key, value in sample_route.items():
                    if key != 'path':  # Can be long
                        print(f"- {key}: {value}")
            else:
                print(f"Route data: {sample_route[:100]}...")  # Print first 100 chars if not a dict
        elif isinstance(routes, dict):
            print(f"Found {len(routes)} train routes")
            if routes:
                sample_route = next(iter(routes.values()))
                print("\nSample train route:")
                for key, value in sample_route.items():
                    if key != 'path':  # Can be long
                        print(f"- {key}: {value}")
    
    # Save analysis
    # Prepare analysis results
    analysis = {
        'station_count': len(data.get('stations', [])),
        'section_count': len(data.get('sections', [])),
        'sample_station': data.get('stations', [{}])[0] if data.get('stations') else None,
        'sample_section': data.get('sections', [{}])[0] if data.get('sections') else None,
        'sample_route': None
    }
    
    # Handle train routes which could be a list or dict
    if 'train_routes' in data:
        routes = data['train_routes']
        if isinstance(routes, list):
            analysis['route_count'] = len(routes)
            if routes:
                analysis['sample_route'] = routes[0] if isinstance(routes[0], dict) else str(routes[0])[:100]
        elif isinstance(routes, dict):
            analysis['route_count'] = len(routes)
            if routes:
                analysis['sample_route'] = next(iter(routes.values()))
    else:
        analysis['route_count'] = 0
    
    # Save to file
    output_file = os.path.join(OUTPUT_DIR, 'salem_analysis.json')
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(analysis, f, indent=2)
    
    print(f"\nAnalysis saved to: {output_file}")
    return analysis

def main():
    analysis = load_and_analyze()
    if analysis:
        print("\n=== Summary ===")
        print(f"Stations: {analysis['station_count']}")
        print(f"Track sections: {analysis['section_count']}")
        print(f"Train routes: {analysis['route_count']}")

if __name__ == "__main__":
    main()
