# Indian Railways Data Processing

This project processes raw Indian Railways data from multiple sources into structured formats for analysis and modeling, with a special focus on the Salem Division.

## Data Sources

The script processes data from the following files:

1. `Indian-Railways-Data/trains_dict.json` - Information about trains, routes, and schedules
2. `Indian-Railways-Data/schedules_dict.json` - Detailed schedules for each train
3. `Indian-Railways-Data/stations_dict.json` - Information about stations and the trains that stop at them
4. `0c0587f3ae31277411960f70128d682f/india_railway_stations.geojson` - Geographical data for stations
5. `0c0587f3ae31277411960f70128d682f/railway_network.geojson` - Railway network layout
6. `list-of-stations/indian-railway-dataset/list_of_stations.json` - Additional station information

## Output Files

The script generates the following structured CSV files in the `output` directory:

1. `trains.csv` - Information about each train
2. `stations.csv` - Information about each station
3. `schedules.csv` - Schedule information for each train at each station
4. `routes.csv` - Route information showing the sequence of stations for each train
5. `train_stations.csv` - Mapping between trains and the stations they pass through

## Setup and Usage

1. Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the processing script:
   ```bash
   python process_railway_data.py
   ```

3. The processed CSV files will be saved in the `output` directory.

## Salem Division Analysis

In addition to the national railway data, this project includes specialized analysis of the Salem Division, including:

- Network topology visualization
- Station connectivity analysis
- Route optimization
- Operational constraints modeling

### Key Files

- `salem_division/`: Contains all Salem Division specific files
  - `salem_network_viz.html`: Interactive network visualization
  - `network_analysis.json`: Detailed network metrics
  - `simplified_network.json`: Simplified network for visualization
  - `salem_analysis.json`: Raw analysis results

### Reports

- `reports/salem_division_analysis.md`: Comprehensive report of the analysis

## Data Schema

### trains.csv
- `train_number`: Unique identifier for the train (string)
- `train_name`: Name of the train (string)
- `origin_station_code`: Code of the origin station (string)
- `destination_station_code`: Code of the destination station (string)
- `pair_train_number`: Train number of the return journey (string)
- `duration`: Total journey duration (string, HH:MM format)
- `distance_km`: Total distance in kilometers (float)
- `runs_monday` to `runs_sunday`: Boolean indicating if the train runs on that day
- `number_of_stations`: Total number of stations on the route (int)

### stations.csv
- `station_code`: Unique code for the station (string, primary key)
- `station_name`: Name of the station (string)
- `zone`: Railway zone the station belongs to (string)
- `state`: State where the station is located (string)
- `latitude`: Geographic latitude (float)
- `longitude`: Geographic longitude (float)
- `number_of_trains`: Number of trains that pass through this station (int)
- `source`: Source of the station data (string)

### schedules.csv
- `train_number`: Train identifier (string, foreign key to trains.csv)
- `station_code`: Station identifier (string, foreign key to stations.csv)
- `serial_number`: Sequence number of the station in the train's route (int)
- `station_name`: Name of the station (string)
- `route_number`: Route identifier (int)
- `arrival_time`: Scheduled arrival time (string, HH:MM or '--' if not applicable)
- `departure_time`: Scheduled departure time (string, HH:MM or '--' if not applicable)
- `halt_time_minutes`: Duration of halt in minutes (int, null if not applicable)
- `distance_from_origin`: Distance from origin station in kilometers (float)
- `day_of_journey`: Day of the journey when the train reaches this station (int, 1=first day)
- `source`: Source of the schedule data (string)

### routes.csv
- `train_number`: Train identifier (string, foreign key to trains.csv)
- `station_code`: Station identifier (string, foreign key to stations.csv)
- `sequence_number`: Position of the station in the train's route (int)

### train_stations.csv
- `station_code`: Station identifier (string, foreign key to stations.csv)
- `train_number`: Train identifier (string, foreign key to trains.csv)

## Next Steps

1. **Data Analysis**: Use the structured data to analyze train schedules, station traffic, and route patterns.
2. **Delay Prediction**: Build machine learning models to predict train delays using historical schedule data.
3. **Visualization**: Create interactive maps and visualizations of the railway network.
4. **Optimization**: Develop optimization models for train scheduling and resource allocation.

## License

This project is open source and available under the [MIT License](LICENSE).
