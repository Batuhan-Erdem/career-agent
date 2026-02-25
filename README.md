# Career Assistant AI Agent

An agent-based AI system that communicates with potential employers on behalf of Batuhan Erdem.

## Features

- Primary Career Agent
- Response Evaluator Agent (LLM-as-a-Judge)
- Auto-revision loop
- Unknown/Risky question detection
- Human-in-the-loop mechanism
- Mobile notification system (Pushover)

## Architecture

The system consists of:

1. Employer message input
2. Unknown/risk detector
3. Primary response generator
4. Evaluator agent
5. Auto-revision loop (if score < threshold)
6. Final response approval
7. Mobile notification

Architecture diagram is available in `diagrams/flow.mmd`.

## Test Cases

Implemented test scenarios:

- Standard interview invitation
- Technical question
- Unknown/unsafe question

Run tests with:


```
python3 app/tests/run_tests.py


## Tech Stack

- Python
- OpenAI API
- Rule-based + LLM evaluator
- Pushover API (notifications)

---

## Setup

1. Clone repository

2. Create a `.env` file with:

   - `OPENAI_API_KEY`
   - `PUSHOVER_USER`
   - `PUSHOVER_TOKEN`

3. Install dependencies:

```bash
pip install -r requirements.txt


4.Run
python3 app/main.py

## Notes

-Unknown or risky messages trigger human intervention.
-Responses below evaluation threshold are automatically revised.
-Notifications are sent when:
-New message arrives
-Final response is approved
-Human intervention is required