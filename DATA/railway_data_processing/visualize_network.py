import pandas as pd
import os
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import networkx as nx
import numpy as np

# Set paths
ENHANCED_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'enhanced_data')
VISUALIZATIONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'visualizations')
os.makedirs(VISUALIZATIONS_DIR, exist_ok=True)

def load_data():
    """Load the enhanced data"""
    print("Loading data...")
    data = {}
    
    files = {
        'stations': 'enhanced_stations.csv',
        'trains': 'enhanced_trains.csv',
        'routes': 'enhanced_routes.csv',
        'crossing_stations': 'crossing_stations.csv'
    }
    
    for name, file in files.items():
        try:
            path = os.path.join(ENHANCED_DIR, file)
            if os.path.exists(path):
                data[name] = pd.read_csv(path)
                print(f"Loaded {len(data[name])} records from {file}")
            else:
                print(f"Warning: {file} not found")
        except Exception as e:
            print(f"Error loading {file}: {str(e)}")
    
    return data

def plot_station_network(data):
    """Create a network visualization of stations"""
    print("\nCreating station network visualization...")
    
    if 'routes' not in data or 'stations' not in data:
        print("Missing required data for network visualization")
        return
    
    # Create a sample of the data for visualization (for performance)
    sample_size = min(1000, len(data['routes']))
    routes_sample = data['routes'].sample(n=sample_size, random_state=42)
    
    # Get unique stations in the sample
    station_codes = pd.concat([routes_sample['from_station'], routes_sample['to_station']]).unique()
    stations_sample = data['stations'][data['stations']['station_code'].isin(station_codes)]
    
    # Create network graph
    G = nx.Graph()
    
    # Add nodes (stations)
    for _, station in stations_sample.iterrows():
        G.add_node(station['station_code'], 
                  name=station['station_name'],
                  zone=station.get('zone', 'UNKNOWN'),
                  train_count=station.get('number_of_trains', 0))
    
    # Add edges (routes)
    # First, sort by train and sequence number to get the correct order
    routes_sorted = routes_sample.sort_values(['train_number', 'sequence_number'])
    
    # Group by train and create edges between consecutive stations
    for (train_num, train_group) in routes_sorted.groupby('train_number'):
        stations = train_group.sort_values('sequence_number')['station_code'].tolist()
        for i in range(len(stations) - 1):
            if stations[i] in G and stations[i+1] in G:
                G.add_edge(stations[i], stations[i+1], train=train_num)
    
    # Get positions for nodes using a layout algorithm
    pos = nx.spring_layout(G, k=0.3, iterations=50)
    
    # Create edge traces
    edge_x = []
    edge_y = []
    for edge in G.edges():
        x0, y0 = pos[edge[0]]
        x1, y1 = pos[edge[1]]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x, y=edge_y,
        line=dict(width=0.5, color='#888'),
        hoverinfo='none',
        mode='lines')
    
    # Create node traces
    node_x = []
    node_y = []
    node_text = []
    node_size = []
    node_color = []
    
    for node in G.nodes():
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)
        node_info = G.nodes[node]
        node_text.append(f"{node_info.get('name', '')} ({node})<br>"
                        f"Zone: {node_info.get('zone', 'N/A')}<br>"
                        f"Trains: {node_info.get('train_count', 0)}")
        # Size based on number of trains
        size = 5 + min(20, node_info.get('train_count', 0) / 5)
        node_size.append(size)
        # Color by zone
        zone = node_info.get('zone', 'UNKNOWN')
        node_color.append(hash(zone) % 20)  # Simple hash for color differentiation
    
    node_trace = go.Scatter(
        x=node_x, y=node_y,
        mode='markers+text',
        hoverinfo='text',
        text=[node.split('(')[0] for node in node_text],  # Show station code on node
        textposition="top center",
        marker=dict(
            showscale=True,
            colorscale='Viridis',
            size=node_size,
            color=node_color,
            colorbar=dict(
                thickness=15,
                title='Zone',
                xanchor='left',
                titleside='right'
            ),
            line_width=2))
    
    # Create figure
    fig = go.Figure(data=[edge_trace, node_trace],
                   layout=go.Layout(
                       title='Indian Railway Network',
                       titlefont_size=16,
                       showlegend=False,
                       hovermode='closest',
                       margin=dict(b=20, l=5, r=5, t=40),
                       xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                       yaxis=dict(showgrid=False, zeroline=False, showticklabels=False))
                   )
    
    # Save the figure
    fig_path = os.path.join(VISUALIZATIONS_DIR, 'railway_network.html')
    fig.write_html(fig_path)
    print(f"Network visualization saved to {fig_path}")

def plot_train_priorities(data):
    """Create a visualization of train priorities"""
    if 'trains' not in data:
        return
    
    print("\nCreating train priority visualization...")
    
    # Count trains by priority
    priority_counts = data['trains']['priority'].value_counts().sort_index()
    
    fig = px.bar(
        x=priority_counts.index,
        y=priority_counts.values,
        labels={'x': 'Priority Level (1=highest)', 'y': 'Number of Trains'},
        title='Train Distribution by Priority Level',
        color=priority_counts.index,
        color_continuous_scale='Viridis'
    )
    
    # Add annotations
    for i, count in enumerate(priority_counts.values):
        fig.add_annotation(
            x=i+1,
            y=count + 10,
            text=str(count),
            showarrow=False
        )
    
    # Save the figure
    fig_path = os.path.join(VISUALIZATIONS_DIR, 'train_priorities.html')
    fig.write_html(fig_path)
    print(f"Train priority visualization saved to {fig_path}")

def plot_crossing_stations(data):
    """Visualize the busiest crossing stations"""
    if 'crossing_stations' not in data:
        return
    
    print("\nCreating crossing stations visualization...")
    
    # Get top 20 busiest crossing stations
    top_stations = data['crossing_stations'].nlargest(20, 'train_count')
    
    fig = px.bar(
        top_stations,
        x='station_name',
        y='train_count',
        title='Top 20 Busiest Crossing Stations',
        labels={'station_name': 'Station', 'train_count': 'Number of Trains'},
        color='train_count',
        color_continuous_scale='Viridis'
    )
    
    fig.update_layout(xaxis_tickangle=-45)
    
    # Save the figure
    fig_path = os.path.join(VISUALIZATIONS_DIR, 'crossing_stations.html')
    fig.write_html(fig_path)
    print(f"Crossing stations visualization saved to {fig_path}")

def plot_zone_distribution(data):
    """Visualize train distribution across zones"""
    if 'stations' not in data:
        return
    
    print("\nCreating zone distribution visualization...")
    
    # Count stations by zone
    zone_counts = data['stations']['zone'].value_counts().reset_index()
    zone_counts.columns = ['zone', 'station_count']
    
    # Sort by station count
    zone_counts = zone_counts.sort_values('station_count', ascending=False)
    
    fig = px.pie(
        zone_counts,
        names='zone',
        values='station_count',
        title='Station Distribution by Railway Zone',
        hole=0.3
    )
    
    # Save the figure
    fig_path = os.path.join(VISUALIZATIONS_DIR, 'zone_distribution.html')
    fig.write_html(fig_path)
    print(f"Zone distribution visualization saved to {fig_path}")

def main():
    # Load the data
    data = load_data()
    
    if not data:
        print("No data found. Please run enhance_railway_data.py first.")
        return
    
    # Create visualizations
    plot_station_network(data)
    plot_train_priorities(data)
    plot_crossing_stations(data)
    plot_zone_distribution(data)
    
    print("\nAll visualizations have been generated in the 'visualizations' directory.")

if __name__ == "__main__":
    main()
