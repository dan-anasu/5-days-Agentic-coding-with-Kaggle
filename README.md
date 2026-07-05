# 🎓 5-Day AI Agents Intensive Course – Kaggle & Google Learn Guide

Welcome to the **5-Day AI Agents Intensive Course** repository! This workspace contains course materials, whitepapers, assignment guidelines, and hands-on coding labs designed to help you transition from traditional software engineering to agentic workflows and spec-driven development.

* **Official Course Link:** [Kaggle Learn Guide](https://www.kaggle.com/learn-guide/5-day-agents)
* **Start Here:** [Intro.md](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Intro.md)

---

## 📂 Repository Structure

The repository is organized by course days, featuring whitepaper PDFs, assignment briefs, and hands-on project directories:

```text
.
├── Intro.md                                            # Course overview and initial setup instructions
├── my-first-project/                                   # Day 1 initial sandbox project
│   └── demo_bad_code.py                                # Buggy python file for debugging practice
├── Day 1/                                              # Day 1: The New SDLC with Vibe Coding
│   ├── The New SDLC With Vibe Coding_Day_1.pdf         # Day 1 Whitepaper
│   └── day1.md                                         # Day 1 Assignments & Links
├── Day 2/                                              # Day 2: Agent Tools & Interoperability
│   ├── Agent Tools & Interoperability_Day_2.pdf        # Day 2 Whitepaper
│   ├── day2.md                                         # Day 2 Assignments & Links
│   └── agy-cli-projects/                               # BigQuery Pulse - Flask release tracking application
├── Day 3/                                              # Day 3: Agent Skills
│   ├── day3.md                                         # Day 3 Assignments & Links
│   ├── Day-3-project/                                  # Practice schema and validation scripting project
│   └── antigravity-skills/                             # Example Google Antigravity & Gemini CLI skills
├── Day 4/                                              # Day 4: Vibe Coding Agent Security and Evaluation
│   ├── Vibe Coding Agent Security and Evaluation_Day_4.pdf # Day 4 Whitepaper
│   ├── day4.md                                         # Day 4 Assignments & Links
│   ├── ambient-expense-agent/                          # Multi-tier ReAct expense approval agent
│   └── secure-agent-lab/                               # Threat-mitigated Shopping Assistant agent project
└── Day 5/                                              # Day 5: Spec-Driven Production Grade Development
    └── day5.md                                         # Day 5 Final Assignment & Capstone Links
```

---

## 🛠️ Global Setup Guidelines

To get started, make sure your development environment is fully set up:

1. **Accounts**:
   - Create a [Kaggle Account](https://www.kaggle.com/)
   - Create a [Google AI Studio Account](https://aistudio.google.com/) and obtain an API key from the [API Key Manager](https://aistudio.google.com/app/apikey).
2. **Software**:
   - Install **[Antigravity 2.0](https://antigravity.google/product/antigravity-2)**, **[Antigravity IDE](https://antigravity.google/product/antigravity-ide)**, and **[Antigravity CLI](https://antigravity.google/product/antigravity-cli)**.
3. **Discord**:
   - Link your Kaggle account to Discord at [Kaggle Discord Confirmation](https://kaggle.com/discord/confirmation).
   - Join the discussion in `#5dgai-announcements`, `#5dgai-introductions`, `#5dgai-question-forum`, and `#5dgai-general-chat`.

---

## 📅 Day-by-Day Course Breakdown

### 🎒 [Day 1: The New SDLC with Vibe Coding](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%201)
* **Resource Brief:** [day1.md](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%201/day1.md)
* **Whitepaper:** [The New SDLC With Vibe Coding (PDF)](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%201/The%20New%20SDLC%20With%20Vibe%20Coding_Day_1.pdf)
* **Topic Summary:** Explores the shift from syntax-focused, manual coding to high-level intent-driven workflows. Learn how developers function as system orchestrators.
* **Hands-on Practice:**
  - Build your first sandbox project: [my-first-project/demo_bad_code.py](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/my-first-project/demo_bad_code.py)
  - Codelab: [Get Started with Antigravity 2.0 and IDE](https://codelabs.developers.google.com/getting-started-google-antigravity#0)
  - Codelab: [Build a Web Application in AI Studio and Deploy to Cloud Run](https://codelabs.developers.google.com/deploy-from-aistudio-to-run?hl=en#0)

### 🎒 [Day 2: Agent Tools & Interoperability](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%202)
* **Resource Brief:** [day2.md](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%202/day2.md)
* **Whitepaper:** [Agent Tools & Interoperability (PDF)](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%202/Agent%20Tools%20%26%20Interoperability_Day_2.pdf)
* **Topic Summary:** Standardizing the AI agent ecosystem using unified protocols. Key concepts cover Model Context Protocol (MCP), Agent2Agent (A2A) Collaboration, Agent-to-User Interface (A2UI), and Agent Payments (AP2/UCP).
* **Hands-on Practice:**
  - Build/run **BigQuery Pulse**: [agy-cli-projects/](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%202/agy-cli-projects) - A modern RSS-fed BigQuery release tracking system with cache mechanisms.
  - Codelab: [Get Started with Antigravity CLI](https://codelabs.developers.google.com/antigravity-cli-hands-on#0)
  - Codelab: [Explore Google Developer Knowledge MCP Server](https://codelabs.developers.google.com/developer-knowledge-mcp-antigravity)

### 🎒 [Day 3: Agent Skills](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%203)
* **Resource Brief:** [day3.md](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%203/day3.md)
* **Topic Summary:** Context window management and modular capability expansion. Focuses on the `SKILL.md` architecture, progressive disclosure (keeping system prompts light), and role flexibility.
* **Hands-on Practice:**
  - Write custom skills: [antigravity-skills/](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%203/antigravity-skills) (includes basic routing and asset utilization skill examples).
  - Practice validation models: [Day-3-project/](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%203/Day-3-project) featuring [product_model.py](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%203/Day-3-project/product_model.py).
  - Codelab: [Explore How Skills Work in Antigravity](https://codelabs.developers.google.com/getting-started-with-antigravity-skills?hl=en#4)
  - Codelab: [Build Agents in Antigravity with Agents CLI and ADK](https://codelabs.developers.google.com/agents-cli-adk-lifecycle)

### 🎒 [Day 4: Vibe Coding Agent Security and Evaluation](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%204)
* **Resource Brief:** [day4.md](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%204/day4.md)
* **Whitepaper:** [Vibe Coding Agent Security and Evaluation (PDF)](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%204/Vibe%20Coding%20Agent%20Security%20and%20Evaluation_Day_4.pdf)
* **Topic Summary:** Securing non-deterministic systems. Features the 7-pillar security framework: Trust Frameworks, Ephemeral Sandboxes, Slopsquatting remediation, Red/Blue/Green security triads, and OpenTelemetry tracing.
* **Hands-on Practice:**
  - Build **Ambient Expense Agent**: [ambient-expense-agent/](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%204/ambient-expense-agent) – Implementing Human-in-the-Loop (HITL) triage.
  - Implement **Shopping Assistant**: [secure-agent-lab/shopping-assistant/](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%204/secure-agent-lab/shopping-assistant) – Safe, threat-modeled shopping execution with test suites.
  - Codelab: [Build an Expense-Approval Agent with HITL Triage](https://codelabs.developers.google.com/vibecode-ambient-expense-agent)
  - Codelab: [Write Secure AI Code: Automated Threat Scans and Security Testing](https://codelabs.developers.google.com/secure-agentic-coding)

### 🎒 [Day 5: Spec-Driven Production Grade Development in the Age of Vibe Coding](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%205)
* **Resource Brief:** [day5.md](file:///home/kali/Downloads/5-days%20Agentic%20coding%20with%20Kaggle/Day%205/day5.md)
* **Topic Summary:** Transitioning local codebases into production services. Emphasizes spec-driven architectures (defining strict API schemas and system contracts first), telemetry/uptime guardrails, and the developer-orchestrator paradigm.
* **Hands-on Practice (Optional Capstone Tracks):**
  - Codelab: [[Optional] Deploy and Host Your AI Agents on Google Cloud](https://codelabs.developers.google.com/enterprise-cloud-scale-deploying-the-expense-agent-to-agent-runtime-on-google-cloud)
  - Codelab: [[Optional] Build a Front-End Web App and Link it to Your Cloud-Hosted AI Agent](https://codelabs.developers.google.com/vibecode-frontend-with-antigravity)

---

## 🚀 Getting Started with Projects

### Running Day 2 Flask Project (BigQuery Pulse)
1. Navigate to the project folder:
   ```bash
   cd "Day 2/agy-cli-projects"
   ```
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the Flask application:
   ```bash
   python app.py
   ```
4. Access the web dashboard locally at `http://127.0.0.1:5000`.

### Running Day 4 Expense Agent
The agent utilizes `uv` for dependency management:
1. Navigate to the project folder:
   ```bash
   cd "Day 4/ambient-expense-agent"
   ```
2. Install dependencies and set up environment:
   ```bash
   uv sync
   ```
3. Run the evaluation tests:
   ```bash
   uv run pytest
   ```

---

## 🤝 Community & Support

Join the course community on the official Discord to discuss assignments, collaborate on labs, and get support:
* **Announcements**: `#5dgai-announcements`
* **Intros**: `#5dgai-introductions`
* **Q&A**: `#5dgai-question-forum`
* **General**: `#5dgai-general-chat`

*Happy Vibe Coding!* 🚀
