import PyInstaller.__main__
import sys
import os
import shutil

def build():
    # Define the application name
    app_name = "TeluguTranslator"
    
    # Common arguments for PyInstaller
    args = [
        'main.py',                      # Entry point
        f'--name={app_name}',           # Name of the executable
        '--windowed',                   # No console window
        '--noconfirm',                  # Overwrite output directory
        '--clean',                      # Clean cache
        # '--onefile',                  # Single file executable (optional, keeping directory for now for speed)
        '--collect-all=edge_tts',       # Collect dependencies that might be missed
    ]
    
    # OS specific adjustments
    if sys.platform == "darwin":
        # macOS specific
        # Removed universal2 to avoid "not a fat binary" error on single-arch python installs
        pass
    elif sys.platform == "win32":
        # Windows specific
        pass

    print(f"Building {app_name} for {sys.platform}...")
    
    # Run PyInstaller
    PyInstaller.__main__.run(args)
    
    print("\n" + "="*30)
    print("Build Complete!")
    print(f"Executable location: dist/{app_name}")
    print("="*30)

if __name__ == "__main__":
    # Ensure dependencies are installed
    # normally handled by requirements.txt, but good to know
    build()
