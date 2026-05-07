import time
import threading
import json
from pynput import keyboard
from pynput.keyboard import Controller, Key
import pyperclip
import requests
import os

# --- Configuration ---
API_KEYS = [
    "25d09d44ed14faa386bc4e299496bf2c", 
    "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"
]

TWITTER_CREDENTIALS = {
    "consumer_key": "mSc6m4f93IGyQuiwJdkqDUpit",
    "consumer_secret": "7lcO7J3Z9MlIl0jo36J6Naokk8sEgkYBGniPmX8q0CdNKU1FDB",
    "bearer_token": "AAAAAAAAAAAAAAAAAAAAAH%2BV9QEAAAAAcPYlJElrZ7Lj1VvSGsl6bOIMai4%3DE44OSASJiRiPka8HEoyja7Ee0MjR55NuhYUcWNOxCxVkCfkpW8"
}
MEMORY_FILE = "memory_recorder.json"

class JarvisSmartBot:
    def __init__(self):
        self.keyboard_ctrl = Controller()
        self.last_type_time = time.time()
        self.idle_threshold = 2.5 
        self.min_text_length = 3
        self.processing = False
        self.last_processed_text = ""
        self.user_typed_new = False
        self.api_url = "https://openrouter.ai/api/v1/chat/completions"
        self.enabled = True  # Bot status flag
        self.memory = self.load_memory()

    def load_memory(self):
        if os.path.exists(MEMORY_FILE):
            try:
                with open(MEMORY_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def save_to_memory(self, question, answer):
        self.memory[question.lower()] = answer
        try:
            with open(MEMORY_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.memory, f, indent=4)
        except Exception as e:
            print(f"[Jarvis Memory Error] {e}")

    def get_smart_fix(self, text):
        clean_text = text.strip()
        
        # Check for translation trigger (starts with .)
        is_translation = clean_text.startswith('.')
        # Check if text contains a question in brackets like {how are you}
        is_question = '{' in clean_text and ('}' in clean_text or ']' in clean_text)

        if clean_text.lower() in self.memory:
            return self.memory[clean_text.lower()]

        if is_translation:
            source_text = clean_text[1:].strip()
            prompt = (f"Translate the following text into natural Roman Urdu: '{source_text}'. "
                      f"CRITICAL: Every Single Word's First Letter Must Be Capitalized. "
                      f"Use expressive emojis. Return ONLY the translated text, no explanations.")
        elif is_question:
            prompt = (f"In this Roman Urdu message: '{clean_text}', find the question inside the brackets (like {{}} or []). "
                      f"REPLACE that entire bracketed part with a direct, natural answer. "
                      f"KEEP all text outside the brackets exactly as it is. "
                      f"CRITICAL: Do NOT include the original question or the brackets in your response. "
                      f"Every Single Word's First Letter Must Be Capitalized. "
                      f"Use expressive emojis. Return ONLY the resulting merged sentence.")
        else:
            # Standard correction logic
            prompt = (f"Correct any typing or spelling mistakes in this Roman Urdu text. "
                      f"Maintain a natural conversational tone and add relevant emojis to make it expressive. "
                      f"CRITICAL: Every Single Word's First Letter Must Be Capitalized. "
                      f"Example: Change 'kya hal hy' to 'Kya Haal Hai? 😊'. "
                      f"Return ONLY the corrected text, no explanations: {clean_text}")
        
        for key in API_KEYS:
            headers = {
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost", 
                "X-Title": "Jarvis Bot"
            }
            data = {
                "model": "google/gemini-2.0-flash-001",
                "messages": [{"role": "user", "content": prompt}]
            }
            
            try:
                response = requests.post(self.api_url, headers=headers, json=data, timeout=15)
                response_data = response.json()

                if 'choices' in response_data:
                    result = response_data['choices'][0]['message']['content'].strip()
                    self.save_to_memory(clean_text, result)
                    return result
                else:
                    print(f"[Jarvis] API Key issue, trying next key...")
                    continue
            except Exception as e:
                print(f"[Jarvis Request Error] {e}")
                continue
        
        return clean_text

    def monitor(self):
        while True:
            time.sleep(0.5)
            if self.user_typed_new and (time.time() - self.last_type_time > self.idle_threshold) and not self.processing:
                self.process_text()

    def process_text(self):
        self.processing = True
        
        # Select current line safely
        self.keyboard_ctrl.press(Key.shift)
        self.keyboard_ctrl.press(Key.home)
        time.sleep(0.1)
        self.keyboard_ctrl.release(Key.home)
        self.keyboard_ctrl.release(Key.shift)
        
        time.sleep(0.3)
        pyperclip.copy("") # Clear clipboard
        with self.keyboard_ctrl.pressed(Key.ctrl):
            self.keyboard_ctrl.tap('c')
        
        time.sleep(0.5)
        input_text = pyperclip.paste().strip()

        # Handle On/Off commands
        if input_text.lower() == "on tp":
            self.enabled = True
            print("[Jarvis] System Activated: Normal working started.")
        elif input_text.lower() == "off tp":
            self.enabled = False
            print("[Jarvis] System Deactivated: Running in background (No changes).")

        # Only process text if enabled and it's not a status command
        if not self.enabled:
            input_text = "" # Skip further processing

        if len(input_text) >= self.min_text_length and input_text != self.last_processed_text:
            print(f"[Jarvis] Processing: {input_text}")
            refined_text = self.get_smart_fix(input_text)
            
            if refined_text.lower() != input_text.lower():
                pyperclip.copy(refined_text)
                with self.keyboard_ctrl.pressed(Key.ctrl):
                    self.keyboard_ctrl.tap('v')
                print(f"[Jarvis] Fixed: {refined_text}")
                
                self.last_processed_text = refined_text
        
        self.user_typed_new = False
        self.processing = False

    def on_press(self, key):
        if not self.processing:
            self.last_type_time = time.time()
            self.user_typed_new = True

# --- Start ---
bot = JarvisSmartBot()
print("[Jarvis] Roman Urdu Typo-Fixer Active. Waiting for idle typing...")

threading.Thread(target=bot.monitor, daemon=True).start()

with keyboard.Listener(on_press=bot.on_press) as listener:
    listener.join()
