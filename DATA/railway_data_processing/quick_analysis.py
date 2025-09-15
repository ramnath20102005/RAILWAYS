import pandas as pd
import os
import json
from collections import defaultdict

# Set paths
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')

print("=== Quick Data Analysis ===\n")

# 1. Load and analyze stations data
print("1. Stations Data:")
print("----------------")
try:
    stations = pd.read_csv(os.path.join(DATA_DIR, 'stations.csv'))
    print(f"Total stations: {len(stations)}")
    print("\nSample stations:")
    print(stations.head(3).to_string())
    
    # Check for missing data
    print("\nMissing values per column:")
    print(stations.isnull().sum())
    
    # Count stations by zone if zone column exists
    if 'zone' in stations.columns:
        print("\nStations by zone:")
        print(stations['zone'].value_counts().head())
except Exception as e:
    print(f"Error loading stations data: {e}")

# 2. Load and analyze trains data
print("\n2. Trains Data:")
print("--------------")
try:
    trains = pd.read_csv(os.path.join(DATA_DIR, 'trains.csv'))
    print(f"Total trains: {len(trains)}")
    print("\nSample trains:")
    print(trains.head(3).to_string())
    
    # Analyze train types
    print("\nTrain name patterns (first 10):")
    print(trains['train_name'].value_counts().head(10))
    
    # Analyze distances
    print("\nDistance statistics (km):")
    print(trains['distance_km'].describe())
except Exception as e:
    print(f"Error loading trains data: {e}")

# 3. Load and analyze routes data
print("\n3. Routes Data:")
print("--------------")
try:
    routes = pd.read_csv(os.path.join(DATA_DIR, 'routes.csv'))
    print(f"Total route segments: {len(routes)}")
    print("\nSample routes:")
    print(routes.head(3).to_string())
    
    # Count routes per train
    routes_per_train = routes['train_number'].value_counts()
    print("\nAverage stations per train:", routes_per_train.mean())
    print("Min stations:", routes_per_train.min())
    print("Max stations:", routes_per_train.max())
    
    # Most common station sequences
    print("\nMost common station pairs:")
    station_pairs = routes.groupby(['from_station', 'to_station']).size().sort_values(ascending=False)
    print(station_pairs.head())
except Exception as e:
    print(f"Error loading routes data: {e}")

# 4. Check data relationships
print("\n4. Data Relationships:")
print("----------------------")
try:
    # Check if all train numbers in routes exist in trains data
    if 'routes' in locals() and 'trains' in locals():
        route_trains = set(routes['train_number'].astype(str))
        train_numbers = set(trains['train_number'].astype(str))
        missing_in_trains = route_trains - train_numbers
        print(f"Trains in routes but not in trains data: {len(missing_in_trains)}")
    
    # Check station references
    if 'routes' in locals() and 'stations' in locals():
        route_stations = set(routes['from_station']).union(set(routes['to_station']))
        known_stations = set(stations['station_code'])
        missing_stations = route_stations - known_stations
        print(f"Stations in routes but not in stations data: {len(missing_stations)}")
        
        if missing_stations:
            print("First 5 missing stations:", list(missing_stations)[:5])

except Exception as e:
    print(f"Error analyzing relationships: {e}")

# 5. Basic operational analysis
print("\n5. Operational Analysis:")
print("------------------------")
try:
    if 'routes' in locals() and 'trains' in locals():
        # Merge routes with train data
        routes_with_priority = pd.merge(
            routes, 
            trains[['train_number', 'train_name']], 
            on='train_number',
            how='left'
        )
        
        # Count trains per station
        station_trains = pd.concat([
            routes[['from_station', 'train_number']],
            routes[['to_station', 'train_number']].rename(columns={'to_station': 'from_station'})
        ]).drop_duplicates()
        
        station_trains_count = station_trains['from_station'].value_counts()
        print("\nBusiest stations by number of trains:")
        print(station_trains_count.head(10))
        
        # Add station names if available
        if 'stations' in locals():
            busiest_stations = station_trains_count.head(10).reset_index()
            busiest_stations.columns = ['station_code', 'train_count']
            busiest_stations = pd.merge(
                busiest_stations,
                stations[['station_code', 'station_name']],
                on='station_code',
                how='left'
            )
            print("\nBusiest stations with names:")
            print(busiste_stations[['station_code', 'station_name', 'train_count']].to_string(index=False))
            
except Exception as e:
    print(f"Error in operational analysis: {e}")

print("\n=== Analysis Complete ===")
