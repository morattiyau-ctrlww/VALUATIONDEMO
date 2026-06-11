# HK Property Valuation 🇭🇰

AI-powered Hong Kong property valuation web app using GitHub Copilot SDK.

## Setup

1. Install [GitHub Copilot CLI](https://github.com/github/copilot-cli) and authenticate
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the server:
   ```bash
   python web_valuation.py
   ```
4. Open http://127.0.0.1:8080

## How it works

- Copilot SDK powers the AI agent
- Custom `hk_valuation` tool calculates estimated property value
- Agent extracts details (district, sqft, age, etc.) from natural language
- Returns estimated price, range, and comparable sales
