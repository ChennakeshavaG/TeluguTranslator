# gui.py
import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox, ttk
import threading
import sys
import os
import config
import backend

class TextRedirector(object):
    """Redirects print() statements to the GUI text box."""
    def __init__(self, widget):
        self.widget = widget

    def write(self, str):
        # Widget is always normal now, just insert
        self.widget.insert(tk.END, str)
        self.widget.see(tk.END)

    def flush(self):
        pass

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Telugu Audio Translator (Gemini + EdgeTTS)")
        self.root.geometry("700x650")
        self.root.minsize(500, 500)
        
        self.root.minsize(500, 500)
        
        # Check Connectivity (Async)
        self.check_connectivity_async()
        
        # --- Keyboard Shortcuts ---
        self.root.bind('<Command-o>', lambda e: self.select_file())
        self.root.bind('<Control-o>', lambda e: self.select_file())
        self.root.bind('<Command-Return>', lambda e: self.start_thread())
        self.root.bind('<Control-Return>', lambda e: self.start_thread())
        self.root.bind('<Command-q>', lambda e: self.root.quit())
        self.root.bind('<Control-q>', lambda e: self.root.quit())
        
        # --- Layout Containers ---
        # Top Container (Inputs)
        top_frame = ttk.Frame(root, padding="20 20 20 10")
        top_frame.pack(fill=tk.X)
        
        # API Key Section
        api_frame = ttk.LabelFrame(top_frame, text="1. API Configuration", padding="10")
        api_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(api_frame, text="Google API Key:").pack(side=tk.LEFT)
        self.api_entry = tk.Entry(api_frame, show="*")
        self.api_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10)
        # Bind Paste to strip whitespace
        self.api_entry.bind("<<Paste>>", self._on_paste_api_key)
        
        self.btn_fetch = tk.Button(api_frame, text="Fetch Models", command=self.fetch_models)
        self.btn_fetch.pack(side=tk.LEFT)
        
        # Model Selection
        model_frame = ttk.LabelFrame(top_frame, text="2. Model Selection", padding="10")
        model_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(model_frame, text="Select Model:").pack(side=tk.LEFT)
        self.model_combo = ttk.Combobox(model_frame, state="readonly")
        self.model_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10)
        self.model_combo.set("Auto-Detect (Default)")
        
        # Load key if exists
        if os.path.exists(config.KEY_FILE):
            with open(config.KEY_FILE, "r") as f:
                self.api_entry.insert(0, f.read().strip())

        # File Selection
        file_frame = ttk.LabelFrame(top_frame, text="3. Choose file", padding="10")
        file_frame.pack(fill=tk.X, pady=5)
        
        self.file_path = tk.StringVar()
        self.btn_file = tk.Button(file_frame, text="Select PDF or TXT (Cmd+O)", command=self.select_file, takefocus=1)
        self.btn_file.pack(side=tk.LEFT)
        
        # Accessible File Display (Read-only Entry instead of Label)
        self.ent_file = tk.Entry(file_frame, textvariable=self.file_path, state='readonly', fg="black", width=40)
        self.ent_file.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10)

        # Action Button
        self.btn_start = tk.Button(top_frame, text="START PROCESSING (Cmd+Enter)", command=self.start_thread, font=("Arial", 11, "bold"), pady=5)
        self.btn_start.pack(fill=tk.X, pady=(10, 0))

        # Bottom Container (Logs)
        log_frame = ttk.LabelFrame(root, text="4. Process Logs", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        
        self.log_area = scrolledtext.ScrolledText(log_frame, state='normal', font=("Menlo", 10))
        self.log_area.pack(fill=tk.BOTH, expand=True)
        self.log_area.bind("<Key>", self._on_log_key)
        
        # Redirect stdout
        sys.stdout = TextRedirector(self.log_area)
        
        # Set Initial Focus
        self.api_entry.focus_set()

    def _on_paste_api_key(self, event):
        """Handle paste event to strip whitespace from API Key."""
        try:
            # Get clipboard text
            text = event.widget.clipboard_get()
            # Strip whitespace
            text = text.strip()
            # Insert at current position
            event.widget.insert(tk.INSERT, text)
            # Prevent default paste behavior (which would paste unstripped text)
            return "break"
        except tk.TclError:
            pass # Clipboard empty or unavailable

    def _on_log_key(self, event):
        """
        Makes the log area read-only while keeping it focusable.
        Allows Navigation (Arrows, PageUp/Down, Home, End) and Copy.
        """
        # Allow Tab (Focus Traversal) - CRITICAL
        if event.keysym == "Tab":
            return None

        # Allow Navigation Keys
        if event.keysym in ("Up", "Down", "Left", "Right", "Home", "End", "Prior", "Next"):
            return None
            
        # Allow Copy (Cmd+C / Ctrl+C) - Checking state is complex cross-platform, 
        # but standard copy binding usually fires on the KeyPress event anyway.
        # We just want to block modification.
        
        # Block Modifying Keys
        if event.keysym in ("BackSpace", "Delete", "Return"):
            return "break"
            
        # Block Typing (Printable Chars) and non-control
        if event.char and len(event.char) > 0 and ord(event.char) >= 32:
             # Check for modifiers (Cmd/Ctrl) to allow shortcuts like Ctrl+C
             # If a modifier is held, allow it (simplistic approach for Copy/Select All)
             # State 4 is Control (Windows/Linux), 8 is Command (Mac) hopefully.
             # Actually, just blocking "simple typing" is enough.
             # If Ctrl is held, event.char might still be 'c' (ord 99).
             # Let's rely on the fact that we return 'break' only for bare keys.
             is_ctrl_cmd = (event.state & 4) or (event.state & 8) 
             if not is_ctrl_cmd:
                 return "break"

        return None

    def fetch_models(self):
        key = self.api_entry.get().strip()  # Ensure strip here too
        if not key:
            messagebox.showwarning("Warning", "Please enter API Key first.")
            self.api_entry.focus_set()
            return
            
        self.btn_fetch.config(state=tk.DISABLED, text="Fetching...")
        
        def _fetch():
            try:
                models = backend.list_available_models(key)
                self.root.after(0, lambda: self._update_models(models))
            except Exception as e:
                self.root.after(0, lambda e=e: messagebox.showerror("Error", str(e)))
            finally:
                self.root.after(0, lambda: self.btn_fetch.config(state=tk.NORMAL, text="Fetch Models"))
        
        threading.Thread(target=_fetch, daemon=True).start()

    def _update_models(self, models):
        if models:
            self.model_combo['values'] = models
            self.model_combo.current(0)
            messagebox.showinfo("Success", f"Found {len(models)} models.")
            self.model_combo.focus_set()
        else:
            messagebox.showwarning("Warning", "No models found or API key invalid.")

    def select_file(self):
        file = filedialog.askopenfilename(filetypes=[("PDF & TXT", "*.pdf;*.txt")])
        if file:
            self.file_path.set(file) # Update StringVar
            # self.ent_file is linked to self.file_path, so it updates automatically
            # Move focus to Start button for workflow efficiency
            self.btn_start.focus_set()

    def start_thread(self):
        path = self.file_path.get()
        key = self.api_entry.get().strip() # Ensure strip here too
        
        if not path:
            messagebox.showwarning("Warning", "Please select a file first.")
            self.btn_file.focus_set()
            return
        if not key:
            messagebox.showwarning("Warning", "Please enter your API Key.")
            self.api_entry.focus_set()
            return
        
        model_selection = self.model_combo.get()
        model_name = None
        if model_selection and "Auto-Detect" not in model_selection:
            model_name = model_selection

        self.btn_start.config(state=tk.DISABLED, text="Processing... (Do not close)")
        
        # Run in thread
        t = threading.Thread(target=backend.run_processing_task, args=(path, key, self.on_complete, model_name))
        t.start()


    def check_connectivity_async(self):
        def _check():
            if not backend.check_connectivity():
                # Use self.root.after so it runs on main thread
                self.root.after(0, lambda: messagebox.showwarning("No Internet", "No internet connection detected.\nThe application requires internet access to function."))
        
        threading.Thread(target=_check, daemon=True).start()

    def on_complete(self, success, result):
        self.btn_start.config(state=tk.NORMAL, text="START PROCESSING")
        if success:
            messagebox.showinfo("Success", f"Processing Complete!\nSaved to: {os.path.basename(result)}")
        else:
            if result: # If result contains an error message
                messagebox.showerror("Error", result)