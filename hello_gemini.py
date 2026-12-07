import os
from dotenv import load_dotenv
from google import genai

# 1. Load variables from the .env file into memory
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key or api_key == "your_gemini_api_key_here":
    print("Error: Please paste your real Gemini API key inside the .env file first.")
    raise SystemExit(1)

# 2. Create the Gemini client (automatically reads GEMINI_API_KEY from memory)
client = genai.Client()

# 3. Send one simple test message to the free-tier Gemini Flash model
print("Sending a hello message to Gemini...")
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="Say hello in one short sentence to a Python QA engineer learning AI.",
)

# 4. Print Gemini's reply
print("\nGemini replied:")
print(response.text)
