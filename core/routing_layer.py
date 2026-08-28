import os
import requests
import streamlit as st
from typing import Generator

class ConnectionManager:
    def __init__(self):
        self.uvicorn_endpoint = os.getenv("UVICORN_HOST", "http://host.docker.internal:5050/stream_inference")
        self.ollama_endpoint = os.getenv("OLLAMA_HOST", "http://host.docker.internal:11434/api/generate")
        self.default_model = os.getenv("OLLAMA_MODEL", "dolphin-llama3:latest")
        self.connect_timeout = 3.0
        self.read_timeout = 1200.0

    def _test_endpoint(self, url: str, is_ollama: bool = False) -> bool:
        try:
            test_url = "http://host.docker.internal:11434/api/tags" if is_ollama else url
            return requests.get(test_url, timeout=self.connect_timeout).status_code == 200
        except: return False

    def request_intelligence(self, prompt: str) -> Generator[str, None, None]:
        if self._test_endpoint(self.uvicorn_endpoint):
            with requests.post(self.uvicorn_endpoint, json={"prompt": prompt}, stream=True) as response:
                for line in response.iter_lines():
                    if line: yield line.decode('utf-8').replace("data: ", "")
                return
        
        # Fallback
        if self._test_endpoint(self.ollama_endpoint, True):
            resp = requests.post(self.ollama_endpoint, json={"model": self.default_model, "prompt": prompt, "stream": False})
            yield resp.json().get("response", "Error")
