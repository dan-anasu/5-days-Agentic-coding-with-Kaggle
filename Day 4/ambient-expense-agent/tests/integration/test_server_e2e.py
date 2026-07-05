# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import json
import logging
import os
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from typing import Any

import pytest
import requests
from dotenv import load_dotenv
from requests.exceptions import RequestException

load_dotenv()
has_api_key = os.environ.get("GEMINI_API_KEY") is not None or os.environ.get("GOOGLE_API_KEY") is not None

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_URL = "http://127.0.0.1:8000"
HEADERS = {"Content-Type": "application/json"}


def log_output(pipe: Any, log_func: Any) -> None:
    """Log the output from the given pipe."""
    for line in iter(pipe.readline, ""):
        log_func(line.strip())


def start_server() -> subprocess.Popen[str]:
    """Start the FastAPI server using subprocess and log its output."""
    command = [
        sys.executable,
        "-m",
        "uvicorn",
        "expense_agent.fast_api_app:app",
        "--host",
        "0.0.0.0",
        "--port",
        "8000",
    ]
    env = os.environ.copy()
    env["INTEGRATION_TEST"] = "TRUE"
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        env=env,
    )

    # Start threads to log stdout and stderr in real-time
    threading.Thread(
        target=log_output, args=(process.stdout, logger.info), daemon=True
    ).start()
    threading.Thread(
        target=log_output, args=(process.stderr, logger.error), daemon=True
    ).start()

    return process


def wait_for_server(timeout: int = 30, interval: int = 1) -> bool:
    """Wait for the server to be ready."""
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            response = requests.get(f"{BASE_URL}/health", timeout=5)
            if response.status_code == 200:
                logger.info("Server is ready")
                return True
        except RequestException:
            pass
        time.sleep(interval)
    logger.error(f"Server did not become ready within {timeout} seconds")
    return False


@pytest.fixture(scope="session")
def server_fixture(request: Any) -> Iterator[subprocess.Popen[str]]:
    """Pytest fixture to start and stop the server for testing."""
    logger.info("Starting server process")
    server_process = start_server()
    if not wait_for_server():
        pytest.fail("Server failed to start")
    logger.info("Server process started")

    def stop_server() -> None:
        logger.info("Stopping server process")
        server_process.terminate()
        server_process.wait()
        logger.info("Server process stopped")

    request.addfinalizer(stop_server)
    yield server_process


def test_health_check(server_fixture: subprocess.Popen[str]) -> None:
    """Test that the health endpoint returns status healthy."""
    response = requests.get(f"{BASE_URL}/health", timeout=10)
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_pubsub_webhook_auto_approve(server_fixture: subprocess.Popen[str]) -> None:
    """Test that an expense under the threshold is auto-approved instantly."""
    expense_data = {
        "amount": 45.0,
        "submitter": "bob@company.com",
        "category": "Meals",
        "description": "Lunch with client",
        "date": "2026-06-29"
    }
    
    # Pub/Sub payload structure
    payload = {
        "message": {
            "data": expense_data,
            "messageId": "msg-12345"
        },
        "subscription": "projects/my-gcp-project/subscriptions/test-expense-sub"
    }

    response = requests.post(
        f"{BASE_URL}/",
        headers=HEADERS,
        json=payload,
        timeout=30
    )

    assert response.status_code == 200
    res_data = response.json()
    assert res_data["status"] == "COMPLETED"
    assert res_data["subscription"] == "test-expense-sub"
    assert res_data["session_id"] == "test-expense-sub-msg-12345"
    
    outcome = res_data["outcome"]
    assert outcome["status"] == "Approved"
    assert outcome["reviewed_by_llm"] is False
    assert outcome["decision_source"] == "Auto-approved"
    assert outcome["amount"] == 45.0
    assert outcome["submitter"] == "bob@company.com"


@pytest.mark.skipif(not has_api_key, reason="GEMINI_API_KEY or GOOGLE_API_KEY not set in environment")
def test_pubsub_webhook_hitl_pause(server_fixture: subprocess.Popen[str]) -> None:
    """Test that an expense >= threshold is routed to LLM and pauses for human decision."""
    expense_data = {
        "amount": 150.0,
        "submitter": "alice@company.com",
        "category": "Software",
        "description": "IDE License",
        "date": "2026-06-29"
    }
    
    payload = {
        "message": {
            "data": expense_data,
            "messageId": "msg-67890"
        },
        "subscription": "projects/my-gcp-project/subscriptions/test-expense-sub"
    }

    response = requests.post(
        f"{BASE_URL}/",
        headers=HEADERS,
        json=payload,
        timeout=30
    )

    assert response.status_code == 200
    res_data = response.json()
    assert res_data["status"] == "PAUSED"
    assert res_data["subscription"] == "test-expense-sub"
    assert res_data["session_id"] == "test-expense-sub-msg-67890"
    assert "Human Approval Required" in res_data["message"]
