import requests

def check_lims_connection():
    try:
        response = requests.get("http://127.0.0.1:8000/docs", timeout=1)
        return response.status_code == 200
    except Exception:
        return False

def send_test_selection(test_name):
    url = "http://127.0.0.1:8000/api/select_test"
    payload = {"name": test_name}
    try:
        response = requests.post(url, json=payload, timeout=2)
        return response.status_code == 200
    except Exception:
        return False

def send_to_lims(data):
    url = "http://127.0.0.1:8000/api/voice"
    payload = {
        "component": data['name'],
        "instruments": data.get('instrument', ''),
        "value": str(data['value'])
    }
    try:
        response = requests.post(url, json=payload, timeout=3)
        result = response.json()
        if response.status_code == 200 and result.get("status") == "ok":
            return True
        else:
            return False
    except Exception:
        return False

def check_component_exists(component_name):
    url = "http://127.0.0.1:8000/api/check_component"
    payload = {"name": component_name}
    try:
        response = requests.post(url, json=payload, timeout=2)
        if response.status_code == 200:
            return response.json().get("exists", False)
        return False
    except Exception:
        return False