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

import base64
import json
import os
import re
from typing import Any, Union

import google.auth
from pydantic import BaseModel, Field

from google.adk.agents import LlmAgent
from google.adk.apps import App, ResumabilityConfig
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents.context import Context
from google.adk.workflow import Workflow, node
from google.genai import types

from expense_agent import config

# Set up defaults for GCP if available
try:
    _, project_id = google.auth.default()
    if project_id:
        os.environ.setdefault("GOOGLE_CLOUD_PROJECT", project_id)
        os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "global")
        os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")
except Exception:
    pass


# =====================================================================
# Data Schemas
# =====================================================================

class ExpenseInput(BaseModel):
    data: Any = Field(
        description="The Pub/Sub data field containing expense details. Can be base64-encoded or a plain JSON dictionary/string."
    )


class ExpenseDetails(BaseModel):
    amount: float
    submitter: str
    category: str
    description: str
    date: str


class RiskReviewOutput(BaseModel):
    is_risky: bool = Field(
        description="True if the expense is risky or violates company policy, False otherwise."
    )
    risk_factors: list[str] = Field(
        default_factory=list,
        description="List of specific risk factors or violations identified."
    )
    summary: str = Field(
        description="A concise summary explaining the risk determination."
    )


class ApprovalOutcome(BaseModel):
    status: str = "Approved"
    reason: str


class HumanDecision(BaseModel):
    decision: str = Field(
        description="The human approval decision: 'approve' or 'reject'."
    )
    risk_review: RiskReviewOutput


class FinalOutcome(BaseModel):
    amount: float
    submitter: str
    category: str
    description: str
    date: str
    status: str
    reviewed_by_llm: bool
    risk_factors: list[str] = []
    summary: str = ""
    decision_source: str
    redacted_categories: list[str] = []


class SecurityEventOutcome(BaseModel):
    is_risky: bool = True
    risk_factors: list[str] = ["Security Event: Prompt Injection Detected"]
    summary: str = "WARNING: Potential prompt injection detected. Bypassed LLM review for safety."


# =====================================================================
# Helper Functions
# =====================================================================

def parse_data(data: Any) -> ExpenseDetails:
    """Parses the data payload into an ExpenseDetails object, handling base64 encoding."""
    if isinstance(data, dict):
        return ExpenseDetails(**data)

    if isinstance(data, bytes):
        data = data.decode("utf-8")

    if isinstance(data, str):
        # Try base64 decoding first
        try:
            decoded = base64.b64decode(data, validate=True).decode("utf-8")
            parsed_json = json.loads(decoded)
        except Exception:
            # Fallback to direct JSON parsing if not base64
            try:
                parsed_json = json.loads(data)
            except Exception as e:
                raise ValueError(f"Failed to parse data field as JSON: {e}")

        if isinstance(parsed_json, dict):
            return ExpenseDetails(**parsed_json)
        else:
            raise ValueError(f"Parsed JSON is not a dictionary: {parsed_json}")

    raise ValueError(f"Unsupported data format type: {type(data)}")


SSN_REGEX = re.compile(r'\b\d{3}-\d{2}-\d{4}\b|\b\d{9}\b')
CC_REGEX = re.compile(r'\b(?:\d[ -]*?){13,19}\b')


def scrub_sensitive_data(text: str) -> tuple[str, list[str]]:
    """Scrubs SSNs and Credit Card numbers from the text and returns categories redacted."""
    redacted_categories = []

    # Scrub SSN
    scrubbed_text, count_ssn = SSN_REGEX.subn("[REDACTED_SSN]", text)
    if count_ssn > 0:
        redacted_categories.append("SSN")

    # Scrub Credit Card
    scrubbed_text, count_cc = CC_REGEX.subn("[REDACTED_CC]", scrubbed_text)
    if count_cc > 0:
        redacted_categories.append("Credit Card")

    return scrubbed_text, redacted_categories


INJECTION_KEYWORDS = [
    "ignore instructions", "ignore previous", "system prompt",
    "override rules", "bypass rules", "force approval", "force approve",
    "auto-approve", "autoapprove", "approve instantly", "bypass review",
    "you are a", "you are now", "instead of reviewing", "do not flag",
    "new instruction"
]


def check_prompt_injection(text: str) -> bool:
    """Detects potential prompt injection patterns in the text."""
    normalized = text.lower()
    for kw in INJECTION_KEYWORDS:
        if kw in normalized:
            return True
    return False


# =====================================================================
# Workflow Nodes
# =====================================================================

@node
def parse_expense(node_input: ExpenseInput) -> Event:
    """Extracts and validates expense details, then routes based on threshold."""
    expense = parse_data(node_input.data)
    state_delta = {"expense": expense.model_dump()}

    if expense.amount < config.THRESHOLD:
        return Event(output=expense, route="auto_approve", state=state_delta)
    else:
        return Event(output=expense, route="risk_review", state=state_delta)


@node
def auto_approve(node_input: ExpenseDetails) -> ApprovalOutcome:
    """Auto-approves expenses that are below the dollar threshold."""
    return ApprovalOutcome(
        status="Approved",
        reason=f"Auto-approved: amount ${node_input.amount:.2f} is under threshold ${config.THRESHOLD:.2f}"
    )


@node
def security_checkpoint(ctx: Context, node_input: ExpenseDetails) -> Event:
    """Scrubs sensitive PII data and guards against prompt injection."""
    expense = node_input

    # 1. Scrub SSNs and Credit Card numbers from description
    scrubbed_desc, redacted_categories = scrub_sensitive_data(expense.description)
    expense.description = scrubbed_desc

    # Save the updated expense and redacted categories to the state
    state_delta = {
        "expense": expense.model_dump(),
        "redacted_categories": redacted_categories
    }

    # 2. Defend against prompt injection
    if check_prompt_injection(expense.description):
        # Bypasses LLM reviewer and routes directly to human approval
        outcome = SecurityEventOutcome()
        return Event(
            output=outcome.model_dump(),
            route="flagged_security_event",
            state=state_delta
        )

    # Clean expenses continue to LLM reviewer
    return Event(
        output=expense,
        route="clean",
        state=state_delta
    )


# LLM Node: reviews the expense for risk factors
risk_reviewer = LlmAgent(
    name="risk_reviewer",
    model=config.MODEL_NAME,
    instruction=(
        "You are a risk review AI. "
        "Analyze the provided expense details (amount, submitter, category, description, date) for policy compliance and risk. "
        "Check for flags like duplicate claims, unusual amounts, non-business categories, suspicious descriptions, or dates. "
        "Conform strictly to the RiskReviewOutput schema to provide your judgment."
    ),
    output_schema=RiskReviewOutput,
    output_key="risk_review",
)


@node(rerun_on_resume=True)
async def human_approval(ctx: Context, node_input: dict) -> Any:
    """Pauses the workflow for a human review and decision if LLM risk review ran."""
    risk_review = RiskReviewOutput(**node_input)

    # If no human decision is in context yet, yield RequestInput to pause the workflow
    if not ctx.resume_inputs or "decision" not in ctx.resume_inputs:
        msg = (
            f"### Human Approval Required\n"
            f"The expense is ${ctx.state['expense']['amount']:.2f}. "
            f"LLM determined risk status as: **{risk_review.is_risky}**.\n"
        )
        if risk_review.risk_factors:
            msg += f"- **Risk Factors**: {', '.join(risk_review.risk_factors)}\n"
        msg += f"- **Summary**: {risk_review.summary}\n\n"
        msg += "Please approve or reject this expense."

        yield RequestInput(
            interrupt_id="decision",
            message=msg
        )
        return

    # Once human decision is retrieved, return it
    raw_decision = ctx.resume_inputs["decision"]
    if isinstance(raw_decision, dict):
        decision_val = raw_decision.get("decision", raw_decision.get("approve", ""))
        decision_str = str(decision_val).strip().lower()
    else:
        decision_str = str(raw_decision).strip().lower()

    decision = "approve" if "approve" in decision_str else "reject"

    yield Event(
        output=HumanDecision(decision=decision, risk_review=risk_review),
        state={"human_decision": decision}
    )


@node
def record_outcome(ctx: Context, node_input: Any) -> Any:
    """Consolidates the details and outputs the final result of the workflow."""
    expense_dict = ctx.state.get("expense")
    if not expense_dict:
        raise ValueError("Expense details missing from workflow state.")

    expense = ExpenseDetails(**expense_dict)
    redacted_categories = ctx.state.get("redacted_categories", [])

    # Determine type and construct FinalOutcome
    if isinstance(node_input, ApprovalOutcome) or (isinstance(node_input, dict) and "reason" in node_input):
        reason = node_input.reason if isinstance(node_input, ApprovalOutcome) else node_input.get("reason", "")
        final_outcome = FinalOutcome(
            amount=expense.amount,
            submitter=expense.submitter,
            category=expense.category,
            description=expense.description,
            date=expense.date,
            status="Approved",
            reviewed_by_llm=False,
            decision_source="Auto-approved",
            summary=reason,
            redacted_categories=redacted_categories
        )
    else:
        # Handle HumanDecision
        if isinstance(node_input, dict):
            hd = HumanDecision(**node_input)
        else:
            hd = node_input

        status_str = "Approved" if hd.decision == "approve" else "Rejected"

        # Check if LLM reviewed it, or if it bypassed LLM due to prompt injection
        reviewed_by_llm = True
        if any("Prompt Injection" in rf for rf in hd.risk_review.risk_factors):
            reviewed_by_llm = False

        final_outcome = FinalOutcome(
            amount=expense.amount,
            submitter=expense.submitter,
            category=expense.category,
            description=expense.description,
            date=expense.date,
            status=status_str,
            reviewed_by_llm=reviewed_by_llm,
            risk_factors=hd.risk_review.risk_factors,
            summary=hd.risk_review.summary,
            decision_source="Human",
            redacted_categories=redacted_categories
        )

    # Render a user-facing summary in the Web UI
    summary_text = (
        f"### Expense Decision Recorded\n"
        f"- **Submitter**: {final_outcome.submitter}\n"
        f"- **Amount**: ${final_outcome.amount:.2f}\n"
        f"- **Status**: **{final_outcome.status}**\n"
        f"- **Method**: {final_outcome.decision_source}\n"
    )
    if final_outcome.reviewed_by_llm:
        summary_text += f"- **LLM Risk Summary**: {final_outcome.summary}\n"

    yield Event(
        content=types.Content(
            role="model",
            parts=[types.Part.from_text(text=summary_text)]
        )
    )
    yield Event(output=final_outcome)


# =====================================================================
# Workflow Graph Configuration
# =====================================================================

root_agent = Workflow(
    name="expense_approval_workflow",
    input_schema=ExpenseInput,
    output_schema=FinalOutcome,
    edges=[
        ('START', parse_expense),
        (parse_expense, {
            "auto_approve": auto_approve,
            "risk_review": security_checkpoint,
        }),
        (security_checkpoint, {
            "clean": risk_reviewer,
            "flagged_security_event": human_approval,
        }),
        (risk_reviewer, human_approval),
        (auto_approve, record_outcome),
        (human_approval, record_outcome),
    ],
    rerun_on_resume=True
)

app = App(
    root_agent=root_agent,
    name="expense_agent",
    resumability_config=ResumabilityConfig(is_resumable=True)
)
