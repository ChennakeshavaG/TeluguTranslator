# Telugu Audio Translator (Gemini + EdgeTTS)

A Python application that translates PDF or Text documents into Telugu and converts them into spoken audio (MP3). It uses **Google Gemini** for high-quality translation and **EdgeTTS** for natural-sounding speech synthesis.

## Features

-   **Multi-Format Support**: Accepts `.pdf` (Vision Mode) and `.txt` files.
-   **Batch Processing**: Breaks large documents into manageable chunks.
-   **Structured Output**:
    -   Creates a dedicated folder for each translated project.
    -   Saves individual audio/transcript segments in `batch_X` subfolders.
    -   **Merged Output**: Automatically combines all audio segments into a single MP3 file.
-   **High-Quality Audio**: Uses Microsoft Edge's neural text-to-speech.
-   **Smart Translation**: Gemini handles context, descriptions for images in PDFs, and inserts punctuation for better audio flow.
-   **Accessibility & UI**:
    -   **Responsive Design**: Resizes to fit any screen.
    -   **Screen Reader Friendly**: Focus management, logical tab order, and read-only inputs.
    -   **Keyboard Shortcuts**:
        -   `Cmd/Ctrl + O`: Open File
        -   `Cmd/Ctrl + Enter`: Start Processing
        -   `Cmd/Ctrl + Q`: Quit
-   **Robustness**:
    -   Auto-retry on API failure.
    -   Non-blocking internet connectivity checks.

## Requirements

-   Python 3.10+
-   Google Gemini API Key

## How to Get a Google Gemini API Key

1.  **Visit Google AI Studio**: Go to [aistudio.google.com](https://aistudio.google.com/) and sign in.
2.  **Get API Key**: Click on the **"Get API key"** button on the left sidebar.
3.  **Create Project & Key**:
    *   Click **"Create API key"**.
    *   **Note**: A Google Cloud Project is required. Check for Projects section on your left, click on it and select "New Project".
    *   Select **"Create API key in new project"**. This allows Google to automatically create the project and the key for you in one step.
4.  **Copy**: Copy the generated key string (starts with `AIza...`) and paste it into the application.
    *   *The free tier is generous and sufficient for personal use unless you use it extensively.*

## Setup

1.  **Clone the repository** (or unzip source).
2.  **Create a Virtual Environment** (Recommended):
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate  # Mac/Linux
    # .venv\Scripts\activate   # Windows
    ```
3.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## Running the Application

To start the GUI:
```bash
python main.py
```

1.  Enter your **Google API Key**
2.  Click **Fetch Models** to verify connection and select a model (defaults to Auto-Detect).
3.  **Select a File** (.pdf or .txt).
4.  Click **START PROCESSING**.

## Building Standalone Executables

You can package the application into a standalone `.app` (Mac) or `.exe` (Windows) using the included build script.

### Prerequisites
```bash
pip install pyinstaller
```

### Build Command
Run the following command on the target OS (run on Mac for Mac app, on Windows for Windows exe):
```bash
python build_app.py
```

-   **Output**: The executable will be created in the `dist/` folder.
    -   Mac: `dist/TeluguTranslator.app`
    -   Windows: `dist/TeluguTranslator.exe`

## Troubleshooting

-   **No Internet**: Check your connection. The app requires internet for Gemini and EdgeTTS.
-   **API Key Error**: Ensure your key is valid and has "Generative Language API" enabled in Google Cloud Console.
-   **Audio Generation Failed**: Occasionally EdgeTTS may time out. The application logs will show specific errors.
