# llama_client.py
import requests

def llama(prompt: str, model="llama3:8b"):
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": model,
            "prompt": prompt,
            "stream": False
        }
    )
    data = response.json()
    return data.get("response", "")
