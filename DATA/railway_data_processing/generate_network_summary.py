import pandas as pd
import os
import json
from collections import defaultdict

# Set paths
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
REPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reports')
os.makedirs(REPORT_DIR, exist_ok=True)

def load_data():
    """Load and return all data files"""
    print("Loading data...")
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
    
    return data

def analyze_network(data):
    """Analyze the railway network and return a summary"""
    print("\nAnalyzing network...")
    
    summary = {
        'total_stations': len(data['stations']),
        'total_trains': len(data['trains']),
        'total_route_segments': len(data['routes']),
        'stations': {},
        'trains': {}
    }
    
    # Analyze stations
    station_usage = data['routes']['station_code'].value_counts().reset_index()
    station_usage.columns = ['station_code', 'train_count']
    
    # Add station names
    station_usage = station_usage.merge(
        data['stations'][['station_code', 'station_name']],
        on='station_code',
        how='left'
    )
    
    summary['top_stations'] = station_usage.head(20).to_dict('records')
    
    # Analyze trains
    train_stats = data['routes'].groupby('train_number').agg(
        num_stations=('station_code', 'count'),
        first_station=('station_code', 'first'),
        last_station=('station_code', 'last')
    ).reset_index()
    
    # Add train names
    train_stats = train_stats.merge(
        data['trains'][['train_number', 'train_name']],
        on='train_number',
        how='left'
    )
    
    summary['longest_routes'] = train_stats.nlargest(10, 'num_stations').to_dict('records')
    
    # Train types (simplified)
    train_types = data['trains']['train_name'].str.extract(r'([A-Za-z\s]+)')[0].value_counts()
    summary['train_types'] = train_types.head(10).to_dict()
    
    return summary

def generate_report(summary, output_file):
    """Generate a markdown report from the summary"""
    print(f"\nGenerating report: {output_file}")
    
    with open(output_file, 'w') as f:
        f.write("# Indian Railway Network Summary\n\n")
        
        # Overview
        f.write("## Overview\n\n")
        f.write(f"- **Total Stations:** {summary['total_stations']:,}\n")
        f.write(f"- **Total Trains:** {summary['total_trains']:,}\n")
        f.write(f"- **Total Route Segments:** {summary['total_route_segments']:,}\n\n")
        
        # Top Stations
        f.write("## Top 20 Busiest Stations\n\n")
        f.write("| Rank | Station Code | Station Name | Train Count |\n")
        f.write("|------|--------------|--------------|-------------|\n")
        for i, station in enumerate(summary['top_stations'][:20], 1):
            f.write(f"| {i} | {station['station_code']} | {station.get('station_name', 'N/A')} | {station['train_count']:,} |\n")
        f.write("\n")
        
        # Longest Routes
        f.write("## Top 10 Longest Routes (by number of stations)\n\n")
        f.write("| Train Number | Train Name | Stations | Origin | Destination |\n")
        f.write("|--------------|------------|----------|--------|-------------|\n")
        for route in summary['longest_routes']:
            f.write(f"| {route['train_number']} | {route.get('train_name', 'N/A')} | {route['num_stations']} | {route['first_station']} | {route['last_station']} |\n")
        f.write("\n")
        
        # Train Types
        f.write("## Most Common Train Types\n\n")
        f.write("| Train Type | Count |\n")
        f.write("|------------|-------|\n")
        for train_type, count in summary['train_types'].items():
            f.write(f"| {train_type} | {count:,} |\n")
    
    print(f"Report generated: {output_file}")

def main():
    # Load the data
    data = load_data()
    if not data:
        print("Failed to load data. Exiting.")
        return
    
    # Analyze the network
    summary = analyze_network(data)
    
    # Save the summary as JSON
    summary_file = os.path.join(REPORT_DIR, 'network_summary.json')
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)
    print(f"\nSummary saved to: {summary_file}")
    
    # Generate markdown report
    report_file = os.path.join(REPORT_DIR, 'network_summary.md')
    generate_report(summary, report_file)

if __name__ == "__main__":
    main()
