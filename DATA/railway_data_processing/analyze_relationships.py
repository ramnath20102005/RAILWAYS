import pandas as pd
import os
import json
from tqdm import tqdm

# Set paths
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')

# Load the processed data
def load_processed_data():
    """Load all processed CSV files"""
    print("Loading processed data...")
    data = {}
    
    files = {
        'trains': 'trains.csv',
        'stations': 'stations.csv',
        'schedules': 'schedules.csv',
        'routes': 'routes.csv',
        'train_stations': 'train_stations.csv'
    }
    
    for name, file in files.items():
        try:
            path = os.path.join(DATA_DIR, file)
            if os.path.exists(path):
                data[name] = pd.read_csv(path)
                print(f"Loaded {len(data[name])} records from {file}")
            else:
                print(f"Warning: {file} not found")
        except Exception as e:
            print(f"Error loading {file}: {str(e)}")
    
    return data

def analyze_relationships(data):
    """Analyze relationships between different datasets"""
    print("\n=== Analyzing Data Relationships ===")
    
    # 1. Trains Analysis
    if 'trains' in data:
        trains = data['trains']
        print(f"\n1. Trains Analysis ({len(trains)} trains)")
        print("-" * 50)
        print("Train Types:")
        print(trains['train_name'].str.extract(r'(\w+)\s+', expand=False).value_counts().head(10))
        
        print("\nTrain Statistics:")
        print(f"Average distance: {trains['distance_km'].mean():.1f} km")
        print(f"Average stations per train: {trains['number_of_stations'].mean():.1f}")
    
    # 2. Stations Analysis
    if 'stations' in data:
        stations = data['stations']
        print(f"\n2. Stations Analysis ({len(stations)} stations)")
        print("-" * 50)
        print("Top 10 Busiest Stations (by number of trains):")
        print(stations.sort_values('number_of_trains', ascending=False)[['station_code', 'station_name', 'number_of_trains']].head(10))
    
    # 3. Schedules Analysis
    if 'schedules' in data and 'trains' in data:
        schedules = data['schedules']
        print(f"\n3. Schedules Analysis ({len(schedules)} schedule entries)")
        print("-" * 50)
        
        # Merge with train data
        merged = pd.merge(schedules, data['trains'][['train_number', 'train_name']], 
                         on='train_number', how='left')
        
        # Analyze halt times
        print("\nHalt Time Analysis:")
        print(merged['halt_time_minutes'].describe())
        
        # Analyze schedule times
        print("\nDeparture Time Distribution (by hour):")
        merged['departure_hour'] = pd.to_datetime(merged['departure_time'], format='%H:%M', errors='coerce').dt.hour
        print(merged['departure_hour'].value_counts().sort_index())
    
    # 4. Route Analysis
    if 'routes' in data and 'trains' in data:
        routes = data['routes']
        print(f"\n4. Route Analysis ({len(routes)} route segments)")
        print("-" * 50)
        
        # Analyze route lengths
        route_lengths = routes.groupby('train_number').size()
        print("\nRoute Lengths (number of stations per train):")
        print(route_lengths.describe())
        
        # Merge with train data
        route_stats = routes.groupby('train_number').agg({
            'sequence_number': 'max',
            'station_code': 'nunique'
        }).reset_index()
        
        route_stats = pd.merge(route_stats, 
                             data['trains'][['train_number', 'train_name', 'distance_km']],
                             on='train_number')
        
        print("\nAverage distance between stations:")
        route_stats['avg_distance_per_station'] = route_stats['distance_km'] / route_stats['station_code']
        print(route_stats['avg_distance_per_station'].describe())

def check_data_quality(data):
    """Check for data quality issues"""
    print("\n=== Data Quality Check ===")
    
    # Check for missing values
    for name, df in data.items():
        print(f"\nMissing values in {name}:")
        print(df.isnull().sum())
    
    # Check for consistency between datasets
    if 'trains' in data and 'routes' in data:
        train_numbers = set(data['trains']['train_number'].astype(str))
        route_trains = set(data['routes']['train_number'].astype(str))
        
        print("\nTrain numbers in routes but not in trains:", len(route_trains - train_numbers))
        print("Train numbers in trains but not in routes:", len(train_numbers - route_trains))

def main():
    # Load the data
    data = load_processed_data()
    
    if not data:
        print("No data loaded. Please check if the processed CSV files exist in the output directory.")
        return
    
    # Analyze relationships
    analyze_relationships(data)
    
    # Check data quality
    check_data_quality(data)
    
    print("\nAnalysis complete!")

if __name__ == "__main__":
    main()
