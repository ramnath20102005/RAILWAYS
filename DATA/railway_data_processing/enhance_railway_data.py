import pandas as pd
import os
import json
from tqdm import tqdm

# Set paths
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
ENHANCED_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'enhanced_data')
os.makedirs(ENHANCED_DIR, exist_ok=True)

# Indian Railway Zones and their divisions
RAILWAY_ZONES = {
    'NR': ['DELHI', 'AMBALA', 'FEROZEPUR', 'LUCKNOW', 'MORADABAD'],
    'WR': ['MUMBAI WR', 'RATLAM', 'AHMEDABAD', 'RAJKOT', 'BHOPAL', 'KOTA', 'VADODARA'],
    'SR': ['CHENNAI', 'TIRUCHCHIRAPPALLI', 'MADURAI', 'PALAKKAD', 'SALEM', 'THIRUVANANTHAPURAM'],
    'ER': ['HOWRAH', 'SEALDAH', 'ASANSOL', 'MALDA'],
    'ECR': ['DANAPUR', 'DHANBAD', 'SONPUR', 'SAMASTIPUR'],
    'ECoR': ['KHURDA ROAD', 'SAMBALPUR', 'WALTAR'],
    'NCR': ['ALLAHABAD', 'JHANSI', 'AGRA'],
    'NFR': ['ALIPURDUAR', 'KATIHAR', 'LUMDING', 'RANGIYA', 'TINSUKIA'],
    'NER': ['LUCKNOW', 'VARANASI', 'IZZATNAGAR', 'MORADABAD'],
    'NWR': ['JAIPUR', 'AJMER', 'BIKANER', 'JODHPUR'],
    'SECR': ['BILASPUR', 'NAGPUR', 'RAIPUR'],
    'SCR': ['HYDERABAD', 'VIJAYAWADA', 'GUNTAKAL', 'GUNTUR', 'NAGPUR'],
    'SER': ['CHAKRADHARPUR', 'KHARAGPUR', 'RANCHI'],
    'SWR': ['BANGALORE', 'MYSORE', 'HUBLI'],
    'WCR': ['JABALPUR', 'BHOPAL', 'KOTA']
}

# Train priority levels (1 is highest)
TRAIN_PRIORITY = {
    'RAJDHANI': 1,
    'SHATABDI': 1,
    'DURONTO': 1,
    'VANDE BHARAT': 1,
    'GARIB RATH': 2,
    'SAMPARK KRANTI': 2,
    'YUVA': 2,
    'JANSHATABDI': 3,
    'INTERCITY': 3,
    'SUPERFAST': 4,
    'EXPRESS': 5,
    'PASSENGER': 6,
    'MEMU': 7,
    'DEMU': 7,
    'LOCAL': 8
}

def load_data():
    """Load all processed data files"""
    print("Loading data...")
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

def enhance_station_data(stations_df):
    """Enhance station data with zone and division information"""
    print("\nEnhancing station data with zone and division information...")
    
    # Add zone and division columns
    stations_df['zone'] = None
    stations_df['division'] = None
    
    # Try to determine zone from station name patterns
    for zone, divisions in RAILWAY_ZONES.items():
        for division in divisions:
            mask = stations_df['station_name'].str.contains(division, case=False, na=False)
            stations_df.loc[mask, 'zone'] = zone
            stations_df.loc[mask, 'division'] = division.upper()
    
    # For stations where zone couldn't be determined, use the most common zone in the area
    # This is a simplified approach - in practice, you'd want to use more sophisticated geocoding
    
    print(f"Zones assigned to {stations_df['zone'].notna().sum()} out of {len(stations_df)} stations")
    return stations_df

def enhance_train_data(trains_df):
    """Enhance train data with priority information"""
    print("\nEnhancing train data with priority information...")
    
    # Add priority column
    trains_df['priority'] = 5  # Default priority
    trains_df['train_type'] = 'EXPRESS'  # Default type
    
    # Determine priority based on train name
    for pattern, priority in TRAIN_PRIORITY.items():
        mask = trains_df['train_name'].str.contains(pattern, case=False, na=False)
        trains_df.loc[mask, 'train_type'] = pattern
        trains_df.loc[mask, 'priority'] = priority
    
    print("Train types distribution:")
    print(trains_df['train_type'].value_counts())
    
    return trains_df

def identify_crossing_stations(routes_df, stations_df, trains_df):
    """Identify potential crossing stations for trains"""
    print("\nIdentifying crossing stations...")
    
    # Get all stations with their zone/division info
    station_info = stations_df[['station_code', 'station_name', 'zone', 'division']].copy()
    
    # Merge with routes to get train info at each station
    routes_with_info = pd.merge(routes_df, station_info, on='station_code', how='left')
    routes_with_info = pd.merge(routes_with_info, 
                              trains_df[['train_number', 'train_name', 'priority']], 
                              on='train_number', how='left')
    
    # Identify potential crossing points (stations where multiple trains stop)
    crossing_stations = routes_with_info.groupby('station_code').agg({
        'train_number': 'count',
        'zone': 'first',
        'division': 'first',
        'station_name': 'first'
    }).sort_values('train_number', ascending=False).reset_index()
    
    # Rename columns for clarity
    crossing_stations = crossing_stations.rename(columns={'train_number': 'train_count'})
    
    print("\nTop 10 busiest crossing stations:")
    print(crossing_stations.head(10))
    
    return crossing_stations, routes_with_info

def add_operational_rules():
    """Define basic operational rules for the railway system"""
    print("\nAdding operational rules...")
    
    # Basic operational parameters
    rules = {
        'minimum_headway': 3,  # minutes
        'platform_occupancy_time': {
            'RAJDHANI': 5,    # minutes
            'SHATABDI': 5,
            'EXPRESS': 5,
            'PASSENGER': 3,
            'DEFAULT': 4
        },
        'crossing_rules': {
            'priority_order': [1, 2, 3, 4, 5, 6, 7, 8],  # Lower number = higher priority
            'crossing_station_min_distance': 50,  # km
            'max_wait_time': 30  # minutes
        },
        'overtaking_rules': {
            'min_speed_difference': 20,  # km/h
            'min_distance_between_stations': 10  # km
        }
    }
    
    return rules

def save_enhanced_data(data, rules):
    """Save all enhanced data to CSV files"""
    print("\nSaving enhanced data...")
    
    # Save enhanced data
    for name, df in data.items():
        if isinstance(df, pd.DataFrame):
            path = os.path.join(ENHANCED_DIR, f"enhanced_{name}.csv")
            df.to_csv(path, index=False)
            print(f"Saved {len(df)} records to {path}")
    
    # Save operational rules
    rules_path = os.path.join(ENHANCED_DIR, 'operational_rules.json')
    with open(rules_path, 'w') as f:
        json.dump(rules, f, indent=2)
    print(f"Saved operational rules to {rules_path}")

def main():
    # Load the base data
    data = load_data()
    
    if not data:
        print("No data loaded. Please run process_railway_data.py first.")
        return
    
    # Enhance the data
    data['stations'] = enhance_station_data(data['stations'])
    data['trains'] = enhance_train_data(data['trains'])
    
    # Identify crossing stations and enhance route information
    crossing_stations, enhanced_routes = identify_crossing_stations(
        data['routes'], data['stations'], data['trains']
    )
    data['crossing_stations'] = crossing_stations
    data['enhanced_routes'] = enhanced_routes
    
    # Add operational rules
    rules = add_operational_rules()
    
    # Save all enhanced data
    save_enhanced_data(data, rules)
    
    print("\nData enhancement complete!")

if __name__ == "__main__":
    main()
