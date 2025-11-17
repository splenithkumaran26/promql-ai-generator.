import requests
import json
import pandas as pd
import time
import os  # For potential env-based config

# Constants
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:9090")  # Allow override
DEFAULT_QUERY = "up"
TIMEOUT_SECONDS = 10

def process_prometheus_data(data: dict) -> pd.DataFrame:
    """
    Parses Prometheus JSON response into a Pandas DataFrame.

    Assumes 'vector' resultType for instant queries.

    Args:
        data (dict): JSON response from Prometheus.

    Returns:
        pd.DataFrame: Processed data.
    """
    if data.get('status') != 'success':
        print(f"Query failed: {data.get('error', 'Unknown error')}")
        return pd.DataFrame()
    
    result_data = data.get('data', {}).get('result', [])
    if not result_data:
        print("No data in response.")
        return pd.DataFrame()
    
    rows = []
    for result in result_data:
        metric_labels = result.get('metric', {})
        value_data = result.get('value')
        
        if not value_data or len(value_data) != 2:
            continue
        
        timestamp, value = value_data
        try:
            row = {
                'timestamp': pd.to_datetime(timestamp, unit='s'),
                'value': float(value),
                **metric_labels
            }
            rows.append(row)
        except (ValueError, TypeError) as e:
            print(f"Error processing point: {e}")
    
    return pd.DataFrame(rows)

def main():
    """Main function to fetch and process data."""
    query = DEFAULT_QUERY  # Can be parameterized later
    
    try:
        response = requests.get(f"{PROMETHEUS_URL}/api/v1/query", params={'query': query}, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        
        raw_data = response.json()
        print("--- Data Processing ---")
        
        df = process_prometheus_data(raw_data)
        
        if df.empty:
            print("❌ No data processed.")
        else:
            print("✅ DataFrame created:")
            print(df.head())
            print(f"\nColumns: {list(df.columns)}")
            print(f"Shape: {df.shape}")
    
    except requests.RequestException as e:
        print(f"❌ Request failed: {e}")
        print("Ensure Prometheus is running.")

if __name__ == "__main__":
    main()