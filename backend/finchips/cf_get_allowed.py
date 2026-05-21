import requests
import json
from pathlib import Path

API_URL = "https://internal.supremecomponents.com/api/externalgateway.php?route=cf_get_allowed_apis"

def fetch_and_save():
    """Fetch data from the API and save to a JSON file."""
    try:
        print(f"Fetching data from {API_URL}...")
        response = requests.get(API_URL)
        response.raise_for_status()
        
        data = response.json()
        
        # Save to JSON file
        output_file = Path(__file__).parent / "cf_allowed_apis.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Successfully saved data to {output_file}")
        print(f"  Records fetched: {len(data) if isinstance(data, list) else 'N/A'}")
        
        return data
    except requests.exceptions.RequestException as e:
        print(f"✗ Error fetching data: {e}")
        return None
    except json.JSONDecodeError as e:
        print(f"✗ Error parsing JSON: {e}")
        return None
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return None

if __name__ == "__main__":
    fetch_and_save()