import os
import re
import asyncio
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from google.adk.sessions import VertexAiSessionService
import vertexai
from vertexai.preview.reasoning_engines import ReasoningEngine
from google.cloud.aiplatform_v1beta1 import types as aip_types
from vertexai.reasoning_engines import _utils

# Read environment variables
PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT")
AGENT_RUNTIME_ID = os.environ.get("AGENT_RUNTIME_ID")

if not PROJECT_ID or not AGENT_RUNTIME_ID:
    raise ValueError("GOOGLE_CLOUD_PROJECT and AGENT_RUNTIME_ID environment variables must be set.")

# Extract location and engine ID
pattern = r'^projects/([a-zA-Z0-9-_]+)/locations/([a-zA-Z0-9-_]+)/reasoningEngines/(\d+)$'
match = re.match(pattern, AGENT_RUNTIME_ID)
if not match:
    raise ValueError(f"Invalid AGENT_RUNTIME_ID format: {AGENT_RUNTIME_ID}")
engine_project, location, engine_id = match.groups()

# Initialize Vertex AI SDK
vertexai.init(project=PROJECT_ID, location=location)

# Load reasoning engine client
remote_agent = ReasoningEngine(AGENT_RUNTIME_ID)

# Initialize Session Service
session_service = VertexAiSessionService(
    project=PROJECT_ID,
    location=location,
    agent_engine_id=engine_id
)

app = FastAPI(title="Manager Dashboard")

# HTML Content String
HTML_CONTENT = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Expense Manager Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap" rel="stylesheet">
    <style>
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: 'Outfit', sans-serif;
        }
        body {
            background-color: #0d0b16;
            color: #f3f4f6;
            min-height: 100vh;
            overflow-x: hidden;
            position: relative;
        }
        body::before {
            content: '';
            position: absolute;
            top: -10%;
            left: 10%;
            width: 50vw;
            height: 50vw;
            background: radial-gradient(circle, rgba(147, 51, 234, 0.12) 0%, rgba(147, 51, 234, 0) 70%);
            filter: blur(80px);
            z-index: -1;
        }
        body::after {
            content: '';
            position: absolute;
            bottom: -10%;
            right: 10%;
            width: 50vw;
            height: 50vw;
            background: radial-gradient(circle, rgba(59, 130, 246, 0.12) 0%, rgba(59, 130, 246, 0) 70%);
            filter: blur(80px);
            z-index: -1;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 40px 20px;
        }
        header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 50px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.05);
            padding-bottom: 20px;
        }
        h1 {
            font-size: 2.2rem;
            font-weight: 800;
            background: linear-gradient(135deg, #ffffff 30%, #a78bfa 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            letter-spacing: -0.5px;
        }
        .refresh-btn {
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.08);
            padding: 10px 20px;
            border-radius: 99px;
            color: #f3f4f6;
            cursor: pointer;
            font-weight: 600;
            display: flex;
            align-items: center;
            gap: 8px;
            transition: all 0.3s ease;
        }
        .refresh-btn:hover {
            background: rgba(255, 255, 255, 0.08);
            border-color: rgba(255, 255, 255, 0.2);
            transform: translateY(-1px);
        }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
            gap: 30px;
        }
        .card {
            background: rgba(255, 255, 255, 0.02);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 20px;
            padding: 30px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            position: relative;
            overflow: hidden;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        .card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 4px;
            height: 100%;
            background: #a78bfa;
        }
        .card:hover {
            transform: translateY(-6px);
            border-color: rgba(255, 255, 255, 0.12);
            box-shadow: 0 15px 40px rgba(167, 139, 250, 0.08);
        }
        .card-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
        }
        .category {
            background: rgba(167, 139, 250, 0.1);
            color: #c084fc;
            padding: 4px 12px;
            border-radius: 99px;
            font-size: 0.8rem;
            font-weight: 600;
            letter-spacing: 0.5px;
            text-transform: uppercase;
        }
        .session-id {
            font-size: 0.75rem;
            color: #6b7280;
            font-family: monospace;
        }
        .amount {
            font-size: 2.2rem;
            font-weight: 800;
            color: #ffffff;
            margin-bottom: 10px;
        }
        .description {
            font-size: 1rem;
            color: #d1d5db;
            margin-bottom: 25px;
            line-height: 1.5;
        }
        .actions {
            display: flex;
            gap: 15px;
        }
        .btn {
            flex: 1;
            padding: 12px;
            border-radius: 12px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s ease;
            font-size: 0.95rem;
            display: flex;
            justify-content: center;
            align-items: center;
            gap: 8px;
        }
        .btn-approve {
            background: linear-gradient(135deg, #10b981 0%, #059669 100%);
            border: none;
            color: #ffffff;
            box-shadow: 0 4px 15px rgba(16, 185, 129, 0.2);
        }
        .btn-approve:hover:not(:disabled) {
            transform: translateY(-1px);
            box-shadow: 0 6px 20px rgba(16, 185, 129, 0.3);
        }
        .btn-reject {
            background: rgba(239, 68, 68, 0.05);
            border: 1px solid rgba(239, 68, 68, 0.2);
            color: #f87171;
        }
        .btn-reject:hover:not(:disabled) {
            background: rgba(239, 68, 68, 0.1);
            border-color: rgba(239, 68, 68, 0.4);
            transform: translateY(-1px);
        }
        .btn:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        .spinner {
            border: 2px solid rgba(255, 255, 255, 0.1);
            width: 18px;
            height: 18px;
            border-radius: 50%;
            border-left-color: currentColor;
            animation: spin 1s linear infinite;
            display: none;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        .loading .spinner {
            display: block;
        }
        .loading .btn-text {
            display: none;
        }
        .empty-state {
            grid-column: 1 / -1;
            text-align: center;
            padding: 80px 20px;
            background: rgba(255, 255, 255, 0.01);
            border: 1px dashed rgba(255, 255, 255, 0.08);
            border-radius: 20px;
            backdrop-filter: blur(10px);
        }
        .empty-icon {
            font-size: 3rem;
            color: #10b981;
            margin-bottom: 20px;
        }
        .empty-title {
            font-size: 1.3rem;
            font-weight: 600;
            color: #ffffff;
            margin-bottom: 8px;
        }
        .empty-desc {
            color: #6b7280;
            font-size: 0.95rem;
        }
        /* Modal Style */
        .modal {
            position: fixed;
            top: 0;
            right: -450px;
            width: 420px;
            height: 100%;
            background: rgba(13, 11, 22, 0.96);
            backdrop-filter: blur(24px);
            -webkit-backdrop-filter: blur(24px);
            border-left: 1px solid rgba(255, 255, 255, 0.08);
            box-shadow: -15px 0 40px rgba(0, 0, 0, 0.6);
            transition: right 0.4s cubic-bezier(0.16, 1, 0.3, 1);
            padding: 40px;
            z-index: 1000;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        .modal.open {
            right: 0;
        }
        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 30px;
        }
        .modal-title {
            font-size: 1.4rem;
            font-weight: 800;
            color: #ffffff;
        }
        .close-btn {
            background: none;
            border: none;
            color: #9ca3af;
            font-size: 1.5rem;
            cursor: pointer;
            transition: color 0.2s ease;
        }
        .close-btn:hover {
            color: #ffffff;
        }
        .modal-body {
            flex: 1;
            overflow-y: auto;
            margin-bottom: 30px;
        }
        .review-status-badge {
            display: inline-block;
            padding: 6px 16px;
            border-radius: 99px;
            font-weight: 700;
            font-size: 0.85rem;
            margin-bottom: 25px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .badge-approved {
            background: rgba(16, 185, 129, 0.1);
            color: #34d399;
            border: 1px solid rgba(16, 185, 129, 0.2);
        }
        .badge-rejected {
            background: rgba(239, 68, 68, 0.1);
            color: #f87171;
            border: 1px solid rgba(239, 68, 68, 0.2);
        }
        .review-section-title {
            font-size: 0.9rem;
            text-transform: uppercase;
            color: #9ca3af;
            letter-spacing: 1px;
            font-weight: 600;
            margin-bottom: 12px;
        }
        .review-content {
            background: rgba(255, 255, 255, 0.02);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 12px;
            padding: 20px;
            font-size: 0.95rem;
            line-height: 1.6;
            color: #e5e7eb;
            white-space: pre-wrap;
        }
        .overlay {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.5);
            backdrop-filter: blur(4px);
            opacity: 0;
            visibility: hidden;
            transition: all 0.3s ease;
            z-index: 999;
        }
        .overlay.open {
            opacity: 1;
            visibility: visible;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div>
                <h1>Expense Approvals</h1>
                <p style="color: #9ca3af; margin-top: 5px; font-size: 0.95rem;">Manager Review Dashboard</p>
            </div>
            <button class="refresh-btn" onclick="loadPending()">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/></svg>
                Refresh
            </button>
        </header>

        <div class="grid" id="pending-grid">
            <div class="empty-state">
                <div class="empty-title">Loading approvals...</div>
            </div>
        </div>
    </div>

    <!-- Slide-out Modal -->
    <div class="overlay" id="overlay" onclick="closeModal()"></div>
    <div class="modal" id="modal">
        <div>
            <div class="modal-header">
                <div class="modal-title">Compliance Review</div>
                <button class="close-btn" onclick="closeModal()">&times;</button>
            </div>
            <div class="modal-body">
                <div id="modal-badge" class="review-status-badge"></div>
                <div class="review-section-title">Agent Assessment</div>
                <div id="modal-content" class="review-content"></div>
            </div>
        </div>
        <button class="btn btn-approve" onclick="closeModal()" style="width:100%;">Done</button>
    </div>

    <script>
        async function loadPending() {
            const grid = document.getElementById('pending-grid');
            grid.innerHTML = '<div class="empty-state"><div class="empty-title">Scanning sessions...</div></div>';
            
            try {
                const response = await fetch('/api/pending');
                const result = await response.json();
                
                if (result.status === 'success' && result.data.length > 0) {
                    grid.innerHTML = '';
                    result.data.forEach(item => {
                        grid.appendChild(createCard(item));
                    });
                } else {
                    grid.innerHTML = `
                        <div class="empty-state">
                            <div class="empty-icon">✓</div>
                            <div class="empty-title">All Caught Up!</div>
                            <div class="empty-desc">There are no pending expenses requiring manager review.</div>
                        </div>
                    `;
                }
            } catch (error) {
                grid.innerHTML = `
                    <div class="empty-state">
                        <div class="empty-title" style="color: #f87171;">Failed to load approvals</div>
                        <div class="empty-desc">${error.message}</div>
                    </div>
                `;
            }
        }

        function createCard(item) {
            const card = document.createElement('div');
            card.className = 'card';
            card.innerHTML = `
                <div>
                    <div class="card-header">
                        <span class="category">${item.category || 'Expense'}</span>
                        <span class="session-id">ID: ${item.session_id.substring(0, 8)}...</span>
                    </div>
                    <div class="amount">$${item.amount.toFixed(2)}</div>
                    <div class="description">${item.description}</div>
                </div>
                <div class="actions">
                    <button class="btn btn-reject" onclick="takeAction('${item.session_id}', '${item.interrupt_id}', false, this)">
                        <span class="btn-text">Reject</span>
                        <div class="spinner"></div>
                    </button>
                    <button class="btn btn-approve" onclick="takeAction('${item.session_id}', '${item.interrupt_id}', true, this)">
                        <span class="btn-text">Approve</span>
                        <div class="spinner"></div>
                    </button>
                </div>
            `;
            return card;
        }

        async function takeAction(sessionId, interruptId, approved, btn) {
            btn.classList.add('loading');
            const sibling = approved ? btn.previousElementSibling : btn.nextElementSibling;
            if (sibling) sibling.disabled = true;
            btn.disabled = true;

            try {
                const response = await fetch(`/api/action/${sessionId}`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ approved, interrupt_id: interruptId })
                });
                
                const result = await response.json();
                btn.classList.remove('loading');
                
                if (result.status === 'success') {
                    showModal(approved, result.compliance_review);
                    loadPending();
                } else {
                    alert('Action failed: ' + (result.detail || 'Unknown error'));
                    btn.disabled = false;
                    if (sibling) sibling.disabled = false;
                }
            } catch (error) {
                btn.classList.remove('loading');
                alert('Request failed: ' + error.message);
                btn.disabled = false;
                if (sibling) sibling.disabled = false;
            }
        }

        function showModal(approved, reviewText) {
            const modal = document.getElementById('modal');
            const overlay = document.getElementById('overlay');
            const badge = document.getElementById('modal-badge');
            const content = document.getElementById('modal-content');
            
            badge.className = 'review-status-badge ' + (approved ? 'badge-approved' : 'badge-rejected');
            badge.innerText = approved ? 'Approved' : 'Rejected';
            content.innerText = reviewText || 'No review details available.';
            
            modal.classList.add('open');
            overlay.classList.add('open');
        }

        function closeModal() {
            document.getElementById('modal').classList.remove('open');
            document.getElementById('overlay').classList.remove('open');
        }

        // Initial Load
        loadPending();
    </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def get_index():
    return HTMLResponse(content=HTML_CONTENT)

@app.get("/api/pending")
async def get_pending():
    try:
        # Fetch sessions
        sessions_response = await session_service.list_sessions(app_name="app")
        pending_approvals = []
        
        for s in sessions_response.sessions:
            # We must fetch the full history using s.user_id and s.id
            session = await session_service.get_session(
                app_name="app",
                user_id=s.user_id,
                session_id=s.id
            )
            if not session or not session.events:
                continue
            
            calls = {}
            responses = set()
            
            for event in session.events:
                if event.content and event.content.parts:
                    for part in event.content.parts:
                        # Check for function call
                        if part.function_call and part.function_call.name == "adk_request_input":
                            calls[part.function_call.id] = {
                                "interrupt_id": part.function_call.id,
                                "args": part.function_call.args,
                                "timestamp": event.timestamp
                            }
                        # Check for function response
                        if part.function_response and part.function_response.name == "adk_request_input":
                            responses.add(part.function_response.id)
            
            # Filter unresolved ones
            unresolved_ids = set(calls.keys()) - responses
            for interrupt_id in unresolved_ids:
                call_info = calls[interrupt_id]
                args = call_info["args"] or {}
                message = args.get("message", "")
                
                # Extract details
                amount = 0.0
                description = "Unknown Expense"
                category = "General"
                
                # Regex patterns to parse typical review messages:
                # E.g. "Expense of $150.00 for 'Client dinner' requires review..."
                match = re.search(r"Expense of \$([\d\.]+) for '(.*?)' requires review", message)
                if match:
                    try:
                        amount = float(match.group(1))
                        description = match.group(2)
                    except ValueError:
                        pass
                else:
                    description = message
                    
                # Clean description quotes
                description = description.strip("'\"")
                
                # Infer category from description if possible
                if any(x in description.lower() for x in ["dinner", "lunch", "meal", "food"]):
                    category = "Meals"
                elif any(x in description.lower() for x in ["flight", "hotel", "travel", "uber", "taxi"]):
                    category = "Travel"
                elif any(x in description.lower() for x in ["monitor", "laptop", "keyboard", "desk", "office"]):
                    category = "Office"
                
                pending_approvals.append({
                    "session_id": s.id,
                    "user_id": s.user_id,
                    "interrupt_id": interrupt_id,
                    "message": message,
                    "amount": amount,
                    "description": description,
                    "category": category,
                    "timestamp": call_info["timestamp"]
                })
        
        return {"status": "success", "data": pending_approvals}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class ActionPayload(BaseModel):
    approved: bool
    interrupt_id: str

@app.post("/api/action/{session_id}")
def take_action(session_id: str, payload: ActionPayload):
    try:
        # Build the message dictionary directly to avoid ADK runner duplication errors
        message_payload = {
            "role": "user",
            "parts": [
                {
                    "function_response": {
                        "id": payload.interrupt_id,
                        "name": "adk_request_input",
                        "response": {
                            "approved": payload.approved,
                            "response": "yes" if payload.approved else "no"
                        }
                    }
                }
            ]
        }
        

        # Resolve the user_id dynamically from the session in Vertex AI
        user_id = "default-user"
        try:
            sessions_res = asyncio.run(session_service.list_sessions(app_name="app"))
            for s in sessions_res.sessions:
                if s.id == session_id:
                    user_id = s.user_id
                    break
        except Exception:
            pass

        # Prepare streaming request using the underlying execution client
        request = aip_types.StreamQueryReasoningEngineRequest(
            name=AGENT_RUNTIME_ID,
            input={
                "user_id": user_id,
                "session_id": session_id,
                "message": message_payload,
            },
            class_method="async_stream_query",
        )
        
        response_stream = remote_agent.execution_api_client.stream_query_reasoning_engine(
            request=request
        )
        
        events = []
        compliance_review = ""
        for chunk in response_stream:
            for parsed_json in _utils.yield_parsed_json(chunk):
                if parsed_json is not None:
                    events.append(parsed_json)
                    # Look for model message content
                    content = parsed_json.get("content")
                    if content and isinstance(content, dict):
                        parts = content.get("parts", [])
                        for part in parts:
                            if "text" in part:
                                compliance_review += part["text"] + "\n"
            
        return {
            "status": "success",
            "response": str(events),
            "compliance_review": compliance_review.strip()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
