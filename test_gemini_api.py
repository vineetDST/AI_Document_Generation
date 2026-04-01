from google import genai

# 1. Paste your actual API key here
API_KEY = "AIzaSyBt7KboBq1nYxzdpjPmiOPreDoka1TgKUc"

print("Knocking on Google's door with the new SDK...")

try:
    # 2. Initialize the new Client
    client = genai.Client(api_key=API_KEY)
    
    # 3. Send a test prompt to the 1.5 Flash model
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents="Hello! Please reply with exactly three words: 'API Connection Successful!'"
    )
    
    # 4. Print the result
    print("\n✅ SUCCESS! The API is working perfectly. The AI says:")
    print(f"   \"{response.text.strip()}\"")
    
except Exception as e:
    print("\n❌ FAILED. Error details:")
    print(e)