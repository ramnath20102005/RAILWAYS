import os
import pandas as pd
import plotly.graph_objects as go
from collections import defaultdict

# Set up paths
DATA_DIR = os.path.dirname(os.path.abspath(__file__))
SALEM_DIR = os.path.join(DATA_DIR, 'salem_division')
SCHEDULES_FILE = os.path.join(DATA_DIR, 'output', 'schedules.csv')
TRAINS_FILE = os.path.join(DATA_DIR, 'output', 'trains.csv')
STATIONS_FILE = os.path.join(SALEM_DIR, 'salem_stations.csv')
OUTPUT_HTML = os.path.join(SALEM_DIR, 'salem_network_enhanced.html')

# Major junctions to highlight
MAJOR_JUNCTIONS = {
    'SA': 'Salem Junction',
    'ED': 'Erode Junction',
    'CBE': 'Coimbatore Junction',
    'KRR': 'Karur Junction',
    'TPJ': 'Tiruchirappalli Junction',
    'HSRA': 'Hosur',
    'POY': 'Podanur Junction'
}

def load_data():
    """Load all required data"""
    print("Loading data...")
    
    # Load stations
    stations_df = pd.read_csv(STATIONS_FILE)
    print(f"Loaded {len(stations_df)} stations")
    
    # Load schedules
    schedules_df = pd.read_csv(SCHEDULES_FILE)
    print(f"Loaded {len(schedules_df)} schedule entries")
    
    # Load train details
    trains_df = pd.read_csv(TRAINS_FILE)
    print(f"Loaded {len(trains_df)} train details")
    
    return stations_df, schedules_df, trains_df

def filter_salem_division_schedules(stations_df, schedules_df, trains_df):
    """Filter schedules for Salem Division stations"""
    print("\nFiltering Salem Division schedules...")
    
    # Get list of Salem Division station codes
    salem_station_codes = set(stations_df['code'])
    
    # Filter schedules for Salem Division stations
    salem_schedules = schedules_df[schedules_df['station_code'].isin(salem_station_codes)].copy()
    
    # Merge with train details to get train names
    salem_schedules = pd.merge(
        salem_schedules,
        trains_df[['train_number', 'train_name']],
        on='train_number',
        how='left'
    )
    
    # First, ensure we have the station names from the stations data
    stations_lookup = dict(zip(stations_df['code'], stations_df['name']))
    
    # Add station names to the schedules
    salem_schedules['station_name'] = salem_schedules['station_code'].map(stations_lookup)
    
    # Select and rename columns
    result_df = salem_schedules[[
        'train_number', 'train_name', 'station_code', 'station_name',
        'arrival_time', 'departure_time', 'serial_number'
    ]].sort_values(['train_number', 'serial_number'])
    
    # Drop any rows with missing station names (shouldn't happen with our data)
    result_df = result_df.dropna(subset=['station_name'])
    
    # Save to CSV
    output_file = os.path.join(SALEM_DIR, 'salem_schedule_enhanced.csv')
    result_df.to_csv(output_file, index=False)
    print(f"Saved {len(result_df)} schedule entries to {output_file}")
    
    return result_df

def create_enhanced_visualization(stations_df, schedules_df):
    """Create an enhanced visualization with schedule data"""
    print("\nCreating enhanced visualization...")
    
    # Create figure
    fig = go.Figure()
    
    # 1. Add route lines (gray)
    route_traces = []
    
    # Group schedules by train to create routes
    for train_num, group in schedules_df.groupby('train_number'):
        # Sort by serial number
        group = group.sort_values('serial_number')
        
        # Get station coordinates
        route_lats = []
        route_lons = []
        
        for _, row in group.iterrows():
            station = stations_df[stations_df['code'] == row['station_code']]
            if not station.empty:
                route_lats.append(station['lat'].values[0])
                route_lons.append(station['lon'].values[0])
        
        # Add route trace if we have at least 2 points
        if len(route_lats) >= 2:
            route_traces.append(
                go.Scattermapbox(
                    lat=route_lats,
                    lon=route_lons,
                    mode='lines',
                    line=dict(width=1, color='gray'),
                    hoverinfo='none',
                    showlegend=False
                )
            )
    
    # Add all route traces to the figure
    for trace in route_traces:
        fig.add_trace(trace)
    
    # 2. Add station markers
    # Count trains per station
    station_trains = schedules_df.groupby('station_code')['train_number'].nunique().reset_index()
    station_trains.columns = ['code', 'train_count']
    stations_df = pd.merge(stations_df, station_trains, on='code', how='left')
    stations_df['train_count'] = stations_df['train_count'].fillna(0).astype(int)
    
    # Separate major junctions and other stations
    major_junctions = stations_df[stations_df['code'].isin(MAJOR_JUNCTIONS.keys())].copy()
    other_stations = stations_df[~stations_df['code'].isin(MAJOR_JUNCTIONS.keys())].copy()
    
    # Add non-junction stations (smaller blue markers)
    if not other_stations.empty:
        fig.add_trace(
            go.Scattermapbox(
                lat=other_stations['lat'],
                lon=other_stations['lon'],
                mode='markers',
                marker=dict(
                    size=6,
                    color='blue',
                    opacity=0.7
                ),
                text=other_stations.apply(
                    lambda x: f"{x['name']} ({x['code']})<br>Trains: {x['train_count']}",
                    axis=1
                ),
                hoverinfo='text',
                name='Stations',
                showlegend=True
            )
        )
    
    # Add major junctions (larger red markers)
    if not major_junctions.empty:
        fig.add_trace(
            go.Scattermapbox(
                lat=major_junctions['lat'],
                lon=major_junctions['lon'],
                mode='markers+text',
                marker=dict(
                    size=10,
                    color='red',
                    opacity=0.9
                ),
                text=major_junctions['code'],
                textposition='top center',
                textfont=dict(
                    size=10,
                    color='black'
                ),
                hovertext=major_junctions.apply(
                    lambda x: f"{x['name']} (Junction)<br>Code: {x['code']}<br>Trains: {x['train_count']}",
                    axis=1
                ),
                hoverinfo='text',
                name='Major Junctions',
                showlegend=True
            )
        )
    
    # Calculate map center (mean of all coordinates)
    center_lat = stations_df['lat'].mean()
    center_lon = stations_df['lon'].mean()
    
    # Update layout
    fig.update_layout(
        title=dict(
            text='Salem Division Railway Network (Enhanced)',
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
        height=800,
        legend=dict(
            yanchor="top",
            y=0.99,
            xanchor="left",
            x=0.01,
            bgcolor='rgba(255, 255, 255, 0.7)'
        )
    )
    
    # Save to HTML
    fig.write_html(OUTPUT_HTML)
    print(f"Enhanced visualization saved to {OUTPUT_HTML}")

def main():
    # Load data
    stations_df, schedules_df, trains_df = load_data()
    
    # Filter and process Salem Division schedules
    salem_schedules = filter_salem_division_schedules(stations_df, schedules_df, trains_df)
    
    # Create enhanced visualization
    create_enhanced_visualization(stations_df, salem_schedules)
    
    print("\nEnhancement complete!")
    print(f"Open {OUTPUT_HTML} in a web browser to view the enhanced map.")

if __name__ == "__main__":
    main()
