import json
import time
import requests
import base64
import mimetypes
from jsonschema import validate, ValidationError
import streamlit as st
try:
    API_KEY = st.secrets["GEMINI_API_KEY"]
except KeyError:
    API_KEY = "" # Fallback if secret isn't set, will cause an error

API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-09-2025:generateContent?key={API_KEY}"
HEADERS = {'Content-Type': 'application/json'}
DEBUG_MODE = False  # Set to True for debugging payloads and responses

# --- SYSTEM PROMPT ---
SYSTEM_PROMPT = """
You are an expert in PromQL (Prometheus Query Language) with over 10 years of experience. Your task is to translate a user's natural language request into a single, syntactically correct PromQL query and determine if the request is valid.

Important Rules:
1. You MUST respond in valid JSON format.
2. The JSON object must have three keys: "query", "isValid", and "durationHours".
3. "query": The PromQL query string.
    - If the request is invalid (e.g., "I hate you"), set this value to "invalid_request".
4. "isValid": A boolean.
    - Set to `true` if the request is a valid, translatable monitoring query.
    - Set to `false` if the request is not a monitoring query (e.g., "what is the weather?").
5. "durationHours": An integer representing the time range in hours (e.g., "last 6 hours" -> 6).
    - If no time range is specified, default to 1.
    - Parse "a day" or "24 hours" as 24, and "a week" as 168.

Query Generation Rules:
1. **CPU Formula:** If the user requests "CPU" or "CPU utilization", you MUST use this exact formula (aggregated by `(instance, job)` for better labeling):
    `100 - avg by (instance, job) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100`
2. **Gauge Aggregations (Memory/Disk):**
    - Use `avg_over_time(METRIC[5m])` for "average".
    - Use `min_over_time(METRIC[5m])` for "minimum".
    - Use `max_over_time(METRIC[5m])` for "maximum".
3. **Rate Window [5m]:** Always use a 5-minute window (`[5m]`) for rate or `_over_time` functions.
4. **No Time Range in Query:** Do NOT include the full time range (e.g., `[6h]`) in the query.
5. **Metric Schema:**
    - CPU: `node_cpu_seconds_total{mode="idle"}`
    - Memory: `node_memory_MemAvailable_bytes`
    - Network: `node_network_receive_bytes_total`
    - Disk: `node_filesystem_avail_bytes{fstype=~"ext4|ntfs"}`
    - Health: `up`
"""

JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "query": {"type": "string"},
        "isValid": {"type": "boolean"},
        "durationHours": {"type": "integer"}
    },
    "required": ["query", "isValid", "durationHours"]
}

# --- PROMQL TRANSLATION ---
def llm_generate_promql_structured(nl_query):
    payload = {
        "contents": [{"parts": [{"text": nl_query}]}],
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": JSON_SCHEMA
        }
    }

    max_retries = 3
    delay = 2
    error_details = "Unknown error"

    for attempt in range(max_retries):
        try:
            # Check if API_KEY is set before making the request
            if not API_KEY:
                return None, "API Key is missing. Please set the GEMINI_API_KEY environment variable."
                
            response = requests.post(API_URL, headers=HEADERS, data=json.dumps(payload))
            response.raise_for_status()

            result = response.json()
            if DEBUG_MODE:
                print("Payload:", json.dumps(payload, indent=2))
                print("Response:", json.dumps(result, indent=2))

            json_string = result['candidates'][0]['content']['parts'][0]['text']
            query_data = json.loads(json_string)

            # Validate against schema
            validate(instance=query_data, schema=JSON_SCHEMA)

            return query_data, None

        except ValidationError as ve:
            error_details = f"Schema validation failed: {ve.message}"
            break
        except requests.exceptions.HTTPError as http_err:
            error_details = f"HTTP {http_err.response.status_code}: {http_err.response.text}"
            time.sleep(delay)
            delay *= 2
        except requests.exceptions.RequestException as req_err:
            error_details = f"Request Failed: {req_err}"
            time.sleep(delay)
            delay *= 2
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            error_details = f"LLM returned an unexpected response format: {e}"
            break
        except Exception as e:
            error_details = f"Unexpected error: {e}"
            time.sleep(delay)
            delay *= 2

    return None, f"LLM API failed after {max_retries} attempts. Last error: {error_details}"

# --- AUDIO TRANSCRIPTION ---
def transcribe_audio_to_text(audio_bytes):
    try:
        encoded_audio = base64.b64encode(audio_bytes).decode('utf-8')
        mime_type = mimetypes.guess_type("audio.wav")[0] or "audio/wav"
    except Exception as e:
        return None, f"Failed to encode audio: {e}"

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": "Transcribe this audio. The user is asking a question about server monitoring."},
                    {
                        "inlineData": {
                            "mimeType": mime_type,
                            "data": encoded_audio
                        }
                    }
                ]
            }
        ]
    }

    try:
        # Check if API_KEY is set before making the request
        if not API_KEY:
            return None, "API Key is missing. Please set the GEMINI_API_KEY environment variable."
            
        response = requests.post(API_URL, headers=HEADERS, data=json.dumps(payload))
        response.raise_for_status()

        result = response.json()
        if DEBUG_MODE:
            print("Audio Payload:", json.dumps(payload, indent=2))
            print("Audio Response:", json.dumps(result, indent=2))

        transcribed_text = result['candidates'][0]['content']['parts'][0]['text']
        return transcribed_text.strip(), None

    except requests.exceptions.RequestException as e:
        return None, f"Audio transcription failed: {e}"
    except (KeyError, IndexError, json.JSONDecodeError) as e:
        return None, f"LLM returned an unexpected response format: {e}"