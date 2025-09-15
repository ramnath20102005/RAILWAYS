import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
import os
from collections import defaultdict

# Set paths
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
VIZ_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'visualizations')
os.makedirs(VIZ_DIR, exist_ok=True)

def load_network_data():
    """Load the railway network data"""
    print("Loading network data...")
    
    # Load stations
    stations = pd.read_csv(os.path.join(DATA_DIR, 'stations.csv'))
    
    # Load routes
    routes = pd.read_csv(os.path.join(DATA_DIR, 'routes.csv'))
    
    # Sort routes by train and sequence number
    routes = routes.sort_values(['train_number', 'sequence_number'])
    
    return stations, routes

def create_network_graph(stations, routes, max_trains=50):
    """Create a network graph from the routes"""
    print("Creating network graph...")
    
    # Create a directed graph
    G = nx.DiGraph()
    
    # Add nodes (stations)
    for _, station in stations.iterrows():
        G.add_node(station['station_code'], 
                  name=station.get('station_name', station['station_code']))
    
    # Add edges (routes)
    # Limit to top N trains for visualization
    top_trains = routes['train_number'].value_counts().nlargest(max_trains).index
    routes_filtered = routes[routes['train_number'].isin(top_trains)]
    
    # Add edges for each train's route
    for train_num, group in routes_filtered.groupby('train_number'):
        stations_in_route = group.sort_values('sequence_number')['station_code'].tolist()
        
        # Add edges between consecutive stations
        for i in range(len(stations_in_route) - 1):
            from_station = stations_in_route[i]
            to_station = stations_in_route[i + 1]
            
            # Add edge or update weight if it exists
            if G.has_edge(from_station, to_station):
                G[from_station][to_station]['weight'] += 1
            else:
                G.add_edge(from_station, to_station, weight=1)
    
    return G

def visualize_network(G, output_file):
    """Visualize the network with key metrics"""
    print("Generating visualization...")
    
    plt.figure(figsize=(20, 15))
    
    # Use spring layout for better visualization
    pos = nx.spring_layout(G, k=0.3, iterations=50)
    
    # Draw nodes
    node_sizes = [G.degree(n) * 10 for n in G.nodes()]
    nx.draw_networkx_nodes(G, pos, node_size=node_sizes, node_color='lightblue', alpha=0.7)
    
    # Draw edges with width based on weight
    edge_weights = [d['weight'] * 0.5 for u, v, d in G.edges(data=True)]
    nx.draw_networkx_edges(G, pos, width=edge_weights, edge_color='gray', alpha=0.5)
    
    # Draw labels for important nodes (hubs)
    degrees = dict(G.degree())
    important_nodes = [n for n in G.nodes() if degrees[n] > 5]  # Nodes with degree > 5
    labels = {n: n for n in important_nodes}
    nx.draw_networkx_labels(G, pos, labels, font_size=8, font_weight='bold')
    
    # Add title and save
    plt.title("Indian Railway Network (Top 50 Trains)", fontsize=16)
    plt.axis('off')
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"Network visualization saved to: {output_file}")

def analyze_network_metrics(G):
    """Calculate and print network metrics"""
    print("\n=== Network Metrics ===")
    print(f"Number of nodes (stations): {G.number_of_nodes()}")
    print(f"Number of edges (connections): {G.number_of_edges()}")
    
    # Degree centrality
    degrees = dict(G.degree())
    avg_degree = sum(degrees.values()) / len(degrees)
    print(f"Average node degree: {avg_degree:.2f}")
    
    # Top 10 most connected stations
    print("\nTop 10 most connected stations:")
    sorted_degrees = sorted(degrees.items(), key=lambda x: x[1], reverse=True)[:10]
    for station, degree in sorted_degrees:
        print(f"{station}: {degree} connections")
    
    # Check if the graph is weakly connected
    if nx.is_weakly_connected(G):
        print("\nThe network is weakly connected.")
    else:
        print("\nThe network is not fully connected.")
        print(f"Number of weakly connected components: {nx.number_weakly_connected_components(G)}")

def main():
    # Load the data
    stations, routes = load_network_data()
    
    # Create the network graph
    G = create_network_graph(stations, routes)
    
    # Analyze network metrics
    analyze_network_metrics(G)
    
    # Visualize the network
    output_file = os.path.join(VIZ_DIR, 'railway_network.png')
    visualize_network(G, output_file)
    
    print("\nNetwork analysis complete!")

if __name__ == "__main__":
    main()
