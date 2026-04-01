import os
import time
import json
import urllib.request
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import fitz 
import docx

WORKSPACE_DIR = r"C:\Projects\StudyBuddy\DocumentGeneration\AI_Delivery_Workspace"
INBOUND_FOLDER = os.path.join(WORKSPACE_DIR, "Inbound")

def extract_text(file_path):
    """Safely extracts text AND tables while preserving document structure."""
    ext = os.path.splitext(file_path)[1].lower()
    text = ""
    try:
        if ext == ".pdf":
            doc = fitz.open(file_path)
            for page in doc:
                text += page.get_text()
        elif ext in [".docx", ".doc"]:
            doc = docx.Document(file_path)
            # 1. Extract normal paragraphs
            for para in doc.paragraphs:
                if para.text.strip():
                    text += para.text + "\n"
            # 2. Extract tables (This captures the Rubric!)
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

# def generate_outline(requirements_json, extracted_text, original_filename):
    """MODULE 2: Takes requirements AND raw text to generate a structured outline."""
    print(f"\n📝 Waking up Ollama to build the document outline for {original_filename}...")
    
    prompt = (
        "You are an expert Content Architect. Based on the provided project requirements and the original assignment text, "
        "generate a comprehensive, section-by-section outline for the document. "
        "Ensure you include specific sections for every main question or grading criteria requested in the assignment text. "
        "You MUST return the outline STRICTLY as a JSON array of objects. Use this exact format:\n"
        "[\n"
        "  {\"section_title\": \"Introduction\", \"brief_description\": \"...\"},\n"
        "  {\"section_title\": \"Specific Assignment Question 1\", \"brief_description\": \"...\"}\n"
        "]\n\n"
        f"Requirements:\n{json.dumps(requirements_json)}\n\n"
        f"Original Assignment Text:\n{extracted_text}"
    )
    
    data = {
        "model": "llama3.2",
        "prompt": prompt,
        "stream": False,
        "format": "json" 
    }
    
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode("utf-8"))
            print("\n✅ Module 2 Output (Structured Outline):")
            
            outline = json.loads(result["response"])
            print(json.dumps(outline, indent=2))
            
            return outline
    except Exception as e:
        print(f"⚠️ Module 2 API Error: {e}")

def generate_outline(requirements_json, extracted_text, original_filename):
    """MODULE 2: Takes requirements AND raw text to generate a structured outline."""
    print(f"\n📝 Waking up Ollama to build the document outline for {original_filename}...")
    
    prompt = (
        "You are an expert Content Architect creating an outline for an academic assignment. "
        "Read the Original Assignment Text carefully. You MUST create a separate section in your outline for EVERY specific question, task, or bullet point requested by the professor. "
        "Do not just write an Introduction and Conclusion. Look for the specific tasks worth marks. "
        "Keep the grading criteria in mind for the content, but DO NOT use the grading criteria as JSON keys. "
        "You MUST return the outline STRICTLY as a valid JSON array of objects. Use this EXACT format and nothing else:\n"
        "[\n"
        "  {\"section_title\": \"Introduction\", \"brief_description\": \"Overview of the topic.\"},\n"
        "  {\"section_title\": \"Assignment Task 1 (e.g., Immediate Impacts)\", \"brief_description\": \"Detailed description of what this section covers based on the prompt.\"},\n"
        "  {\"section_title\": \"Assignment Task 2\", \"brief_description\": \"...\"}\n"
        "]\n\n"
        f"Requirements:\n{json.dumps(requirements_json)}\n\n"
        f"Original Assignment Text:\n{extracted_text}"
    )
    
    data = {
        "model": "llama3.2",
        "prompt": prompt,
        "stream": False,
        "format": "json" 
    }
    
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode("utf-8"))
            print("\n✅ Module 2 Output (Structured Outline):")
            
            outline = json.loads(result["response"])
            print(json.dumps(outline, indent=2))
            
            return outline
    except Exception as e:
        print(f"⚠️ Module 2 API Error: {e}")

def analyze_with_ollama(extracted_text, original_filename):
    """MODULE 1: Analyzes raw text to extract project requirements."""
    print(f"\n🧠 Sending {original_filename} to Ollama for requirement analysis...")
    
    prompt = (
        "You are an AI Requirement Analyst. Based on the document text, extract the following: "
        "1. project_type (string)\n"
        "2. target_word_count (number)\n"
        "3. required_citations (number)\n"
        "4. core_topic (string)\n"
        "5. grading_criteria (An array of strings listing the exact categories the professor will grade on, such as 'Content Understanding', 'Research', etc.)\n"
        "Output this information STRICTLY as a JSON object, with no other conversational text."
        f"\n\nDocument Text:\n{extracted_text}"
    )
    
    data = {
        "model": "llama3.2",
        "prompt": prompt,
        "stream": False,
        "format": "json"
    }
    
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode("utf-8"))
            print("\n✅ Module 1 Output (JSON Requirements):")
            
            parsed_requirements = json.loads(result["response"])
            print(json.dumps(parsed_requirements, indent=2))
            print(f"{extracted_text}")
            
            # ---> CHAINING: Pass BOTH the parsed JSON and the raw text to Module 2!
            generate_outline(parsed_requirements, extracted_text, original_filename)
            
    except Exception as e:
        print(f"⚠️ API Error: {e}")

class InboundFileHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return
        file_path = event.src_path
        filename = os.path.basename(file_path)
        print(f"\n📥 New requirement file detected: {filename}")
        time.sleep(2) 
        extracted_text = extract_text(file_path)
        if extracted_text:
            analyze_with_ollama(extracted_text, filename)

if __name__ == "__main__":
    os.makedirs(INBOUND_FOLDER, exist_ok=True)
    event_handler = InboundFileHandler()
    observer = Observer()
    observer.schedule(event_handler, path=INBOUND_FOLDER, recursive=False)
    
    print(f"👀 System Online. Watching {INBOUND_FOLDER} for new files...")
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down orchestrator...")
        observer.stop()
    observer.join()