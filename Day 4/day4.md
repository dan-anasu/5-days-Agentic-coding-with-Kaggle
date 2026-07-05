# 🎒 Day 4 Assignment

## 🎯 Complete Unit 4 - “Vibe Coding Agent Security and Evaluation”

### 1. 🎧 Listen & Read
* **Podcast Summary:** Listen to the audio discussion focusing on securing non-deterministic systems and building robust safety boundaries for autonomous execution.
  * 🔗 [Listen to the Summary Podcast](https://www.youtube.com/watch?v=Ddz1b8CYPvg)
* **Whitepaper:** Read the core technical guidelines covering runtime defense mechanisms, threat surface mitigation, and telemetry-driven evaluation frameworks.
  * 🔗 [Read "Vibe Coding Agent Security and Evaluation" Whitepaper](https://www.kaggle.com/whitepaper-vibe-coding-agent-security-and-evaluation)

### 2. 💻 Kaggle Codelabs
Complete the following hands-on labs to build resilient validation gates and establish automated security analysis within your CI/CD pipelines:

* 🛡️ **Human-In-The-Loop (HITL) Tracing:** Build a high-stakes financial validation workflow that incorporates runtime human verification gates, localized assertions, and policy triage using ADK and the Agents CLI.
  * [Build an Expense-Approval Agent with Human-In-The-Loop Triage](https://codelabs.developers.google.com/vibecode-ambient-expense-agent)
* 🔒 **Defensive Engineering & Testing:** Implement continuous static scans, declarative guardrails, and automated attack simulations to enforce safe, non-deterministic system generation.
  * [Write Secure AI Code: Automated Threat Scans, Safety Guards, and Security Testing](https://codelabs.developers.google.com/secure-agentic-coding)

---

## 🧠 What You’ll Learn

### 📖 Whitepaper Core Concepts
Today's reading outlines defensive mechanics for securing AI workflows, introducing a structured **7-pillar architecture** to govern dynamic runtimes:
* **Effective Trust Framework:** Shifting from legacy static rule engines to continuous, adaptive trust tracking across active agent trajectories.
* **Ephemeral Sandboxing:** Executing untrusted, model-generated code segments inside isolated, zero-persistence runtimes to completely eliminate local privilege escalation risks.
* **Slopsquatting Remediation:** Hardening system dependency managers against typo-squatting attacks targeting fictitious, model-hallucinated third-party libraries.
* **Red/Blue/Green Security Triad:** * *Red Teams* actively simulate prompt injection, guardrail bypasses, and data exfiltration.
  * *Blue Teams* monitor execution state, track safety drift, and intercept malicious mutations.
  * *Green Teams* dynamically inject updated alignment policies and baseline evaluations into production runtimes.
* **OpenTelemetry Trajectory Evaluation:** Leveraging industry-standard distributed tracing to record and analyze complex multi-agent execution graphs, step histories, and decision pathways.

### 🧪 Codelab Technical Skills
* **HITL Triage Architecture:** Implement state-machine boundaries that pause execution and route data packages for manual human authorization before executing destructive mutations or processing multi-tier approvals.
* **Test-Driven Security (TDS):** Build declarative unit tests tailored specifically for non-deterministic codebases, combining traditional deterministic validation with continuous model-graded assertions.
