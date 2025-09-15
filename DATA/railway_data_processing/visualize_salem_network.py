import json
import os
import plotly.graph_objects as go
import networkx as nx
from collections import defaultdict

# Set paths
DATA_DIR = os.path.dirname(os.path.abspath(__file__))
SALEM_DIR = os.path.join(DATA_DIR, 'salem_division')
SALEM_TOPO_FILE = os.path.join(DATA_DIR, '..', 'salem_division_topology_final.json')
OUTPUT_HTML = os.path.join(SALEM_DIR, 'salem_network_map.html')

def load_network():
    """Load the Salem Division topology data"""
    print("Loading Salem Division topology data...")
    try:
        with open(SALEM_TOPO_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Extract stations and sections
        stations = data.get('stations', [])
        sections = data.get('sections', [])
        
        print(f"Loaded {len(stations)} stations and {len(sections)} track sections")
        return {'stations': stations, 'sections': sections}
    except Exception as e:
        print(f"Error loading network data: {e}")
        return None

def create_geographic_network(data):
    """Create an interactive geographic network visualization"""
    print("Creating geographic network visualization...")
    
    stations = data['stations']
    sections = data['sections']
    
    # Create a dictionary for station coordinates
    station_coords = {}
    for station in stations:
        if 'lat' in station and 'lon' in station:
            station_coords[station['code']] = (station['lat'], station['lon'])
    
    print(f"Found coordinates for {len(station_coords)} stations")
    
    # Create edge traces (track sections)
    edge_traces = []
    for section in sections:
        from_node = section.get('from')
        to_node = section.get('to')
        
        if from_node in station_coords and to_node in station_coords:
            lat1, lon1 = station_coords[from_node]
            lat2, lon2 = station_coords[to_node]
            
            edge_traces.append(go.Scattermapbox(
                lat=[lat1, lat2],
                lon=[lon1, lon2],
                mode='lines',
                line=dict(width=1.5, color='#555'),
                hoverinfo='none',
                showlegend=False
            ))
    
    # Create node trace (stations)
    node_lats = []
    node_lons = []
    node_names = []
    node_codes = []
    
    for station in stations:
        if 'lat' in station and 'lon' in station:
            node_lats.append(station['lat'])
            node_lons.append(station['lon'])
            node_names.append(station.get('name', station['code']))
            node_codes.append(station['code'])
    
    node_trace = go.Scattermapbox(
        lat=node_lats,
        lon=node_lons,
        mode='markers+text',
        marker=dict(
            size=6,
            color='red',
            opacity=0.8
        ),
        text=node_names,
        textposition='top right',
        hoverinfo='text',
        hovertext=[f"{name}<br>Code: {code}" for name, code in zip(node_names, node_codes)],
        showlegend=False
    )
    
    # Calculate map center (approximate center of Salem Division)
    if node_lats and node_lons:
        center_lat = sum(node_lats) / len(node_lats)
        center_lon = sum(node_lons) / len(node_lons)
    else:
        # Default to Salem city coordinates if no stations found
        center_lat = 11.6643
        center_lon = 78.1460
    
    # Create figure
    fig = go.Figure(data=edge_traces + [node_trace])
    
    # Update layout with map settings
    fig.update_layout(
        title=dict(
            text='Salem Division Railway Network',
            font=dict(size=24),
            x=0.5,
            xanchor='center'
        ),
        mapbox_style="open-street-map",
        mapbox=dict(
            center=dict(lat=center_lat, lon=center_lon),
            zoom=9,
            style='open-street-map'
        ),
        margin={"r":0, "t":40, "l":0, "b":0},
        height=800
    )
    
    # Save to HTML
    fig.write_html(OUTPUT_HTML)
    print(f"Geographic visualization saved to {OUTPUT_HTML}")

def main():
    # Load the network data
    network_data = load_network()
    if not network_data:
        print("Failed to load network data. Exiting.")
        return
    
    # Create the geographic visualization
    create_geographic_network(network_data)
    
    print("\nGeographic visualization complete!")
    print(f"Open {OUTPUT_HTML} in a web browser to view the interactive map.")
    print("Note: The map may take a moment to load due to the number of stations.")

if __name__ == "__main__":
    main()
