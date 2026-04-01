import os
import time
import json
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import fitz 
import docx
from google import genai
from google.genai import types

# --- CONFIGURATION ---
API_KEY = "AIzaSyBt7KboBq1nYxzdpjPmiOPreDoka1TgKUc"  # <--- Paste your Gemini API key here
WORKSPACE_DIR = r"C:\Projects\StudyBuddy\DocumentGeneration\AI_Delivery_Workspace"
INBOUND_FOLDER = os.path.join(WORKSPACE_DIR, "Inbound")
OUTBOUND_FOLDER = os.path.join(WORKSPACE_DIR, "Outbound")
LOGS_FOLDER = os.path.join(WORKSPACE_DIR, "Logs") 

# The High-Capacity Free Tier Model
TARGET_MODEL = 'gemini-2.5-flash-lite'

client = genai.Client(api_key=API_KEY)

def extract_text(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    text = ""
    try:
        if ext == ".pdf":
            doc = fitz.open(file_path)
            for page in doc:
                text += page.get_text()
        elif ext in [".docx", ".doc"]:
            doc = docx.Document(file_path)
            for para in doc.paragraphs:
                if para.text.strip():
                    text += para.text + "\n"
            for table in doc.tables:
                text += "\n[TABLE START]\n"
                for row in table.rows:
                    row_data = [cell.text.replace('\n', ' ').strip() for cell in row.cells]
                    text += " | ".join(row_data) + "\n"
                text += "[TABLE END]\n"
        elif ext == ".txt":
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
        else:
            return None
    except Exception as e:
        print(f"Error extracting {file_path}: {e}")
        return None
    return text

def generate_document(requirements_json, outline_array, original_filename):
    print(f"\n✍️ Module 3 Initiated: Autonomous Research & Drafting for {original_filename}...")
    
    final_doc = docx.Document()
    final_doc.add_heading(requirements_json.get('core_topic', 'AI Generated Report'), 0)
    
    target_words = requirements_json.get('target_word_count', 2500)
    words_per_section = int(target_words / len(outline_array)) if len(outline_array) > 0 else 300

    for index, section in enumerate(outline_array):
        title = section.get('section_title', f"Section {index + 1}")
        description = section.get('brief_description', "")
        
        print(f"\n   -> 🔍 Researching & Writing: {title}...")
        
        prompt = f"""
        You are an expert academic writer and researcher. You are writing ONE section of a larger report.
        
        Overall Project Requirements:
        {json.dumps(requirements_json)}
        
        YOUR CURRENT TASK:
        Write ONLY the content for the section titled: "{title}".
        Section Guidelines: {description}
        Target length for this section: Approximately {words_per_section} words.
        
        CRITICAL RESEARCH INSTRUCTIONS:
        1. You MUST use Google Search to find real, accurate statistics, reports, and academic data.
        2. Do NOT hallucinate data. Find real figures.
        3. Include inline citations for the real data you find.
        4. Write in a highly professional, academic tone. Do not include the section title in your output.
        """
        
        # --- BULLETPROOF AUTO-RETRY LOGIC ---
        max_retries = 3
        section_success = False
        
        for attempt in range(max_retries):
            try:
                response = client.models.generate_content(
                    model=TARGET_MODEL,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.3,
                        tools=[{"google_search": {}}] 
                    )
                )
                
                generated_text = response.text.strip()
                print(f"      [DEBUG] Section generated successfully ({len(generated_text)} characters).")
                print(f"      [DEBUG] Preview: \"{generated_text[:150]}...\"")
                
                final_doc.add_heading(title, level=1)
                final_doc.add_paragraph(generated_text)
                section_success = True
                
                time.sleep(15) # Standard pace
                break 
                
            except Exception as e:
                error_msg = str(e)
                if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
                    print(f"      ⚠️ API Speed Limit hit! Waiting 60 seconds... (Attempt {attempt + 1} of {max_retries})")
                    time.sleep(60) 
                else:
                    print(f"      ⚠️ Unknown Error: {e}")
                    break
                    
        if not section_success:
            print(f"      ❌ Failed to generate section '{title}' after {max_retries} attempts.")
            final_doc.add_heading(title, level=1)
            final_doc.add_paragraph("[ERROR: API limits prevented this section from generating.]")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = os.path.splitext(original_filename)[0]
    output_filename = f"RESEARCHED_{base_name}_{timestamp}.docx"
    output_path = os.path.join(OUTBOUND_FOLDER, output_filename)
    
    final_doc.save(output_path)
    print(f"\n🎉 SUCCESS! Fully researched document generated and saved to:")
    print(f"   {output_path}")

def generate_outline(requirements_json, extracted_text, original_filename):
    print(f"\n📝 Waking up {TARGET_MODEL} to build the outline...")
    prompt = f"""
    You are an expert Content Architect creating an outline for an academic assignment. 
    Read the Original Assignment Text carefully. You MUST create a separate section in your outline for EVERY specific question, task, or bullet point requested by the professor. 
    Do not just write an Introduction and Conclusion. Look for the specific tasks worth marks. 
    You MUST return the outline STRICTLY as a JSON array of objects. Use this exact format:
    [
      {{"section_title": "Section Name", "brief_description": "What this section covers based on the prompt."}}
    ]
    Requirements:
    {json.dumps(requirements_json)}
    Original Assignment Text:
    {extracted_text}
    """
    try:
        response = client.models.generate_content(
            model=TARGET_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2
            )
        )
        print("✅ Module 2 Output (Structured Outline Generated!)")
        outline = json.loads(response.text)
        generate_document(requirements_json, outline, original_filename)
    except Exception as e:
        print(f"⚠️ Module 2 API Error: {e}")

def analyze_with_gemini(extracted_text, original_filename):
    print(f"\n🧠 Sending {original_filename} to {TARGET_MODEL} for requirement analysis...")
    prompt = f"""
    You are an AI Requirement Analyst. Based on the document text, extract the following:
    1. project_type (string)
    2. target_word_count (number)
    3. required_citations (number)
    4. core_topic (string)
    5. grading_criteria (An array of strings listing the exact categories the professor will grade on)
    Output this information STRICTLY as a JSON object.
    Document Text:
    {extracted_text}
    """
    try:
        response = client.models.generate_content(
            model=TARGET_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1
            )
        )
        print("✅ Module 1 Output (Requirements Extracted!)")
        parsed_requirements = json.loads(response.text)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_filename = f"DEBUG_{os.path.splitext(original_filename)[0]}_{timestamp}.txt"
        log_path = os.path.join(LOGS_FOLDER, log_filename)
        
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(f"=== DEBUG LOG FOR: {original_filename} ===\n")
            f.write(json.dumps(parsed_requirements, indent=2))
            f.write("\n\n=== RAW TEXT EXTRACTED ===\n")
            f.write(extracted_text)
            
        generate_outline(parsed_requirements, extracted_text, original_filename)
    except Exception as e:
        print(f"⚠️ API Error: {e}")

class InboundFileHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return
        file_path = event.src_path
        filename = os.path.basename(file_path)
        
        if filename.startswith('~$') or filename.startswith('.'):
            return
            
        print(f"\n📥 New requirement file detected: {filename}")
        time.sleep(2) 
        extracted_text = extract_text(file_path)
        if extracted_text:
            analyze_with_gemini(extracted_text, filename)

if __name__ == "__main__":
    os.makedirs(INBOUND_FOLDER, exist_ok=True)
    os.makedirs(OUTBOUND_FOLDER, exist_ok=True) 
    os.makedirs(LOGS_FOLDER, exist_ok=True) 
    
    event_handler = InboundFileHandler()
    observer = Observer()
    observer.schedule(event_handler, path=INBOUND_FOLDER, recursive=False)
    
    print(f"👀 AI Delivery System Online.")
    print(f"📂 Watching {INBOUND_FOLDER} for new assignments...")
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down orchestrator...")
        observer.stop()
    observer.join()