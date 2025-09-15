import json
import os
from collections import defaultdict

# Set paths
DATA_DIR = os.path.dirname(os.path.abspath(__file__))
SALEM_TOPO_FILE = os.path.join(DATA_DIR, '..', 'salem_division_topology_final.json')
OUTPUT_DIR = os.path.join(DATA_DIR, 'salem_division')
os.makedirs(OUTPUT_DIR, exist_ok=True)

def load_and_analyze_topology():
    """Load and analyze the Salem Division topology data"""
    print(f"Loading Salem Division topology from {SALEM_TOPO_FILE}")
    
    try:
        with open(SALEM_TOPO_FILE, 'r') as f:
            data = json.load(f)
    except Exception as e:
        print(f"Error loading topology file: {e}")
        return None
    
    if not isinstance(data, list):
        print("Topology data is not in the expected format (expected a list)")
        return None
    
    print(f"\n=== Salem Division Topology Analysis ===")
    print(f"Total elements in topology: {len(data)}")
    
    # Categorize elements by type
    elements_by_type = defaultdict(list)
    for element in data:
        if isinstance(element, dict) and 'type' in element:
            elements_by_type[element['type']].append(element)
    
    # Print summary by type
    print("\nElements by type:")
    for elem_type, items in elements_by_type.items():
        print(f"- {elem_type}: {len(items)}")
    
    # Analyze nodes (stations)
    nodes = elements_by_type.get('node', [])
    if nodes:
        print("\n=== Stations ===")
        print(f"Total stations: {len(nodes)}")
        
        # Get sample station
        sample_node = nodes[0]
        print("\nSample station structure:")
        for key, value in sample_node.items():
            if key != 'tags' and not (isinstance(value, (list, dict)) and len(str(value)) > 100):
                print(f"- {key}: {value}")
        
        # Print tags for the sample station
        if 'tags' in sample_node:
            print("\nSample station tags:")
            for tag_key, tag_value in sample_node['tags'].items():
                print(f"- {tag_key}: {tag_value}")
    
    # Analyze ways (tracks)
    ways = elements_by_type.get('way', [])
    if ways:
        print("\n=== Track Sections ===")
        print(f"Total track sections: {len(ways)}")
        
        # Get sample way
        sample_way = next((w for w in ways if 'tags' in w), None)
        if sample_way:
            print("\nSample track section structure:")
            for key, value in sample_way.items():
                if key != 'nodes' and not (isinstance(value, (list, dict)) and len(str(value)) > 100):
                    print(f"- {key}: {value}")
            
            # Print tags for the sample way
            if 'tags' in sample_way:
                print("\nSample track section tags:")
                for tag_key, tag_value in sample_way['tags'].items():
                    print(f"- {tag_key}: {tag_value}")
    
    # Save the analysis
    analysis = {
        'total_elements': len(data),
        'elements_by_type': {k: len(v) for k, v in elements_by_type.items()},
        'sample_station': nodes[0] if nodes else None,
        'sample_track': sample_way if 'sample_way' in locals() else None
    }
    
    output_file = os.path.join(OUTPUT_DIR, 'topology_analysis.json')
    with open(output_file, 'w') as f:
        json.dump(analysis, f, indent=2)
    
    print(f"\nAnalysis saved to: {output_file}")
    return analysis

def main():
    analysis = load_and_analyze_topology()
    if analysis:
        print("\n=== Analysis Complete ===")
        print(f"Total elements processed: {analysis['total_elements']}")
        print("Elements by type:")
        for elem_type, count in analysis['elements_by_type'].items():
            print(f"- {elem_type}: {count}")

if __name__ == "__main__":
    main()
