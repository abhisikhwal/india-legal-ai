import requests

# URL of your local API
url = "http://127.0.0.1:8000/query"

# What you want to ask
payload = {"question": "punishment for rape"}

# Send a POST request
response = requests.post(url, json=payload)

# Print what you get back
print("Status Code:", response.status_code)
print("Response JSON:")
print(response.json())
