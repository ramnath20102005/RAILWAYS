# Railway Data Processing - Data Dictionary

This document describes the structure, relationships, and usage of all data files in the project.

## Table of Contents
1. [Core Data Files](#core-data-files)
2. [Enhanced Data](#enhanced-data)
3. [Analysis Results](#analysis-results)
4. [Salem Division Data](#salem-division-data)
5. [Data Relationships](#data-relationships)
6. [Usage Examples](#usage-examples)

## Core Data Files

### 1. `output/trains.csv`
**Description**: Master list of all trains in the Indian Railways network.
**Source**: Processed from `Indian-Railways-Data/trains_dict.json`
**Columns**:
- `train_number`: Unique identifier (string)
- `train_name`: Name of the train (string)
- `origin_station_code`: Starting station (string)
- `destination_station_code`: Ending station (string)
- `distance_km`: Total distance (float)
- `runs_monday` to `runs_sunday`: Boolean flags for days of operation

### 2. `output/stations.csv`
**Description**: Comprehensive list of all railway stations.
**Source**: Processed from multiple sources including OSM data
**Columns**:
- `station_code`: Unique 3-4 letter code (string)
- `station_name`: Full name (string)
- `lat`: Latitude (float)
- `lon`: Longitude (float)
- `zone`: Railway zone (string, optional)
- `state`: State location (string, optional)

### 3. `output/routes.csv`
**Description**: Defines the sequence of stations for each train's route.
**Source**: Processed from train route data
**Columns**:
- `train_number`: Reference to trains.train_number
- `station_code`: Reference to stations.station_code
- `sequence_number`: Order in route (1 = first station)

### 4. `output/schedules.csv`
**Description**: Detailed schedule information for all trains.
**Source**: Processed from `Indian-Railways-Data/schedules_dict.json`
**Columns**:
- `train_number`: Reference to trains.train_number
- `station_code`: Reference to stations.station_code
- `arrival_time`: Scheduled arrival (HH:MM)
- `departure_time`: Scheduled departure (HH:MM)
- `halt_time`: Stop duration in minutes
- `day_count`: Day of journey
- `distance`: Distance from origin (km)
- `sequence_number`: Order in route

### 5. `output/train_stations.csv`
**Description**: Junction table mapping trains to all stations they pass through.
**Source**: Derived from schedules and routes data
**Columns**:
- `station_code`: Reference to stations.station_code
- `train_number`: Reference to trains.train_number

## Enhanced Data

### 1. `enhanced_data/enhanced_stations.csv`
**Purpose**: Enriched station data with additional attributes
**Source**: Enhanced from `output/stations.csv`
**Additional Columns**:
- Platform counts
- Facilities information
- Operational status

### 2. `enhanced_data/enhanced_trains.csv`
**Purpose**: Enhanced train information with service details
**Source**: Enhanced from `output/trains.csv`
**Additional Columns**:
- Service type (Express, Superfast, etc.)
- Coach composition
- Catering information

### 3. `enhanced_data/enhanced_routes.csv`
**Purpose**: Processed route data with additional metrics
**Source**: Enhanced from `output/routes.csv`
**Additional Columns**:
- Segment distances
- Average speeds
- Track type

### 4. `enhanced_data/enhanced_schedules.csv`
**Purpose**: Enhanced schedule information
**Source**: Enhanced from `output/schedules.csv`
**Additional Columns**:
- Running days pattern
- Historical punctuality data
- Connection information

## Analysis Results

### 1. `analysis_results/train_statistics.csv`
**Purpose**: Summary statistics for all trains
**Columns**:
- `train_number`, `train_name`: Identification
- `train_type`: Service classification
- `num_stops`: Total stops on route

### 2. `analysis_results/station_connectivity.csv`
**Purpose**: Connectivity metrics for stations
**Columns**:
- `station_code`, `station_name`: Identification
- `train_count`: Number of trains
- `connectivity_score`: Relative importance

### 3. `analysis_results/key_stations.csv`
**Purpose**: Identifies critical stations in the network
**Columns**:
- `total_routes`: Total train routes
- `outgoing_routes`, `incoming_routes`: Directional metrics
- `station_code`, `station_name`: Identification

### 4. `analysis_results/train_route_stats.csv`
**Purpose**: Statistical analysis of train routes
**Columns**:
- Route length statistics
- Average speed calculations
- Stop frequency analysis

## Salem Division Data

### 1. `salem_division/salem_stations.csv`
**Purpose**: Stations within Salem Division
**Source**: Filtered from `output/stations.csv`
**Columns**:
- `code`: Station code
- `name`: Station name
- `lat`, `lon`: Coordinates
- `osm_id`: OpenStreetMap reference

### 2. `salem_division/salem_schedule_enhanced.csv`
**Purpose**: Enhanced schedules for Salem Division
**Source**: Processed from `output/schedules.csv`
**Columns**:
- `train_number`, `train_name`: Train details
- `station_code`, `station_name`: Station details
- `arrival_time`, `departure_time`: Schedule
- `serial_number`: Stop sequence

## Data Relationships

```mermaid
graph TD
    %% Core Data
    A[trains.csv] -->|train_number| C[routes.csv]
    A -->|train_number| D[train_stations.csv]
    A -->|train_number| E[schedules.csv]
    B[stations.csv] -->|station_code| C
    B -->|station_code| D
    B -->|station_code| E
    
    %% Enhanced Data
    E -->|processed| F[enhanced_schedules.csv]
    C -->|processed| G[enhanced_routes.csv]
    A -->|processed| H[enhanced_trains.csv]
    B -->|processed| I[enhanced_stations.csv]
    
    %% Analysis
    F -->|analyzed| J[train_statistics.csv]
    G -->|analyzed| K[station_connectivity.csv]
    I -->|analyzed| L[key_stations.csv]
    
    %% Salem Division
    B -->|filtered| M[salem_stations.csv]
    F -->|filtered| N[salem_schedule_enhanced.csv]
```

## Usage Examples

### 1. Finding Trains Between Stations
```sql
SELECT t.train_number, t.train_name
FROM trains t
JOIN routes r1 ON t.train_number = r1.train_number
JOIN routes r2 ON t.train_number = r2.train_number
WHERE r1.station_code = 'CBE'  -- Coimbatore
  AND r2.station_code = 'MAS'  -- Chennai
  AND r1.sequence_number < r2.sequence_number;
```

### 2. Identifying Busy Stations
```sql
SELECT s.station_name, s.station_code, COUNT(ts.train_number) as train_count
FROM stations s
JOIN train_stations ts ON s.station_code = ts.station_code
GROUP BY s.station_name, s.station_code
ORDER BY train_count DESC
LIMIT 10;
```

### 3. Analyzing Route Statistics
```python
import pandas as pd

# Load route data
routes = pd.read_csv('enhanced_data/enhanced_routes.csv')

# Calculate average segment length
segment_stats = routes.groupby('train_number')['segment_distance_km'].agg(['mean', 'min', 'max'])
print("Average segment length by train:")
print(segment_stats.sort_values('mean', ascending=False).head())
```

## Data Processing Flow

1. **Raw Data Ingestion**:
   - Load JSON data from source files
   - Parse and validate data
   
2. **Core Data Generation**:
   - Create normalized tables (stations, trains, routes)
   - Establish relationships between entities
   
3. **Data Enhancement**:
   - Add derived fields
   - Calculate metrics
   - Enrich with external data sources
   
4. **Analysis**:
   - Generate statistics
   - Identify patterns
   - Create visualizations

## Version Information

- **Last Updated**: 2025-09-16
- **Data Source Version**: Indian Railways Data (2023)
- **Processing Scripts Version**: 2.1.0

## Notes

- All coordinates use WGS84 (EPSG:4326) coordinate system
- Times are in 24-hour format (HH:MM)
- Missing values are represented as NULL or empty strings
- Station codes are always in uppercase
- Train numbers are unique identifiers for each service

### 4. `output/train_stations.csv`
**Description**: Junction table mapping trains to all stations they pass through.
**Source**: Derived from schedules and routes data
**Columns**:
- `station_code`: Reference to stations.station_code
- `train_number`: Reference to trains.train_number

### 5. `output/schedules.csv`
**Description**: Contains schedule information for all trains.
**Source**: Processed from `Indian-Railways-Data/schedules_dict.json`
**Columns**:
- `train_number`: Reference to trains.train_number
- `station_code`: Reference to stations.station_code
- `arrival_time`: Scheduled arrival time (HH:MM)
- `departure_time`: Scheduled departure time (HH:MM)
- `halt_time`: Duration of halt in minutes
- `day_count`: Day of journey when this station is reached
- `distance`: Distance from origin in kilometers
- `sequence_number`: Order of station in the train's route

## Salem Division Specific Files

### 6. `salem_division/salem_stations.csv`
**Description**: Contains information about stations in Salem Division.
**Source**: Filtered from `output/stations.csv` using Salem Division topology
**Columns**:
- `code`: Station code (matches station_code in stations.csv)
- `name`: Station name
- `lat`: Latitude
- `lon`: Longitude
- `osm_id`: OpenStreetMap ID for reference

### 7. `salem_division/salem_schedule_enhanced.csv`
**Description**: Filtered schedules for trains passing through Salem Division.
**Source**: Processed from `output/schedules.csv`
**Columns**:
- `train_number`: Reference to trains.train_number
- `train_name`: Name of the train
- `station_code`: Reference to salem_stations.code
- `station_name`: Name of the station
- `arrival_time`: Scheduled arrival time
- `departure_time`: Scheduled departure time
- `serial_number`: Order of station in the train's route

## Data Relationships

```mermaid
graph TD
    A[trains.csv] -->|train_number| C[routes.csv]
    A -->|train_number| D[train_stations.csv]
    A -->|train_number| E[schedules.csv]
    B[stations.csv] -->|station_code| C
    B -->|station_code| D
    B -->|station_code| E
    B -->|station_code| F[salem_stations.csv]
    E -->|train_number, station_code| G[salem_schedule_enhanced.csv]
    F -->|code| G
```

## Data Processing Flow

1. Raw JSON data is processed into structured CSVs in the `output/` directory
2. Core relationships are established in `routes.csv` and `train_stations.csv`
3. Salem Division specific data is extracted and enhanced in the `salem_division/` directory
4. Visualization files are generated from the processed data

## Notes

- All coordinates use WGS84 (EPSG:4326) coordinate system
- Times are in 24-hour format (HH:MM)
- Missing values are represented as empty strings or NULL values
- `train_stations.csv` serves as a junction table for many-to-many relationships between trains and stations
- `routes.csv` maintains the exact sequence of stations for each train's route

## Version Information

- **Last Updated**: 2025-09-16
- **Data Source Version**: Indian Railways Data (2023)
