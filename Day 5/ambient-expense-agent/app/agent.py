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

from google.adk.workflow import Workflow, START, node
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents.context import Context
from google.adk.agents import LlmAgent
from google.adk.models import Gemini
from google.adk.apps import App
from google.genai import types
from pydantic import BaseModel, Field


class ExpenseReport(BaseModel):
    amount: float = Field(description="The claim amount in USD")
    description: str = Field(description="Description of the expense")
    category: str = Field(description="Category of the expense (e.g. Travel, Meals, Office)")


class ExpenseStatus(BaseModel):
    approved: bool = Field(description="Whether the claim is approved")
    status: str = Field(description="Summary status message of the claim")
    amount: float = Field(description="The claim amount")
    description: str = Field(description="Description of the expense")


def classify_expense(node_input: ExpenseReport) -> Event:
    """Classifies the expense and routes it accordingly."""
    if node_input.amount < 100.0:
        return Event(output=node_input, route="auto")
    else:
        return Event(output=node_input, route="review")


def auto_approve(node_input: ExpenseReport):
    """Automatically approves expenses under $100."""
    status = ExpenseStatus(
        approved=True,
        status="Automatically approved (Under $100)",
        amount=node_input.amount,
        description=node_input.description
    )
    yield Event(
        content=types.Content(
            role='model',
            parts=[types.Part.from_text(text=f"✅ {status.status}\nAmount: ${status.amount:.2f}\nDescription: {status.description}")]
        )
    )
    yield Event(output=status)


@node(rerun_on_resume=True)
async def review_agent(ctx: Context, node_input: ExpenseReport):
    """Flags larger expenses for manager review and pauses for approval."""
    if not ctx.resume_inputs:
        yield RequestInput(
            interrupt_id="manager_approval",
            message=f"Expense of ${node_input.amount:.2f} for '{node_input.description}' requires review. Approve? (yes/no)"
        )
        return

    # After resume, check the input (could be a dict {"response": "..."} or a plain string)
    val = ctx.resume_inputs.get("manager_approval", "")
    if isinstance(val, dict):
        decision = val.get("response", "").strip().lower()
    else:
        decision = str(val).strip().lower()

    approved = decision in ["yes", "approve", "y"]

    status = ExpenseStatus(
        approved=approved,
        status=f"Reviewed by manager: {'Approved' if approved else 'Rejected'}",
        amount=node_input.amount,
        description=node_input.description
    )

    msg = f"✅ Approved by manager: {status.status}" if approved else f"❌ Rejected by manager: {status.status}"
    
    yield Event(
        content=types.Content(
            role='model',
            parts=[types.Part.from_text(text=msg)]
        )
    )
    yield Event(output=status)


extractor_agent = LlmAgent(
    name="extractor_agent",
    model=Gemini(
        model="gemini-2.5-flash",
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=(
        "You are an expense extraction assistant. Your task is to extract the expense details "
        "from the user's request. Always extract the amount, description, and category. "
        "If the user doesn't specify a category, infer one (e.g. Meals, Office, Travel)."
    ),
    output_schema=ExpenseReport,
)


root_agent = Workflow(
    name="expense_agent",
    output_schema=ExpenseStatus,
    edges=[
        (START, extractor_agent),
        (extractor_agent, classify_expense),
        (classify_expense, {"auto": auto_approve, "review": review_agent}),
    ]
)

app = App(
    root_agent=root_agent,
    name="app",
)
