import json
import pandas as pd
import os
from datetime import datetime
import geojson
from tqdm import tqdm

# Define file paths
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')

# Create output directory if it doesn't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)

# File paths
TRAINS_DICT_PATH = os.path.join(DATA_DIR, 'Indian-Railways-Data', 'trains_dict.json')
SCHEDULES_DICT_PATH = os.path.join(DATA_DIR, 'Indian-Railways-Data', 'schedules_dict.json')
STATIONS_DICT_PATH = os.path.join(DATA_DIR, 'Indian-Railways-Data', 'stations_dict.json')
STATIONS_GEOJSON_PATH = os.path.join(DATA_DIR, '0c0587f3ae31277411960f70128d682f', 'india_railway_stations.geojson')
NETWORK_GEOJSON_PATH = os.path.join(DATA_DIR, '0c0587f3ae31277411960f70128d682f', 'railway_network.geojson')
STATIONS_LIST_JSON = os.path.join(DATA_DIR, 'list-of-stations', 'indian-railway-dataset', 'list_of_stations.json')

def load_json_file(file_path):
    """Helper function to load JSON files with error handling"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {file_path}: {str(e)}")
        return None

def load_geojson_file(file_path):
    """Helper function to load GeoJSON files"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return geojson.load(f)
    except Exception as e:
        print(f"Error loading GeoJSON {file_path}: {str(e)}")
        return None

def process_trains_data():
    """Process trains_dict.json into a structured DataFrame"""
    print("Processing trains data...")
    trains_data = load_json_file(TRAINS_DICT_PATH)
    
    trains_list = []
    for train_num, train_info in trains_data.items():
        train_dict = {
            'train_number': train_num,
            'train_name': train_info.get('Train_name', ''),
            'origin_station_code': train_info.get('From_station', ''),
            'destination_station_code': train_info.get('To_station', ''),
            'pair_train_number': train_info.get('Pair', ''),
            'duration': train_info.get('Duration', ''),
            'distance_km': train_info.get('Distance', 0),
            'runs_monday': bool(train_info.get('Runs_on', {}).get('mon', 0)),
            'runs_tuesday': bool(train_info.get('Runs_on', {}).get('tue', 0)),
            'runs_wednesday': bool(train_info.get('Runs_on', {}).get('wed', 0)),
            'runs_thursday': bool(train_info.get('Runs_on', {}).get('thu', 0)),
            'runs_friday': bool(train_info.get('Runs_on', {}).get('fri', 0)),
            'runs_saturday': bool(train_info.get('Runs_on', {}).get('sat', 0)),
            'runs_sunday': bool(train_info.get('Runs_on', {}).get('sun', 0)),
            'number_of_stations': len(train_info.get('Stations', []))
        }
        trains_list.append(train_dict)
    
    trains_df = pd.DataFrame(trains_list)
    return trains_df

def process_stations_data():
    """Process stations data from multiple sources into a structured DataFrame"""
    print("Processing stations data...")
    # Load data from stations_dict.json
    stations_dict = load_json_file(STATIONS_DICT_PATH)
    
    # Create a set of all unique station codes
    all_station_codes = set()
    
    # Add stations from stations_dict
    if stations_dict:
        all_station_codes.update(stations_dict.keys())
    
    # Create a dictionary to store station information
    stations_data = {}
    
    # Add information from stations_dict
    for code, info in stations_dict.items():
        stations_data[code] = {
            'station_code': code,
            'station_name': info.get('Station_name', ''),
            'number_of_trains': len(info.get('Trains', [])),
            'source': 'stations_dict.json'
        }
    
    # Add information from india_railway_stations.geojson if available
    stations_geojson = load_geojson_file(STATIONS_GEOJSON_PATH)
    if stations_geojson and 'features' in stations_geojson:
        for feature in stations_geojson['features']:
            props = feature.get('properties', {})
            code = props.get('code', '').strip()
            if not code:
                continue
                
            if code not in stations_data:
                stations_data[code] = {'station_code': code, 'source': 'geojson'}
            
            # Update with geojson data
            stations_data[code].update({
                'station_name': props.get('name', '').strip(),
                'zone': props.get('zone', '').strip(),
                'state': props.get('state', '').strip(),
                'latitude': feature.get('geometry', {}).get('coordinates', [None, None])[1],
                'longitude': feature.get('geometry', {}).get('coordinates', [None, None])[0],
                'source': stations_data[code].get('source', '') + ',geojson'
            })
    
    # Convert to DataFrame
    stations_df = pd.DataFrame(list(stations_data.values()))
    
    # Ensure we have consistent column order
    column_order = [
        'station_code', 'station_name', 'zone', 'state', 
        'latitude', 'longitude', 'number_of_trains', 'source'
    ]
    
    # Add any missing columns with default values
    for col in column_order:
        if col not in stations_df.columns:
            stations_df[col] = None
    
    # Reorder columns
    stations_df = stations_df[column_order]
    
    return stations_df

def process_schedules_data():
    """Process schedules_dict.json into a structured DataFrame"""
    print("Processing schedules data...")
    schedules_data = load_json_file(SCHEDULES_DICT_PATH)
    
    schedules_list = []
    
    for train_num, stations in tqdm(schedules_data.items(), desc="Processing schedules"):
        for station_code, schedule in stations.items():
            # Skip if schedule is not a dictionary
            if not isinstance(schedule, dict):
                continue
                
            # Convert times to datetime objects for easier manipulation
            arrival = schedule.get('Arrival Time', '--')
            departure = schedule.get('Departure Time', '--')
            
            # Calculate halt time in minutes if possible
            halt_time_min = None
            if arrival != '--' and departure != '--':
                try:
                    fmt = '%H:%M'
                    if ':' in arrival and ':' in departure:
                        # Handle times like '05:15' or '17:30'
                        arr_dt = datetime.strptime(arrival, fmt)
                        dep_dt = datetime.strptime(departure, fmt)
                        
                        # Handle overnight halts where departure is next day
                        if dep_dt < arr_dt:
                            dep_dt = datetime.strptime(departure + ' +1 day', '%H:%M +%d day')
                        
                        halt_time_min = int((dep_dt - arr_dt).total_seconds() / 60)
                except Exception as e:
                    print(f"Error calculating halt time for train {train_num} at {station_code}: {e}")
            
            schedule_dict = {
                'train_number': train_num,
                'station_code': station_code,
                'serial_number': schedule.get('Serial_No', 0),
                'station_name': schedule.get('Station Name', ''),
                'route_number': schedule.get('Route Number', 0),
                'arrival_time': arrival,
                'departure_time': departure,
                'halt_time_minutes': halt_time_min,
                'distance_from_origin': schedule.get('Distance', 0),
                'day_of_journey': schedule.get('Day', 1),
                'source': 'schedules_dict.json'
            }
            schedules_list.append(schedule_dict)
    
    schedules_df = pd.DataFrame(schedules_list)
    return schedules_df

def process_routes_data(trains_data):
    """Process train routes from trains_dict.json"""
    print("Processing routes data...")
    trains_dict = load_json_file(TRAINS_DICT_PATH)
    
    routes_list = []
    
    for train_num, train_info in trains_dict.items():
        stations = train_info.get('Stations', [])
        for seq, station_code in enumerate(stations, 1):
            routes_list.append({
                'train_number': train_num,
                'station_code': station_code,
                'sequence_number': seq
            })
    
    routes_df = pd.DataFrame(routes_list)
    return routes_df

def process_train_stations():
    """Create a mapping of trains to stations they pass through"""
    print("Processing train-station mappings...")
    stations_dict = load_json_file(STATIONS_DICT_PATH)
    
    train_stations_list = []
    
    for station_code, station_info in stations_dict.items():
        for train_num in station_info.get('Trains', []):
            train_stations_list.append({
                'station_code': station_code,
                'train_number': train_num
            })
    
    train_stations_df = pd.DataFrame(train_stations_list)
    return train_stations_df

def save_to_csv(df, filename):
    """Save DataFrame to CSV in the output directory"""
    if df is not None and not df.empty:
        filepath = os.path.join(OUTPUT_DIR, filename)
        df.to_csv(filepath, index=False)
        print(f"Saved {len(df)} records to {filepath}")
    else:
        print(f"No data to save for {filename}")

def main():
    print("Starting railway data processing...")
    
    # Process each data type
    trains_df = process_trains_data()
    stations_df = process_stations_data()
    schedules_df = process_schedules_data()
    routes_df = process_routes_data(trains_df)
    train_stations_df = process_train_stations()
    
    # Save to CSV files
    save_to_csv(trains_df, 'trains.csv')
    save_to_csv(stations_df, 'stations.csv')
    save_to_csv(schedules_df, 'schedules.csv')
    save_to_csv(routes_df, 'routes.csv')
    save_to_csv(train_stations_df, 'train_stations.csv')
    
    print("\nData processing completed successfully!")
    print(f"Output files are saved in: {os.path.abspath(OUTPUT_DIR)}")

if __name__ == "__main__":
    main()
