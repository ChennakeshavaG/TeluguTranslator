import os
import sys
import time
import asyncio
import textwrap
import shutil
import socket
import fitz  # PyMuPDF
import edge_tts
from google import genai
import config


def check_connectivity(host="8.8.8.8", port=53, timeout=3):
    """
    Checks for internet connectivity by attempting to connect to Google DNS.
    """
    try:
        socket.setdefaulttimeout(timeout)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((host, port))
        return True
    except socket.error as ex:
        print(f"[!] Connectivity Check Failed: {ex}")
        return False

def get_client(api_key):
    return genai.Client(api_key=api_key)

def find_best_model(client):
    print("[*] Detecting available models...")
    try:
        models = list(client.models.list())
        valid_models = [m.name for m in models if 'generateContent' in m.supported_actions]
        
        # Prioritize Flash as it is the current standard for Multimodal
        flash_models = [m for m in valid_models if 'flash' in m and 'gemini' in m]
        
        selected_model = None
        if flash_models: selected_model = flash_models[0] 
        elif valid_models: selected_model = valid_models[0]
            
        if selected_model:
            clean_name = selected_model.replace("models/", "")
            print(f"    [+] Auto-selected Model: {clean_name}")
            return clean_name
        else:
            print("[!] Error: No valid Gemini models found.")
            sys.exit(1)
    except Exception as e:
        print(f"[!] Error listing models: {e}")
        return "gemini-1.5-flash"

def list_available_models(api_key):
    client = get_client(api_key)
    try:
        models = list(client.models.list())
        # Filter for generateContent models
        valid_models = [m.name.replace("models/", "") for m in models if 'generateContent' in m.supported_actions]
        return valid_models
    except Exception as e:
        # Re-raise to be caught by GUI
        raise e

async def _edge_tts_async(text, output_file):
    communicate = edge_tts.Communicate(text, config.VOICE)
    await communicate.save(output_file)

def generate_audio_edge(text, output_file):
    try:
        asyncio.run(_edge_tts_async(text, output_file))
        return True
    except Exception as e:
        print(f"    [!] EdgeTTS Error: {e}")
        return False

def create_temp_pdf_batch(source_doc, start_idx, end_idx, output_path):
    new_doc = fitz.open()
    new_doc.insert_pdf(source_doc, from_page=start_idx, to_page=end_idx)
    new_doc.save(output_path)
    new_doc.close()

def get_gemini_translation(client, model_name, contents):
    for attempt in range(1, 4):
        try:
            print(f"    -> Sending to Gemini (Try {attempt})...")
            response = client.models.generate_content(model=model_name, contents=contents)
            return response.text.strip()
        except Exception as e:
            if "429" in str(e) or "RESOURCE" in str(e):
                print(f"    [!] Rate Limit. Waiting 30s...")
                time.sleep(30 * attempt)
            else:
                print(f"    [!] API Error: {e}")
                return None
    return None

# --- MAIN WORKER ---

def run_processing_task(source_path, api_key, callback_done, model_name=None):
    """
    The main logic function called by the GUI thread.
    """
    try:
        overall_start_time = time.time()
        
        if not check_connectivity():
             print("[!] Warning: No internet connection detected. API calls may fail.")

        if not api_key.strip():
            print("[!] Error: API Key is empty.")
            return

        client = get_client(api_key)
        
        if not model_name:
            model_name = find_best_model(client)
        else:
            print(f"[*] Using selected model: {model_name}")

        base_name = os.path.splitext(os.path.basename(source_path))[0]
        ext = os.path.splitext(source_path)[1].lower()
        
        # New Output Structure
        output_dir_root = os.path.join(os.path.dirname(source_path), f"{base_name}_telugu_translated")
        if os.path.exists(output_dir_root):
            print(f"[*] Cleaning up existing directory: {output_dir_root}")
            shutil.rmtree(output_dir_root)
        if not os.path.exists(output_dir_root):
            os.makedirs(output_dir_root)
            
        output_audio_merged = os.path.join(output_dir_root, f"{base_name}.mp3")

        # Prepare Batches
        batches = []
        if ext == '.pdf':
            print(f"[*] Detected PDF. Using Vision Mode (Images + Layouts)...")
            src_doc = fitz.open(source_path)
            total_pages = len(src_doc)
            
            for i in range(0, total_pages, config.BATCH_SIZE):
                start = i
                end = min(i + config.BATCH_SIZE - 1, total_pages - 1)
                batches.append({
                    'type': 'pdf',
                    'doc_ref': src_doc,
                    'start': start,
                    'end': end,
                    'label': f"{start+1}-{end+1}"
                })    
        elif ext == '.txt':
            print(f"[*] Detected Text File. Using Text Batching Mode...")
            with open(source_path, 'r', encoding='utf-8') as f:
                full_text = f.read()
        
            if full_text.strip():
                chunks = textwrap.wrap(full_text, config.TXT_CHUNK_SIZE, break_long_words=False, replace_whitespace=False)
                for i, chunk in enumerate(chunks):
                    batches.append({
                        'type': 'txt',
                        'text': chunk,
                        'label': f"Part {i+1}"
                    })
        else:
            callback_done(False, "Unsupported file format. Use .pdf or .txt")
            return

        audio_files = []
        # Process Loop
        for b in batches:
            batch_start_time = time.time()
            label = b['label']
            print(f"\n[*] Processing Batch [{label}]")
            
            # Create Batch Directory
            batch_dir = os.path.join(output_dir_root, f"batch_{label}")
            if not os.path.exists(batch_dir):
                os.makedirs(batch_dir)
            
            batch_transcript_path = os.path.join(batch_dir, "transcript.txt")
            batch_audio_path = os.path.join(batch_dir, "audio.mp3")
            
            translated_text = ""
            translation_start_time = time.time()
            if b['type'] == 'pdf':
                # Temp pdf for upload (can be in batch dir for cleanliness)
                temp_pdf = os.path.join(batch_dir, f"temp_source.pdf")
                create_temp_pdf_batch(b['doc_ref'], b['start'], b['end'], temp_pdf)
                try:
                    file_ref = client.files.upload(file=temp_pdf)
                    prompt = f"""
                        You are an expert translator. Translate this PDF section (Pages {label}) into formal Telugu.
                        CRITICAL INSTRUCTIONS:
                        1. **Visuals:** If you see images/charts, include a brief description in Telugu.
                        2. **Structure:** Preserve the logical flow.
                        3. **Punctuation:** End every sentence with a full stop (.) for audio purposes.
                        4. **Output:** Return ONLY the Telugu translation.
                    """
                    translated_text = get_gemini_translation(client, model_name, [file_ref, prompt])
                except Exception as e:
                    print(f" [Upload Failed: {e}]")
                    callback_done(False, str(e))
                    return

                if os.path.exists(temp_pdf): os.remove(temp_pdf)

            elif b['type'] == 'txt':
                prompt = f"""
                    Translate this text chunk ({label}) into formal Telugu.
                    INSTRUCTIONS:
                    1. **Tone:** Formal, educational.
                    2. **Structure:** Preserve the logical flow.
                    3. **Punctuation:** End every sentence with a full stop (.) for audio purposes.
                    4. **Output:** Return ONLY the Telugu translation.
                    
                    TEXT:
                    {b['text']}
                    """
                translated_text = get_gemini_translation(client, model_name, [prompt])
            
            print(f"    -> Gemini translated text in {time.time() - translation_start_time:.2f}s")
            audio_generation_time = time.time()
            if translated_text:
                  # Save Batch Transcript
                with open(batch_transcript_path, 'w', encoding='utf-8') as tf:
                    tf.write(translated_text)
            
                spoken_header = f"Section {label}.\n" if b['type'] == 'txt' else f"Pages {label}.\n"
                final_spoken_text = spoken_header + translated_text    

                print("    -> Generating Audio...")
                if generate_audio_edge(final_spoken_text, batch_audio_path):
                    audio_files.append(batch_audio_path)
                    print(f"    -> EdgeTTS generated audio in {time.time() - audio_generation_time:.2f}s")
                    if b != batches[-1]: # Don't sleep after last batch
                        print(f"    -> Cooldown {config.BATCH_COOLDOWN}s...")
                        time.sleep(config.BATCH_COOLDOWN)
                else:
                    print(f"    -> [Translation Failed] for Batch [{label}]")
            
            print(f"    -> Batch [{label}] Finished in {time.time() - batch_start_time:.2f}s")

        # Merge
        if audio_files:
            print(f"[*] Merging {len(audio_files)} files...")
            with open(output_audio_merged, 'wb') as outfile:
                for fname in audio_files:
                    with open(fname, 'rb') as infile:
                        outfile.write(infile.read())
            
            total_duration = time.time() - overall_start_time
            print(f"\n[✓] SUCCESS!\nSaved: {output_audio_merged}")
            print(f"[!] Total Execution Time: {total_duration:.2f}s")
            callback_done(True, output_audio_merged)
        else:
            print("\n[!] Failed to generate any audio.")
            callback_done(False, None)

    except Exception as e:
        print(f"\n[CRITICAL ERROR] {e}")
        callback_done(False, str(e))