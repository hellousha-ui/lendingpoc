import requests

payload = {
    "income": "50000",
    "credit_score": "720",
    "loan_amount": "150000",
    "property_value": "300000"
}

response = requests.post("http://127.0.0.1:5000/api/eligibility-score", json=payload)

print("Response:", response.json())
