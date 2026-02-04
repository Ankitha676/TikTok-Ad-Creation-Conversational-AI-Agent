# TikTok-Ad-Creation-Conversational-AI-Agent
It’s a chatbot-based AI agent that turns a user’s description into a validated TikTok ad configuration, while enforcing business rules and handling API failures safely.

**Overview**
This project implements a chatbot-driven AI agent that helps users create TikTok ad campaigns through natural language conversation.

Instead of filling static forms, users describe their ad in plain English.
The agent extracts required fields, enforces business rules, validates music logic, and produces a structured ad payload before attempting submission.

The focus of this project is on:
1.Prompt design
2.Deterministic rule enforcement
3.API reasoning
4.Graceful failure handling

**Architecture**
User
 → CLI Conversation
 → Field Extraction
 → Business Rule Validation
 → Mock TikTok Ads API
 → Ad Submission

Each layer is isolated to ensure clarity and maintainability.

**OAuth Handling**
This project simulates TikTok’s OAuth Authorization Code flow.

The user provides:

1.Client ID
2.Client Secret
3.Authorization Code

The agent validates these values and returns a mock access token.

If credentials are invalid, the agent surfaces a clear explanation such as:

→Invalid client ID
→Invalid client secret
→Invalid or expired auth code
This mirrors real-world OAuth behavior while avoiding real TikTok credentials.

**Prompt Design**

The LLM is instructed to act as an information extraction engine, not a creative writer.

Key principles:

1.Return only structured JSON
2.Never invent values
3.Use user-provided wording exactly
4.Report missing fields explicitly

This minimizes hallucinations and keeps the system predictable.

**Music Logic**
The agent supports three cases:
Case A – Existing Music ID
User provides a music ID → validated via API.
Case B – Upload Custom Music
Agent simulates upload → generates a music ID → validates.
Case C – No Music
Allowed only when objective = Traffic.
Blocked when objective = Conversions.

This rule is enforced before submission.

**API Assumptions / Mocks**
Real TikTok Ads APIs are replaced with mock functions that simulate:
1.OAuth token exchange
2.Music validation
3.Music upload
4.Ad submission

Mock errors return realistic error codes so the agent can reason about failures.

How to Run
1. Install Dependencies
   pip install groq
2. Add Groq API Key
Edit inside the script:
GROQ_API_KEY = "your_api_key_here"
3. Run
python imp.py
4. Use Test OAuth Values
Client ID: valid_client
Client Secret: valid_secret
Auth Code: auth_code_123

Example Input:
I want to run a traffic campaign. Campaign name is FitBoost. Ad text is Start your fitness journey today. CTA Install Now. Use existing music with id music123.

Example Output:
Final Payload:
{
  "campaign_name": "FitBoost",
  "objective": "Traffic",
  "creative": {
    "text": "Start your fitness journey today",
    "cta": "Install Now",
    "music_id": "music123"
  }
}

Key Design Principle:
Business rules and validation live in Python, not inside the LLM.
The LLM assists with language understanding, while deterministic logic ensures correctness.
