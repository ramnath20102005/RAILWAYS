import os
import pandas as pd
import numpy as np
import json
from ortools.sat.python import cp_model
from datetime import datetime, timedelta

class TrainScheduler:
    def __init__(self, data_dir='or_model_data'):
        """Initialize the train scheduler with data from the specified directory"""
        self.data_dir = data_dir
        self.model = cp_model.CpModel()
        self.solver = cp_model.CpSolver()
        
        # Data structures to hold model variables
        self.train_vars = {}  # Decision variables
        self.station_occupancy = defaultdict(list)  # Track station usage
        
        # Model parameters
        self.time_horizon = 24 * 60  # 24 hours in minutes
        self.min_headway = 3  # Minimum time between trains at a station (minutes)
        self.default_dwell_time = 2  # Default dwell time at stations (minutes)
        
        # Load data
        self.load_data()
    
    def load_data(self):
        """Load the prepared data for the OR model"""
        print("Loading data for OR model...")
        
        # Load train data
        self.trains = pd.read_csv(os.path.join(self.data_dir, 'or_trains.csv'))
        
        # Load station data
        self.stations = pd.read_csv(os.path.join(self.data_dir, 'or_stations.csv'))
        
        # Load train routes
        with open(os.path.join(self.data_dir, 'or_train_routes.json'), 'r') as f:
            self.train_routes = json.load(f)
        
        # Load conflict points
        with open(os.path.join(self.data_dir, 'or_conflict_points.json'), 'r') as f:
            self.conflict_points = json.load(f)
        
        # Convert train_numbers to strings for consistency
        self.train_routes = {str(k): v for k, v in self.train_routes.items()}
        
        print(f"Loaded data for {len(self.trains)} trains and {len(self.stations)} stations")
    
    def create_model_variables(self):
        """Create decision variables for the model"""
        print("Creating model variables...")
        
        # For each train, create arrival and departure time variables for each station in its route
        for _, train in self.trains.iterrows():
            train_num = str(train['train_number'])
            self.train_vars[train_num] = {}
            
            if train_num not in self.train_routes:
                continue
                
            route = self.train_routes[train_num]
            
            # Create variables for each station pair in the route
            for i, (from_station, to_station) in enumerate(route):
                # Arrival time at 'to_station'
                arr_var = self.model.NewIntVar(0, self.time_horizon, 
                                             f"arr_{train_num}_{to_station}")
                
                # Departure time from 'from_station' (same as arrival if first station)
                dep_var = self.model.NewIntVar(0, self.time_horizon,
                                             f"dep_{train_num}_{from_station}")
                
                self.train_vars[train_num][f"arr_{to_station}"] = arr_var
                self.train_vars[train_num][f"dep_{from_station}"] = dep_var
                
                # Track station occupancy for conflict resolution
                self.station_occupancy[from_station].append((train_num, dep_var, 'departure'))
                self.station_occupancy[to_station].append((train_num, arr_var, 'arrival'))
    
    def add_constraints(self):
        """Add constraints to the model"""
        print("Adding constraints...")
        
        # 1. Trip time constraints (time between stations)
        self.add_trip_time_constraints()
        
        # 2. Dwell time constraints (minimum time at station)
        self.add_dwell_time_constraints()
        
        # 3. Headway constraints (minimum time between trains at a station)
        self.add_headway_constraints()
        
        # 4. Priority-based constraints (higher priority trains have precedence)
        self.add_priority_constraints()
        
        # 5. Conflict point constraints (for stations where many trains cross)
        self.add_conflict_point_constraints()
    
    def add_trip_time_constraints(self):
        """Add constraints for travel time between stations"""
        for train_num, route in self.train_routes.items():
            if train_num not in self.train_vars:
                continue
                
            for from_station, to_station in route:
                dep_var = self.train_vars[train_num].get(f"dep_{from_station}")
                arr_var = self.train_vars[train_num].get(f"arr_{to_station}")
                
                if dep_var is None or arr_var is None:
                    continue
                
                # Get distance between stations (simplified - in a real model, use actual distances)
                distance = 50  # km - this should come from your data
                speed = 60  # km/h - average speed
                travel_time = int((distance / speed) * 60)  # in minutes
                
                # Arrival time >= departure time + travel time
                self.model.Add(arr_var >= dep_var + travel_time)
    
    def add_dwell_time_constraints(self):
        """Ensure minimum dwell time at stations"""
        for train_num, route in self.train_routes.items():
            if train_num not in self.train_vars or len(route) < 2:
                continue
                
            for i in range(1, len(route)):
                prev_station = route[i-1][1]  # Arrival station of previous segment
                dep_var = self.train_vars[train_num].get(f"dep_{prev_station}")
                arr_var = self.train_vars[train_num].get(f"arr_{prev_station}")
                
                if dep_var is None or arr_var is None:
                    continue
                
                # Departure time >= arrival time + dwell time
                self.model.Add(dep_var >= arr_var + self.default_dwell_time)
    
    def add_headway_constraints(self):
        """Ensure minimum headway between trains at the same station"""
        for station, events in self.station_occupancy.items():
            for i, (train1, time1, event_type1) in enumerate(events):
                for j, (train2, time2, event_type2) in enumerate(events):
                    if i >= j or train1 == train2:
                        continue
                        
                    # Add headway constraint between time1 and time2
                    # Either time1 + headway <= time2 OR time2 + headway <= time1
                    diff = self.model.NewIntVar(-self.time_horizon, self.time_horizon, 
                                              f"diff_{train1}_{train2}_{station}")
                    self.model.Add(diff == time1 - time2)
                    
                    # Absolute difference >= min_headway
                    abs_diff = self.model.NewIntVar(0, self.time_horizon, 
                                                  f"abs_diff_{train1}_{train2}_{station}")
                    self.model.AddAbsEquality(abs_diff, diff)
                    self.model.Add(abs_diff >= self.min_headway)
    
    def add_priority_constraints(self):
        """Add constraints based on train priorities"""
        # Get train priorities
        train_priorities = {}
        for _, train in self.trains.iterrows():
            train_priorities[str(train['train_number'])] = train['priority']
        
        # For each station, ensure higher priority trains have precedence
        for station, events in self.station_occupancy.items():
            for i, (train1, time1, _) in enumerate(events):
                for j, (train2, time2, _) in enumerate(events):
                    if i >= j or train1 == train2:
                        continue
                        
                    priority1 = train_priorities.get(train1, 5)  # Default priority 5
                    priority2 = train_priorities.get(train2, 5)
                    
                    # If train1 has higher priority, ensure it's not delayed by train2
                    if priority1 < priority2:
                        # Add constraint that train2's time is after train1's time + min_headway
                        self.model.Add(time2 >= time1 + self.min_headway)
    
    def add_conflict_point_constraints(self):
        """Add additional constraints for conflict points"""
        for station in self.conflict_points:
            if station not in self.station_occupancy:
                continue
                
            events = self.station_occupancy[station]
            
            # For conflict points, we might want to add additional constraints
            # For example, limit the number of trains at the station at any time
            
            # This is a simplified example - in a real model, you'd want to model
            # track occupancy, platform availability, etc.
    
    def set_objective(self):
        """Set the objective function"""
        # In this simplified example, we'll minimize the total travel time
        # across all trains, weighted by priority
        
        total_travel_time = 0
        
        for train_num, route in self.train_routes.items():
            if train_num not in self.train_vars or len(route) < 2:
                continue
                
            # Get train priority (lower number = higher priority)
            priority = self.trains[self.trains['train_number'].astype(str) == train_num]['priority'].values
            if len(priority) == 0:
                priority = 5  # Default priority
            else:
                priority = priority[0]
            
            # Weight by priority (higher weight for higher priority trains)
            weight = 10 - min(priority, 9)  # Invert priority (1 becomes 9, 9 becomes 1)
            
            # Get first and last station in route
            first_station = route[0][0]
            last_station = route[-1][1]
            
            dep_var = self.train_vars[train_num].get(f"dep_{first_station}")
            arr_var = self.train_vars[train_num].get(f"arr_{last_station}")
            
            if dep_var is None or arr_var is None:
                continue
            
            # Add to total travel time (weighted by priority)
            travel_time = arr_var - dep_var
            total_travel_time += travel_time * weight
        
        # Set the objective to minimize total weighted travel time
        self.model.Minimize(total_travel_time)
    
    def solve(self, time_limit_seconds=30):
        """Solve the model"""
        print("Solving the model...")
        
        # Set a time limit for the solver
        self.solver.parameters.max_time_in_seconds = time_limit_seconds
        
        # Solve the model
        status = self.solver.Solve(self.model)
        
        # Print solution
        if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
            print(f"Solution found with objective value: {self.solver.ObjectiveValue()}")
            self.print_solution()
            return True
        else:
            print("No solution found")
            return False
    
    def print_solution(self):
        """Print the solution"""
        print("\n=== Solution ===")
        
        # Collect schedule for each train
        schedules = {}
        
        for train_num, vars_dict in self.train_vars.items():
            train_schedule = []
            
            # Get all arrival and departure events for this train
            events = []
            for var_name, var in vars_dict.items():
                if var_name.startswith('arr_'):
                    station = var_name[4:]
                    time = self.solver.Value(var)
                    events.append((time, station, 'arrival'))
                elif var_name.startswith('dep_'):
                    station = var_name[4:]
                    time = self.solver.Value(var)
                    events.append((time, station, 'departure'))
            
            # Sort events by time
            events.sort()
            
            # Add to schedules
            schedules[train_num] = events
        
        # Print schedule for each train
        for train_num, events in sorted(schedules.items(), key=lambda x: x[0]):
            print(f"\nTrain {train_num} Schedule:")
            print("Time  | Station           | Event")
            print("-" * 40)
            for time, station, event in events:
                # Convert minutes to HH:MM format
                hours = time // 60
                minutes = time % 60
                time_str = f"{hours:02d}:{minutes:02d}"
                print(f"{time_str} | {station:17s} | {event}")

def main():
    # Create and run the scheduler
    scheduler = TrainScheduler()
    
    # Build the model
    scheduler.create_model_variables()
    scheduler.add_constraints()
    scheduler.set_objective()
    
    # Solve the model
    scheduler.solve(time_limit_seconds=60)  # 1 minute time limit for demonstration
    
    print("\nScheduling complete!")

if __name__ == "__main__":
    main()
