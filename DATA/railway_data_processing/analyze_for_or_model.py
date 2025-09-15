import pandas as pd
import os
import numpy as np
from collections import defaultdict

# Set paths
ENHANCED_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'enhanced_data')
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'or_model_data')
os.makedirs(OUTPUT_DIR, exist_ok=True)

def load_enhanced_data():
    """Load the enhanced data files"""
    print("Loading enhanced data...")
    data = {}
    
    files = [
        ('stations', 'enhanced_stations.csv'),
        ('trains', 'enhanced_trains.csv'),
        ('routes', 'enhanced_routes.csv'),
        ('schedules', 'schedules.csv')
    ]
    
    for name, file in files:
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

def analyze_train_priorities(trains_df):
    """Analyze train priority distribution"""
    print("\n=== Train Priority Analysis ===")
    if trains_df is None or 'priority' not in trains_df.columns:
        print("No train priority data available")
        return
    
    # Priority distribution
    priority_dist = trains_df['priority'].value_counts().sort_index()
    print("\nTrain Priority Distribution:")
    print(priority_dist)
    
    # Priority by train type
    if 'train_type' in trains_df.columns:
        print("\nPriority by Train Type:")
        print(trains_df.groupby('train_type')['priority'].value_counts().unstack().fillna(0).astype(int))
    
    return priority_dist

def analyze_station_capacity(stations_df, routes_df):
    """Analyze station capacity and congestion"""
    print("\n=== Station Capacity Analysis ===")
    if stations_df is None or routes_df is None:
        print("Missing required data")
        return
    
    # Count trains per station
    station_trains = routes_df['station_code'].value_counts().reset_index()
    station_trains.columns = ['station_code', 'train_count']
    
    # Merge with station info
    station_stats = pd.merge(
        station_trains,
        stations_df[['station_code', 'station_name', 'zone', 'division']],
        on='station_code',
        how='left'
    )
    
    # Top 20 busiest stations
    print("\nTop 20 Busiest Stations:")
    print(station_stats.sort_values('train_count', ascending=False).head(20).to_string(index=False))
    
    # Busiest stations by zone
    if 'zone' in station_stats.columns:
        print("\nBusiest Stations by Zone:")
        print(station_stats.sort_values(['zone', 'train_count'], ascending=[True, False])
              .groupby('zone').head(3).to_string(index=False))
    
    return station_stats

def analyze_schedule_density(schedules_df, trains_df):
    """Analyze schedule density and potential conflicts"""
    print("\n=== Schedule Density Analysis ===")
    if schedules_df is None or trains_df is None:
        print("Missing required data")
        return
    
    # Convert time strings to datetime for analysis
    schedules = schedules_df.copy()
    
    # Extract hour from departure time
    schedules['departure_hour'] = pd.to_datetime(schedules['departure_time'], format='%H:%M', errors='coerce').dt.hour
    
    # Count departures by hour
    hourly_departures = schedules['departure_hour'].value_counts().sort_index()
    
    print("\nHourly Departure Distribution:")
    print(hourly_departures)
    
    # Merge with train priorities
    schedules_with_priority = pd.merge(
        schedules,
        trains_df[['train_number', 'priority']],
        on='train_number',
        how='left'
    )
    
    # Peak hours analysis by priority
    if 'priority' in schedules_with_priority.columns:
        print("\nPeak Hours by Train Priority:")
        peak_hours = schedules_with_priority.pivot_table(
            index='departure_hour',
            columns='priority',
            values='train_number',
            aggfunc='count',
            fill_value=0
        )
        print(peak_hours)
    
    return {
        'hourly_departures': hourly_departures,
        'schedules_with_priority': schedules_with_priority
    }

def identify_potential_conflicts(routes_df, schedules_df):
    """Identify potential conflict points in the schedule"""
    print("\n=== Potential Conflict Points ===")
    if routes_df is None or schedules_df is None:
        print("Missing required data")
        return
    
    # This is a simplified analysis - a full conflict detection would require more detailed data
    # about track capacity, platform availability, etc.
    
    # Get stations with multiple trains at similar times
    station_trains = schedules_df.groupby('station_code').agg({
        'train_number': 'nunique',
        'departure_time': 'count'
    }).sort_values('train_number', ascending=False)
    
    print("\nStations with Most Train Movements:")
    print(station_trains.head(10))
    
    # Identify stations where many trains might need to cross
    crossing_stations = station_trains[station_trains['train_number'] > 50].index.tolist()
    print(f"\n{len(crossing_stations)} potential crossing stations identified")
    
    return crossing_stations

def prepare_or_model_inputs(data):
    """Prepare inputs for the OR model"""
    print("\n=== Preparing OR Model Inputs ===")
    
    if not all(k in data for k in ['trains', 'stations', 'routes', 'schedules']):
        print("Missing required data for OR model preparation")
        return
    
    # 1. Trains data with priorities
    trains = data['trains'].copy()
    
    # 2. Stations with capacity information
    stations = data['stations'].copy()
    
    # 3. Train routes with sequence
    routes = data['routes'].copy()
    
    # 4. Schedule information
    schedules = data['schedules'].copy()
    
    # 5. Calculate station pairs for each train
    train_routes = {}
    for train_num, group in routes.groupby('train_number'):
        stations_in_order = group.sort_values('sequence_number')['station_code'].tolist()
        train_routes[train_num] = list(zip(stations_in_order[:-1], stations_in_order[1:]))
    
    # 6. Identify potential conflict points (simplified)
    conflict_points = identify_potential_conflicts(routes, schedules)
    
    # 7. Save prepared data
    prepared_data = {
        'trains': trains,
        'stations': stations,
        'train_routes': train_routes,
        'conflict_points': conflict_points,
        'schedules': schedules
    }
    
    # Save to files
    for name, df in prepared_data.items():
        if isinstance(df, pd.DataFrame):
            path = os.path.join(OUTPUT_DIR, f'or_{name}.csv')
            df.to_csv(path, index=False)
            print(f"Saved {len(df)} records to {path}")
    
    # Save non-DataFrame data
    import json
    with open(os.path.join(OUTPUT_DIR, 'or_train_routes.json'), 'w') as f:
        json.dump(train_routes, f)
    print(f"Saved train routes to {os.path.join(OUTPUT_DIR, 'or_train_routes.json')}")
    
    with open(os.path.join(OUTPUT_DIR, 'or_conflict_points.json'), 'w') as f:
        json.dump(conflict_points, f)
    print(f"Saved conflict points to {os.path.join(OUTPUT_DIR, 'or_conflict_points.json')}")
    
    return prepared_data

def main():
    # Load the enhanced data
    data = load_enhanced_data()
    
    if not data:
        print("No enhanced data found. Please run enhance_railway_data.py first.")
        return
    
    # Perform analyses
    priority_analysis = analyze_train_priorities(data.get('trains'))
    station_analysis = analyze_station_capacity(data.get('stations'), data.get('routes'))
    schedule_analysis = analyze_schedule_density(data.get('schedules'), data.get('trains'))
    
    # Prepare data for OR model
    or_inputs = prepare_or_model_inputs(data)
    
    print("\nAnalysis complete! OR model inputs are ready in the 'or_model_data' directory.")

if __name__ == "__main__":
    main()
