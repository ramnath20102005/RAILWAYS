import json
import os
import networkx as nx
from collections import defaultdict

# Set paths
DATA_DIR = os.path.dirname(os.path.abspath(__file__))
SALEM_TOPO_FILE = os.path.join(DATA_DIR, '..', 'salem_division_topology_final.json')
OPERATIONAL_RULES_FILE = os.path.join(DATA_DIR, 'enhanced_data', 'operational_rules.json')
OUTPUT_DIR = os.path.join(DATA_DIR, 'salem_division')
os.makedirs(OUTPUT_DIR, exist_ok=True)

def load_data():
    """Load all required data files"""
    print("Loading data...")
    
    # Load Salem Division topology
    try:
        with open(SALEM_TOPO_FILE, 'r', encoding='utf-8') as f:
            salem_data = json.load(f)
        print(f"Loaded Salem Division topology with {len(salem_data.get('stations', []))} stations")
    except Exception as e:
        print(f"Error loading Salem topology: {e}")
        return None
    
    # Load operational rules
    try:
        with open(OPERATIONAL_RULES_FILE, 'r') as f:
            rules = json.load(f)
        print("Loaded operational rules")
    except Exception as e:
        print(f"Error loading operational rules: {e}")
        rules = {}
    
    return {
        'salem': salem_data,
        'rules': rules
    }

def create_network_model(salem_data, rules):
    """Create a network model of the Salem Division"""
    print("\nCreating network model...")
    
    # Create a directed multigraph to represent the railway network
    G = nx.MultiDiGraph()
    
    # Add stations as nodes
    stations = salem_data.get('stations', [])
    for station in stations:
        G.add_node(
            station['code'],
            name=station.get('name', ''),
            lat=station.get('lat'),
            lon=station.get('lon'),
            type='station'
        )
    
    # Add track sections as edges
    sections = salem_data.get('sections', [])
    for section in sections:
        from_node = section.get('from')
        to_node = section.get('to')
        
        if from_node and to_node and from_node in G and to_node in G:
            G.add_edge(
                from_node,
                to_node,
                distance_km=section.get('distance_km'),
                block_type=section.get('block_type', 'Unknown'),
                electrified=section.get('electrified', 'N'),
                type='track'
            )
    
    print(f"Created network with {G.number_of_nodes()} nodes and {G.number_of_edges()} edges")
    return G

def analyze_network(G):
    """Analyze the network properties"""
    print("\n=== Network Analysis ===")
    
    # Basic stats
    print(f"Number of stations: {G.number_of_nodes()}")
    print(f"Number of track segments: {G.number_of_edges()}")
    
    # Check connectivity
    if nx.is_weakly_connected(G):
        print("The network is fully connected")
    else:
        print("Warning: The network is not fully connected")
        components = list(nx.weakly_connected_components(G))
        print(f"Number of connected components: {len(components)}")
        print(f"Largest component has {len(max(components, key=len))} stations")
    
    # Node degrees (connectivity)
    degrees = dict(G.degree())
    max_degree = max(degrees.values()) if degrees else 0
    avg_degree = sum(degrees.values()) / len(degrees) if degrees else 0
    
    print(f"\nStation connectivity:")
    print(f"- Maximum connections: {max_degree}")
    print(f"- Average connections: {avg_degree:.2f}")
    
    # Find major hubs (stations with high connectivity)
    if degrees:
        sorted_degrees = sorted(degrees.items(), key=lambda x: x[1], reverse=True)
        print("\nTop 5 most connected stations:")
        for node, degree in sorted_degrees[:5]:
            print(f"- {node} ({G.nodes[node].get('name', 'Unknown')}): {degree} connections")
    
    return {
        'num_stations': G.number_of_nodes(),
        'num_segments': G.number_of_edges(),
        'is_connected': nx.is_weakly_connected(G),
        'max_degree': max_degree,
        'avg_degree': avg_degree,
        'top_hubs': [(node, G.nodes[node].get('name', 'Unknown'), deg) 
                     for node, deg in sorted_degrees[:5]] if degrees else []
    }

def save_network_model(G, analysis, output_dir):
    """Save the network model and analysis"""
    print("\nSaving network model...")
    
    # Save network as GraphML for visualization
    graphml_file = os.path.join(output_dir, 'salem_network.graphml')
    nx.write_graphml(G, graphml_file)
    print(f"Saved network model to {graphml_file}")
    
    # Save analysis as JSON
    analysis_file = os.path.join(output_dir, 'network_analysis.json')
    with open(analysis_file, 'w') as f:
        json.dump(analysis, f, indent=2)
    print(f"Saved network analysis to {analysis_file}")
    
    # Calculate node degrees
    degrees = dict(G.degree())
    
    # Save simplified network for visualization
    simplified_file = os.path.join(output_dir, 'simplified_network.json')
    simplified = {
        'nodes': [
            {
                'id': node,
                'name': data.get('name', ''),
                'lat': data.get('lat'),
                'lon': data.get('lon'),
                'degree': degrees.get(node, 0)
            }
            for node, data in G.nodes(data=True)
        ],
        'links': [
            {
                'source': u,
                'target': v,
                'distance': data.get('distance_km', 0)
            }
            for u, v, data in G.edges(data=True)
        ]
    }
    
    with open(simplified_file, 'w') as f:
        json.dump(simplified, f, indent=2)
    print(f"Saved simplified network to {simplified_file}")

def main():
    # Load all required data
    data = load_data()
    if not data:
        print("Failed to load required data. Exiting.")
        return
    
    # Create the network model
    G = create_network_model(data['salem'], data['rules'])
    
    # Analyze the network
    analysis = analyze_network(G)
    
    # Save the model and analysis
    save_network_model(G, analysis, OUTPUT_DIR)
    
    print("\n=== Salem Division Network Model Created ===")
    print(f"- Stations: {analysis['num_stations']}")
    print(f"- Track Segments: {analysis['num_segments']}")
    print(f"- Connected: {'Yes' if analysis['is_connected'] else 'No'}")
    print("\nTop Hubs:")
    for i, (node, name, degree) in enumerate(analysis['top_hubs'], 1):
        print(f"{i}. {name} ({node}): {degree} connections")

if __name__ == "__main__":
    main()
