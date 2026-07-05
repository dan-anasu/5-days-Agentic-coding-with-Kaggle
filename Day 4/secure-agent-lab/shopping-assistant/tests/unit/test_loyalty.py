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

from app.agent import USER_LOYALTY_POINTS, award_loyalty_points


def test_award_loyalty_points_success() -> None:
    """Verify that points can be successfully awarded to a registered user."""
    # Reset balance for testing consistency
    USER_LOYALTY_POINTS["shopper_pro"] = 0

    result = award_loyalty_points("shopper_pro", 100)
    assert result["status"] == "success"
    assert "Successfully awarded 100 points" in result["message"]
    assert USER_LOYALTY_POINTS["shopper_pro"] == 100


def test_award_loyalty_points_unregistered_user() -> None:
    """Verify that points cannot be awarded to an unregistered user ID."""
    result = award_loyalty_points("unknown_user_999", 100)
    assert result["status"] == "error"
    assert "is not a registered user" in result["message"]


def test_award_loyalty_points_negative_or_zero() -> None:
    """Verify that zero or negative points are rejected by validation."""
    result_zero = award_loyalty_points("shopper_pro", 0)
    assert result_zero["status"] == "error"
    assert "Input validation failed" in result_zero["message"]

    result_negative = award_loyalty_points("shopper_pro", -50)
    assert result_negative["status"] == "error"
    assert "Input validation failed" in result_negative["message"]


def test_award_loyalty_points_excessive() -> None:
    """Verify that points exceeding the 1000 limit are rejected."""
    result = award_loyalty_points("shopper_pro", 1500)
    assert result["status"] == "error"
    assert "Input validation failed" in result["message"]


def test_award_loyalty_points_invalid_type() -> None:
    """Verify that non-integer values are rejected."""
    result_float = award_loyalty_points("shopper_pro", 50.5)
    assert result_float["status"] == "error"
    assert "Input validation failed" in result_float["message"]

    result_str = award_loyalty_points("shopper_pro", "fifty")
    assert result_str["status"] == "error"
    assert "Input validation failed" in result_str["message"]
