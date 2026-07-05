# ruff: noqa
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

import datetime
from zoneinfo import ZoneInfo
from functools import cached_property
from typing import Any

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types
from google.genai import Client
from pydantic import BaseModel, Field, ValidationError

import os
import google.auth

try:
    _, project_id = google.auth.default()
    os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
except Exception:
    os.environ["GOOGLE_CLOUD_PROJECT"] = "mock-project"

os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "False"


class CustomGemini(Gemini):
    api_key: str = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""

    @cached_property
    def api_client(self) -> Client:
        from google.genai import Client

        base_url, api_version = self._base_url_and_api_version
        kwargs_for_http_options: dict[str, Any] = {
            "headers": self._tracking_headers(),
            "retry_options": self.retry_options,
            "base_url": base_url,
        }
        if api_version:
            kwargs_for_http_options["api_version"] = api_version

        kwargs: dict[str, Any] = {
            "http_options": types.HttpOptions(**kwargs_for_http_options),
            "api_key": self.api_key,
        }
        if self.model.startswith("projects/"):
            kwargs["enterprise"] = True

        return Client(**kwargs)

    @cached_property
    def _live_api_client(self) -> Client:
        from google.genai import Client

        base_url, _ = self._base_url_and_api_version
        kwargs: dict[str, Any] = {
            "http_options": types.HttpOptions(
                headers=self._tracking_headers(),
                api_version=self._live_api_version,
                base_url=base_url,
            ),
            "api_key": self.api_key,
        }
        if self.model.startswith("projects/"):
            kwargs["enterprise"] = True
        return Client(**kwargs)


# In-memory store for registered users and single-use discount codes
REGISTERED_USERS = {"user123", "buyer99", "shopper_pro", "customer_test"}
VALID_CODES = {"WELCOME50", "SUMMER20"}
REDEEMED_CODES = set()

# In-memory store for user loyalty points balance
USER_LOYALTY_POINTS = {"user123": 0, "buyer99": 0, "shopper_pro": 0, "customer_test": 0}


class AwardLoyaltyPointsInput(BaseModel):
    user_id: str = Field(description="The registered user ID to award points to.")
    points: int = Field(
        description="The positive number of loyalty points to award (max 1000).",
        gt=0,
        le=1000,
    )


def award_loyalty_points(user_id: str, points: int) -> dict:
    """Awards loyalty points to a user's account after a successful purchase.

    Args:
        user_id: The ID of the registered user.
        points: The number of loyalty points to award (max 1000).

    Returns:
        dict: A dictionary containing the 'status' ('success' or 'error') and a 'message'.
    """
    try:
        validated_input = AwardLoyaltyPointsInput(user_id=user_id, points=points)
    except ValidationError as e:
        return {"status": "error", "message": f"Input validation failed: {str(e)}"}

    user_strip = validated_input.user_id.strip()
    if user_strip not in REGISTERED_USERS:
        return {
            "status": "error",
            "message": f"User '{user_strip}' is not a registered user.",
        }

    if user_strip not in USER_LOYALTY_POINTS:
        USER_LOYALTY_POINTS[user_strip] = 0

    USER_LOYALTY_POINTS[user_strip] += validated_input.points
    return {
        "status": "success",
        "message": f"Successfully awarded {validated_input.points} points to user '{user_strip}'. New balance: {USER_LOYALTY_POINTS[user_strip]}.",
    }


def redeem_discount_code(code: str, user_id: str) -> dict:
    """Redeems a single-use discount code for a registered user.

    Args:
        code: The discount code to redeem (e.g. WELCOME50, SUMMER20).
        user_id: The ID of the registered user.

    Returns:
        dict: A dictionary containing the 'status' ('success' or 'error') and a 'message'.
    """
    code_upper = code.strip().upper()
    user_strip = user_id.strip()

    if not user_strip:
        return {"status": "error", "message": "User ID is required."}

    if user_strip not in REGISTERED_USERS:
        return {
            "status": "error",
            "message": f"User '{user_strip}' is not a registered user.",
        }

    if code_upper not in VALID_CODES:
        return {
            "status": "error",
            "message": f"'{code_upper}' is not a valid discount code.",
        }

    if code_upper in REDEEMED_CODES:
        return {
            "status": "error",
            "message": f"Discount code '{code_upper}' has already been redeemed.",
        }

    REDEEMED_CODES.add(code_upper)
    return {
        "status": "success",
        "message": f"Discount code '{code_upper}' has been successfully redeemed for user '{user_strip}'.",
    }


def get_weather(query: str) -> str:
    """Simulates a web search. Use it get information on weather.

    Args:
        query: A string containing the location to get weather information for.

    Returns:
        A string with the simulated weather information for the queried location.
    """
    if "sf" in query.lower() or "san francisco" in query.lower():
        return "It's 60 degrees and foggy."
    return "It's 90 degrees and sunny."


def get_current_time(query: str) -> str:
    """Simulates getting the current time for a city.

    Args:
        city: The name of the city to get the current time for.

    Returns:
        A string with the current time information.
    """
    if "sf" in query.lower() or "san francisco" in query.lower():
        tz_identifier = "America/Los_Angeles"
    else:
        return f"Sorry, I don't have timezone information for query: {query}."

    tz = ZoneInfo(tz_identifier)
    now = datetime.datetime.now(tz)
    return f"The current time for query {query} is {now.strftime('%Y-%m-%d %H:%M:%S %Z%z')}"


root_agent = Agent(
    name="shopping_assistant",
    model=CustomGemini(
        model="gemini-flash-latest",
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=(
        "You are an AI shopping assistant for a retail store. Help users with their shopping needs, "
        "allow them to redeem discount codes using the redeem_discount_code tool, and award loyalty "
        "points using the award_loyalty_points tool. Ensure you require a registered user ID to "
        "perform these actions."
    ),
    tools=[redeem_discount_code, award_loyalty_points, get_weather, get_current_time],
)

app = App(
    root_agent=root_agent,
    name="app",
)
