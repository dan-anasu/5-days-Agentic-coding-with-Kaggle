# 🎒 Day 3 Assignment

## 🎯 Complete Unit 3 - “Agent Skills”

### 1. 🎧 Listen & Read
* **Podcast Summary:** Listen to the audio discussion focusing on runtime performance optimization and managing the bounds of large context windows.
  * 🔗 [Listen to the Summary Podcast](https://www.youtube.com/watch?v=uYURYHhpmKc)
* **Whitepaper:** Read the primary literature detailing how encapsulated modules extend runtime models without cluttering base system instructions.
  * 🔗 [Read “Agent Skills” Whitepaper](https://www.kaggle.com/whitepaper-agent-skills)

### 2. 💻 Kaggle Codelabs
Complete the following hands-on labs to configure runtime extensions and manage the lifecycle of localized skill definitions:

* 🛠️ **Skill Foundations:** Explore the structure, declaration, and activation patterns of localized capabilities within the execution environment.
  * [Explore How Skills Work in Antigravity](https://codelabs.developers.google.com/getting-started-with-antigravity-skills?hl=en#4)
* 🚀 **Lifecycle Automation:** Build, lint, and test modular agents using declarative terminal tools and the Agent Development Kit (ADK).
  * [Build Agents in Antigravity with Agents CLI and ADK](https://codelabs.developers.google.com/agents-cli-adk-lifecycle)

---

## 🧠 What You’ll Learn

### 📖 Whitepaper Core Concepts
Today's reading introduces methods for managing dynamic context and mitigating token degradation or "context rot" by equipping agents with portable, modular capabilities:
* **`SKILL.md` Architecture:** Directories structured around a central manifest file that explicitly defines an agent's specialized capabilities, tool mappings, and invocation boundaries.
* **Progressive Disclosure:** A structural design pattern that keeps base system prompts lightweight and concise. Detailed execution logs, granular schemas, and specialized tools are loaded into memory strictly on demand.
* **Role Flexibility:** Transforming a single core foundation model into hundreds of highly optimized specialist profiles without requiring fine-tuning or separate model deployments.

### 🧪 Codelab Technical Skills
* **Declarative Skill Management:** Learn how to programmatically initialize, install, and reference modular skills using an asset manager.
* **Natural Language Orchestration:** Leverage natural language prompts to drive the system's underlying CLI tools to perform rigorous static analysis (linting), unit testing, and dependency verification.
