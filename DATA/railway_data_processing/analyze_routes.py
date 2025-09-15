import pandas as pd
import os

# Set paths
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')

print("=== Railway Route Analysis ===\n")

# 1. Load the data
print("Loading data...")
stations = pd.read_csv(os.path.join(DATA_DIR, 'stations.csv'))
trains = pd.read_csv(os.path.join(DATA_DIR, 'trains.csv'))
routes = pd.read_csv(os.path.join(DATA_DIR, 'routes.csv'))

print(f"\nLoaded {len(stations)} stations, {len(trains)} trains, and {len(routes)} route segments")

# 2. Basic stats
print("\n=== Basic Statistics ===")
print(f"Number of unique stations: {stations['station_code'].nunique()}")
print(f"Number of trains: {trains['train_number'].nunique()}")
print(f"Average stations per train: {routes.groupby('train_number').size().mean():.1f}")

# 3. Analyze train routes
train_stats = routes.groupby('train_number').agg(
    num_stations=('station_code', 'count'),
    first_station=('station_code', 'first'),
    last_station=('station_code', 'last')
).reset_index()

# Merge with train info
train_stats = train_stats.merge(
    trains[['train_number', 'train_name']],
    on='train_number',
    how='left'
)

print("\nTop 10 longest routes (by number of stations):")
print(train_stats.sort_values('num_stations', ascending=False).head(10).to_string(index=False))

# 4. Station connectivity
station_connectivity = routes['station_code'].value_counts().reset_index()
station_connectivity.columns = ['station_code', 'train_count']
station_connectivity = station_connectivity.merge(
    stations[['station_code', 'station_name']],
    on='station_code',
    how='left'
)

print("\nTop 20 busiest stations:")
print(station_connectivity.sort_values('train_count', ascending=False).head(20).to_string(index=False))

# 5. Save analysis results
output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'analysis_results')
os.makedirs(output_dir, exist_ok=True)

train_stats.to_csv(os.path.join(output_dir, 'train_route_stats.csv'), index=False)
station_connectivity.to_csv(os.path.join(output_dir, 'station_connectivity.csv'), index=False)

print(f"\nAnalysis complete! Results saved to: {output_dir}")
