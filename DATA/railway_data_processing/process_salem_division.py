import json
import os
import pandas as pd
from datetime import datetime

# Set up paths
DATA_DIR = os.path.dirname(os.path.abspath(__file__))
SALEM_TOPO_FILE = os.path.join(DATA_DIR, '..', 'salem_division_topology_final.json')
SCHEDULES_FILE = os.path.join(DATA_DIR, 'output', 'schedules.csv')
OUTPUT_DIR = os.path.join(DATA_DIR, 'salem_division')
LOG_FILE = os.path.join(OUTPUT_DIR, 'salem_processing.log')

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

def setup_logging():
    """Initialize logging to file"""
    with open(LOG_FILE, 'w') as f:
        f.write(f"Salem Division Data Processing Log - {datetime.now()}\n")
        f.write("="*50 + "\n\n")

def log_message(message):
    """Log a message to the log file"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, 'a') as f:
        f.write(f"[{timestamp}] {message}\n")

def process_station_data():
    """Process Salem Division station data from JSON"""
    log_message("Starting Salem Division station data processing")
    
    try:
        # Load the topology data
        with open(SALEM_TOPO_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Extract stations
        stations = data.get('stations', [])
        log_message(f"Found {len(stations)} stations in the topology data")
        
        # Process stations
        processed_stations = []
        missing_coords = 0
        
        for station in stations:
            if 'lat' not in station or 'lon' not in station or station['lat'] is None or station['lon'] is None:
                missing_coords += 1
                log_message(f"Warning: Station {station.get('code', 'unknown')} is missing coordinates")
                continue
                
            processed_stations.append({
                'code': station.get('code', ''),
                'name': station.get('name', ''),
                'lat': station['lat'],
                'lon': station['lon'],
                'osm_id': station.get('osm_id', '')
            })
        
        # Create DataFrame and save to CSV
        df_stations = pd.DataFrame(processed_stations)
        output_file = os.path.join(OUTPUT_DIR, 'salem_stations.csv')
        df_stations.to_csv(output_file, index=False)
        
        log_message(f"Processed {len(processed_stations)} stations with valid coordinates")
        log_message(f"Skipped {missing_coords} stations due to missing coordinates")
        log_message(f"Station data saved to {output_file}")
        
        return df_stations
        
    except Exception as e:
        log_message(f"Error processing station data: {str(e)}")
        return None

def process_schedule_data(station_codes):
    """Filter and process schedule data for Salem Division stations"""
    log_message("Processing schedule data for Salem Division")
    
    try:
        # Load the full schedule data
        df_schedules = pd.read_csv(SCHEDULES_FILE)
        log_message(f"Loaded {len(df_schedules)} schedule entries from national data")
        
        # Filter for Salem Division stations
        salem_schedules = df_schedules[
            df_schedules['station_code'].isin(station_codes)
        ].copy()
        
        # Sort by train number and serial number
        salem_schedules = salem_schedules.sort_values(['train_number', 'serial_number'])
        
        # Save to CSV
        output_file = os.path.join(OUTPUT_DIR, 'salem_schedule.csv')
        salem_schedules.to_csv(output_file, index=False)
        
        log_message(f"Found {len(salem_schedules)} schedule entries for Salem Division")
        log_message(f"Schedule data saved to {output_file}")
        
        return salem_schedules
        
    except Exception as e:
        log_message(f"Error processing schedule data: {str(e)}")
        return None

def create_visualization(stations_df, schedules_df):
    """Create an interactive map visualization"""
    log_message("Creating interactive map visualization")
    
    try:
        import plotly.graph_objects as go
        
        # Create edge traces (track sections)
        edge_traces = []
        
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
                edge_traces.append(
                    go.Scattermapbox(
                        lat=route_lats,
                        lon=route_lons,
                        mode='lines',
                        line=dict(width=1, color='gray'),
                        hoverinfo='none',
                        showlegend=False
                    )
                )
        
        # Create node trace for stations
        node_trace = go.Scattermapbox(
            lat=stations_df['lat'],
            lon=stations_df['lon'],
            mode='markers',
            marker=dict(
                size=6,
                color='red',
                opacity=0.8
            ),
            text=stations_df['name'] + ' (' + stations_df['code'] + ')',
            hoverinfo='text',
            showlegend=False
        )
        
        # Create figure
        fig = go.Figure(edge_traces + [node_trace])
        
        # Calculate map center (mean of all coordinates)
        center_lat = stations_df['lat'].mean()
        center_lon = stations_df['lon'].mean()
        
        # Update layout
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
        output_file = os.path.join(OUTPUT_DIR, 'salem_network_map.html')
        fig.write_html(output_file)
        log_message(f"Interactive map saved to {output_file}")
        
    except Exception as e:
        log_message(f"Error creating visualization: {str(e)}")

def main():
    # Set up logging
    setup_logging()
    
    # Process station data
    stations_df = process_station_data()
    if stations_df is None or stations_df.empty:
        log_message("Failed to process station data. Exiting.")
        return
    
    # Process schedule data
    station_codes = set(stations_df['code'].unique())
    schedules_df = process_schedule_data(station_codes)
    
    # Create visualization
    create_visualization(stations_df, schedules_df)
    
    log_message("\nProcessing complete!")
    print(f"Processing complete. Check {LOG_FILE} for details.")

if __name__ == "__main__":
    main()
