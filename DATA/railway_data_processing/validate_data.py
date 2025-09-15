import pandas as pd
import os
from datetime import datetime
import json

# Set paths
ENHANCED_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'enhanced_data')
REPORTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reports')
os.makedirs(REPORTS_DIR, exist_ok=True)

def load_enhanced_data():
    """Load all enhanced data files"""
    print("Loading enhanced data...")
    data = {}
    
    files = [
        'enhanced_trains.csv',
        'enhanced_stations.csv',
        'schedules.csv',  # Using original schedules as base
        'enhanced_routes.csv',
        'crossing_stations.csv'
    ]
    
    for file in files:
        try:
            path = os.path.join(ENHANCED_DIR, file)
            if os.path.exists(path):
                key = file.replace('enhanced_', '').replace('.csv', '')
                data[key] = pd.read_csv(path)
                print(f"Loaded {len(data[key])} records from {file}")
            else:
                print(f"Warning: {file} not found")
        except Exception as e:
            print(f"Error loading {file}: {str(e)}")
    
    # Load operational rules
    rules_path = os.path.join(ENHANCED_DIR, 'operational_rules.json')
    if os.path.exists(rules_path):
        with open(rules_path, 'r') as f:
            data['rules'] = json.load(f)
    
    return data

def validate_data_quality(data):
    """Run data quality validations"""
    print("\nRunning data quality validations...")
    
    results = {
        'checks': [],
        'issues': []
    }
    
    def add_check(name, status, message):
        results['checks'].append({
            'check': name,
            'status': status,
            'message': message,
            'timestamp': datetime.now().isoformat()
        })
        if status == 'FAIL':
            results['issues'].append(f"{name}: {message}")
    
    # 1. Check for missing values in critical fields
    if 'trains' in data:
        for field in ['train_number', 'train_name', 'priority']:
            missing = data['trains'][field].isna().sum()
            add_check(
                f"Trains - Missing {field}",
                'PASS' if missing == 0 else 'FAIL',
                f"{missing} records with missing {field}"
            )
    
    if 'stations' in data:
        for field in ['station_code', 'station_name']:
            missing = data['stations'][field].isna().sum()
            add_check(
                f"Stations - Missing {field}",
                'PASS' if missing == 0 else 'WARNING',
                f"{missing} records with missing {field}"
            )
    
    # 2. Validate train priorities
    if 'trains' in data:
        invalid_priorities = data['trains'][~data['trains']['priority'].between(1, 8)].shape[0]
        add_check(
            "Train Priorities",
            'PASS' if invalid_priorities == 0 else 'FAIL',
            f"{invalid_priorities} trains with invalid priority values"
        )
    
    # 3. Check route consistency
    if 'routes' in data and 'trains' in data:
        # Check if all trains in routes exist in trains data
        missing_trains = set(data['routes']['train_number']) - set(data['trains']['train_number'])
        add_check(
            "Route-Train Consistency",
            'PASS' if len(missing_trains) == 0 else 'FAIL',
            f"Routes reference {len(missing_trains)} non-existent trains"
        )
    
    # 4. Validate crossing stations
    if 'crossing_stations' in data:
        high_traffic = data['crossing_stations'][data['crossing_stations']['train_count'] > 100].shape[0]
        add_check(
            "High Traffic Stations",
            'INFO',
            f"{high_traffic} stations with more than 100 trains"
        )
    
    # 5. Check schedule times
    if 'schedules' in data:
        # Check for invalid times
        invalid_times = data['schedules'][
            (~data['schedules']['arrival_time'].str.match(r'^\d{2}:\d{2}$')) &
            (data['schedules']['arrival_time'] != '--')
        ].shape[0]
        add_check(
            "Schedule Time Format",
            'PASS' if invalid_times == 0 else 'WARNING',
            f"{invalid_times} schedule entries with invalid time format"
        )
    
    return results

def generate_validation_report(validation_results):
    """Generate a validation report"""
    print("\nGenerating validation report...")
    
    # Create a summary
    summary = {
        'total_checks': len(validation_results['checks']),
        'passed': sum(1 for c in validation_results['checks'] if c['status'] == 'PASS'),
        'warnings': sum(1 for c in validation_results['checks'] if c['status'] == 'WARNING'),
        'failed': sum(1 for c in validation_results['checks'] if c['status'] == 'FAIL'),
        'info': sum(1 for c in validation_results['checks'] if c['status'] == 'INFO'),
        'run_timestamp': datetime.now().isoformat()
    }
    
    # Save detailed report
    report = {
        'summary': summary,
        'checks': validation_results['checks'],
        'issues': validation_results['issues']
    }
    
    # Save as JSON
    report_path = os.path.join(REPORTS_DIR, f"validation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    
    # Print summary
    print("\n=== Validation Summary ===")
    print(f"Total checks: {summary['total_checks']}")
    print(f"Passed: {summary['passed']}")
    print(f"Warnings: {summary['warnings']}")
    print(f"Failed: {summary['failed']}")
    print(f"Info: {summary['info']}")
    
    if validation_results['issues']:
        print("\n=== Issues Found ===")
        for i, issue in enumerate(validation_results['issues'], 1):
            print(f"{i}. {issue}")
    
    print(f"\nFull report saved to: {report_path}")
    return report

def suggest_improvements(validation_results):
    """Suggest improvements based on validation results"""
    print("\n=== Suggested Improvements ===")
    
    suggestions = []
    
    # Check for missing zone/division data
    if 'stations' in globals().get('data', {}):
        missing_zone = data['stations']['zone'].isna().sum()
        if missing_zone > 0:
            suggestions.append(f"- Add zone/division information for {missing_zone} stations")
    
    # Check for trains without priority
    if 'trains' in globals().get('data', {}):
        default_priority = (data['trains']['priority'] == 5).sum()
        if default_priority > 0:
            suggestions.append(f"- Review and set explicit priorities for {default_priority} trains currently using default priority")
    
    # Check for potential data inconsistencies
    if any(check['status'] in ['WARNING', 'FAIL'] for check in validation_results['checks']):
        suggestions.append("- Review and fix data quality issues identified in the validation report")
    
    if not suggestions:
        suggestions.append("- Data quality looks good! Consider adding more detailed validations.")
    
    for suggestion in suggestions:
        print(suggestion)
    
    return suggestions

def main():
    # Load the enhanced data
    data = load_enhanced_data()
    
    if not data:
        print("No enhanced data found. Please run enhance_railway_data.py first.")
        return
    
    # Run validations
    validation_results = validate_data_quality(data)
    
    # Generate and save report
    generate_validation_report(validation_results)
    
    # Suggest improvements
    suggest_improvements(validation_results)

if __name__ == "__main__":
    main()
