🚀 PromQL AI Assistant

Stop searching for syntax. Start asking your data.

This is a developer-first utility that uses a state-of-the-art AI agent to translate your natural language (or voice) commands directly into production-ready, validated PromQL queries.

It's designed to eliminate the steep learning curve of Prometheus and empower any engineer to investigate monitoring data like a 10-year SRE.

🔥 Core Features

AI-Powered Translation: Leverages the Gemini API to understand complex monitoring requests, including aggregations (average, min, max) and time durations.

🎙️ Voice-to-Query: A full speech-to-text pipeline. Ask your question out loud, and the AI transcribes and translates it instantly.

⚡ Intelligent & Robust: The AI agent is schema-aware (thanks to a specific SYSTEM_PROMPT) and validates user intent. It rejects "junk" queries (like "what is the weather?") and intelligently extracts time durations (like "last 6 hours").

📋 Instant Copy-Paste: Generates syntactically correct PromQL in a code block with a one-click copy button, ready to be pasted directly into your own Grafana or Prometheus dashboard.

✨ Sleek, Modern UI: A beautiful interface built with Streamlit, featuring a glassmorphism design, animated neon borders, and a clean, intuitive layout.

🛠️ Tech Stack

Application Framework: Streamlit

AI & NLP: Google Gemini API (gemini-2.5-flash-preview-09-2025)

Text-to-JSON: For structured, validated query generation.

Audio-to-Text: For multimodal voice transcription.

Core Libraries: requests, base64 (for API calls)

Audio Input: streamlit-audiorec

🏗️ Architecture

This project is built on a simple, powerful, and decoupled design:

[User Input (Text/Voice)]
       |
       v
[Streamlit Frontend (app.py)]
       |
       v (Audio Bytes or Text)
[AI Agent (nlp_engine.py)]
       | 1. Transcribe Audio (if needed)
       | 2. Translate Text (with System Prompt)
       v (Structured JSON Response)
[Streamlit Frontend (app.py)]
       |
       v
[Generated PromQL (with Copy Button)]


🚀 How to Run Locally

You can run this entire application on your local machine in just 4 steps.

1. Clone the Repository

git clone [https://github.com/your-username/your-repo-name.git](https://github.com/your-username/your-repo-name.git)
cd your-repo-name


2. Install Dependencies

(It's highly recommended to use a Python virtual environment)

pip install -r requirements.txt


3. Set Up Your API Key

This project uses Streamlit's built-in Secrets management to keep your API key safe.

Create a new folder in your project directory named .streamlit (with the dot).

Inside that folder, create a new file named secrets.toml.

Paste the following inside that file:

# .streamlit/secrets.toml
GEMINI_API_KEY = "PASTE_YOUR_REAL_GEMINI_API_KEY_HERE"


4. Run the App

python -m streamlit run app.py


Your app is now live at http://localhost:8501!
