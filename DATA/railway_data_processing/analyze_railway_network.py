import pandas as pd
import os
import json
from collections import defaultdict

# Set paths
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')

print("=== Railway Network Analysis ===\n")

def load_data():
    """Load and return all data files"""
    data = {}
    
    # Load stations data
    try:
        data['stations'] = pd.read_csv(os.path.join(DATA_DIR, 'stations.csv'))
        print(f"Loaded {len(data['stations'])} stations")
    except Exception as e:
        print(f"Error loading stations: {e}")
        return None
    
    # Load trains data
    try:
        data['trains'] = pd.read_csv(os.path.join(DATA_DIR, 'trains.csv'))
        print(f"Loaded {len(data['trains'])} trains")
    except Exception as e:
        print(f"Error loading trains: {e}")
        return None
    
    # Load routes data
    try:
        data['routes'] = pd.read_csv(os.path.join(DATA_DIR, 'routes.csv'))
        print(f"Loaded {len(data['routes'])} route segments")
    except Exception as e:
        print(f"Error loading routes: {e}")
        return None
    
    # Load schedules data if available
    try:
        data['schedules'] = pd.read_csv(os.path.join(DATA_DIR, 'schedules.csv'))
        print(f"Loaded {len(data['schedules'])} schedule entries")
    except Exception as e:
        print(f"Note: Could not load schedules: {e}")
    
    return data

def analyze_network(data):
    """Analyze the railway network structure"""
    print("\n=== Network Analysis ===")
    
    # 1. Basic network statistics
    stations = data['stations']
    trains = data['trains']
    routes = data['routes']
    
    print(f"\nTotal stations: {len(stations)}")
    print(f"Total trains: {len(trains)}")
    print(f"Total route segments: {len(routes)}")
    
    # 2. Station connectivity
    print("\nStation Connectivity:")
    
    # Count routes through each station
    # In this data structure, each row is a station in a train's route
    # So we can count how many times each station appears in routes
    station_counts = routes['station_code'].value_counts()
    
    # For route segments, we need to look at consecutive stations in each train's route
    # This is a simplified approach - in a full analysis, we'd look at actual connections
    outgoing = routes.groupby('train_number').apply(
        lambda x: x.iloc[:-1].set_index('sequence_number')['station_code']
    ).reset_index()
    
    incoming = routes.groupby('train_number').apply(
        lambda x: x.iloc[1:].set_index('sequence_number')['station_code']
    ).reset_index()
    
    outgoing_counts = outgoing['station_code'].value_counts()
    incoming_counts = incoming['station_code'].value_counts()
    
    # Combine into a single DataFrame
    station_connectivity = pd.DataFrame({
        'total_routes': station_counts,
        'outgoing_routes': outgoing_counts,
        'incoming_routes': incoming_counts
    }).fillna(0).astype(int)
    
    # Add station names
    station_connectivity = station_connectivity.merge(
        stations[['station_code', 'station_name']],
        left_index=True,
        right_on='station_code',
        how='left'
    )
    
    # Ensure we have all stations with at least one route
    all_stations = pd.DataFrame(index=data['stations']['station_code'])
    station_connectivity = all_stations.join(station_connectivity, how='left').fillna(0).astype(int)
    
    # Sort by total routes
    station_connectivity = station_connectivity.sort_values('total_routes', ascending=False)
    
    print("\nTop 10 most connected stations:")
    print(station_connectivity[['station_code', 'station_name', 'total_routes']].head(10).to_string(index=False))
    
    # 3. Train routes analysis
    print("\nTrain Routes Analysis:")
    
    # Count stations per train
    stations_per_train = routes.groupby('train_number').size()
    print("\nStations per train:")
    print(stations_per_train.describe())
    
    # 4. Route distances (if available)
    if 'distance' in routes.columns:
        print("\nRoute segment distances (km):")
        print(routes['distance'].describe())
    
    return station_connectivity

def analyze_train_operations(data):
    """Analyze train operations and schedules"""
    print("\n=== Train Operations Analysis ===")
    
    trains = data['trains']
    routes = data['routes']
    
    # 1. Train types and priorities
    print("\nTrain Types:")
    
    # Extract train type from name (simplified)
    trains['train_type'] = trains['train_name'].str.extract(r'([A-Za-z\s]+)')
    train_types = trains['train_type'].value_counts().head(10)
    print("\nMost common train types:")
    print(train_types)
    
    # 2. Train routes and stops
    print("\nTrain Stops:")
    
    # Count stops per train
    stops_per_train = routes.groupby('train_number').size()
    
    # Merge with train data
    train_stats = pd.merge(
        trains[['train_number', 'train_name', 'train_type']],
        stops_per_train.rename('num_stops').reset_index(),
        on='train_number',
        how='left'
    )
    
    print("\nAverage stops by train type:")
    print(train_stats.groupby('train_type')['num_stops'].mean().sort_values(ascending=False))
    
    # 3. Schedule analysis (if available)
    if 'schedules' in data:
        print("\nSchedule Analysis:")
        schedules = data['schedules']
        
        # Convert times to datetime
        schedules['arrival_time'] = pd.to_datetime(schedules['arrival_time'], format='%H:%M', errors='coerce')
        schedules['departure_time'] = pd.to_datetime(schedules['departure_time'], format='%H:%M', errors='coerce')
        
        # Extract hour of day
        schedules['arrival_hour'] = schedules['arrival_time'].dt.hour
        schedules['departure_hour'] = schedules['departure_time'].dt.hour
        
        print("\nDepartures by hour:")
        print(schedules['departure_hour'].value_counts().sort_index())
    
    return train_stats

def identify_key_stations(station_connectivity, threshold=100):
    """Identify key stations based on connectivity"""
    print(f"\n=== Key Stations (>{threshold} routes) ===")
    
    key_stations = station_connectivity[station_connectivity['total_routes'] > threshold]
    print(f"\nFound {len(key_stations)} key stations:")
    print(key_stations[['station_code', 'station_name', 'total_routes']].sort_values('total_routes', ascending=False).to_string(index=False))
    
    return key_stations

def main():
    # Load the data
    data = load_data()
    if not data:
        print("Failed to load data. Exiting.")
        return
    
    # Analyze network structure
    station_connectivity = analyze_network(data)
    
    # Analyze train operations
    train_stats = analyze_train_operations(data)
    
    # Identify key stations
    key_stations = identify_key_stations(station_connectivity)
    
    print("\n=== Analysis Complete ===")
    
    # Save key findings
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'analysis_results')
    os.makedirs(output_dir, exist_ok=True)
    
    station_connectivity.to_csv(os.path.join(output_dir, 'station_connectivity.csv'), index=False)
    train_stats.to_csv(os.path.join(output_dir, 'train_statistics.csv'), index=False)
    key_stations.to_csv(os.path.join(output_dir, 'key_stations.csv'), index=False)
    
    print(f"\nAnalysis results saved to: {output_dir}")

if __name__ == "__main__":
    main()
