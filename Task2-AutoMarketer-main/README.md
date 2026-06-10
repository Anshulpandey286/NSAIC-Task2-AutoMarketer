# AdCraft AI: Automated Content Orchestration Dashboard

Welcome to **AdCraft AI**, an upgraded, resilient, and intelligent marketing campaign generation suite developed by **Anshul Pandey**. This system automatically ingests any website or landing page URL and synthesizes a tailor-made digital campaign, including multi-platform copy (LinkedIn, Instagram, X/Twitter, or General Ads), brand tone analysis, target colors, and custom visual graphics.

This version features **true real-time progress logging via Server-Sent Events (SSE)**, **interactive copy refinement powered by Gemini**, **multiple visual layout templates for offline rendering**, and a **searchable, filterable gallery** with deletion capabilities.

---

## Upgraded Architecture & Data Flow

```mermaid
graph TD
    URL[Input Landing Page] --> Scrape[Resilient scraper.py]
    Scrape -->|Scrapes Text & Logo Icon| LLM[Chained llm.py Synthesis]
    Scrape -->|Blocked / Heuristic Fallback| Scrape_Fall[Domain & Path Heuristics] --> LLM
    
    LLM -->|Extracts Tone, Caption & Brand Colors| Visual[image_generator.py Engine]
    LLM -->|API Offline Fallback| LLM_Fall[Rule-based Templates] --> Visual
    
    Visual -->|HF API Stable Diffusion| Output[Save Campaign & metadata.json]
    Visual -->|Local Fallback Renderer| Pillow_Templates{Pillow Layout Templates}
    
    Pillow_Templates -->|glass| Glass_Layout[Glassmorphic Card Layout] --> Output
    Pillow_Templates -->|minimal| Minimal_Layout[Minimalist Edge Accent Layout] --> Output
    Pillow_Templates -->|quote| Quote_Layout[Bold Quotation Post Layout] --> Output
    
    subgraph Real-Time Dashboard & Interaction
        Output --> Focus[Focus Campaign Panel]
        Focus --> Theme[Adapts UI Colors to Brand Hex]
        Focus --> Refine[Interactive Refinement Input] -->|Refine Click| API_Refine[/api/refine_caption]
        API_Refine -->|Rewrites Copy & Updates Pillow Visual| Focus
        Focus --> Edit[Edit Prompt Textarea] -->|Regenerate Click| API_Regen[/api/regenerate_image]
        API_Regen --> Visual
    end
    
    subgraph Campaigns Gallery Management
        Output --> Gallery[Gallery Grid]
        Gallery --> Filter[Search & Platform Filters]
        Gallery --> Delete[Delete Campaign from Disk] -->|Triggers DELETE Route| API_Delete[/api/campaigns/<id>]
    end
```

### Core Pipeline Components
1. **Resilient Scraper (`scraper.py`)**: Rotates User-Agents, extracts metadata description, OpenGraph tags, favicon/apple-touch-icons, and falls back to heuristic domain parsing if blocked. Annotated with Python type hints.
2. **Generative Copywriting Synthesizer (`llm.py`)**: Utilizes Google Gemini (`gemini-2.5-flash`) to analyze brand tone, write platform-optimized copy, and select brand primary/secondary colors. Includes the `refine_caption_with_llm` endpoint for user-guided copy refinements.
3. **Adaptive Visual Artist (`image_generator.py`)**: Features a **Google Font auto-downloader** that retrieves premium *Outfit-Bold* and *Inter-Regular* fonts directly from jsDelivr Fontsource CDN to guarantee matching layouts on any OS. Renders three design templates:
   - **`glass`**: Clear modern glassmorphic card on vibrant gradients.
   - **`minimal`**: Left-aligned, high-contrast, glowing vertical accent bar design.
   - **`quote`**: Typographical social quote layout with quotes overlaying centered bold text.
4. **Flask Web Server (`app.py` & `templates/index.html`)**: Orchestrates the UI. Uses multithreading and queues to stream real-time progress events over **Server-Sent Events (SSE)**.

---

## Dynamic Personalization & Custom Features

This iteration implements the following enhancements:
* **True Real-time Logging**: Replaced artificial UI timer delays with a streaming Server-Sent Events endpoint (`/api/generate/stream`) that streams the active pipeline status from the backend thread.
* **Interactive Copy Refinement**: Directly refine the generated caption (e.g. *"make it more professional"*, *"translate to Spanish"*) using an LLM input. The backend automatically updates the caption and redraws the local Pillow graphic.
* **Visual Theme Templates**: Toggle between `glass`, `minimal`, and `quote` templates to customize the style of fallback graphic assets.
* **Cross-Platform Google Fonts**: Solves text rendering inconsistencies by programmatically downloading and caching Outfit and Inter font files locally.
* **Campaign Gallery Search, Filter & Deletion**: Instantly filter campaigns by name/domain, filter by target platform, or delete campaign folders directly from disk using inline trash controls.

---

## Setup & Installation

### 1. Prerequisites
- Python 3.9+ installed on your system.

### 2. Set Up Virtual Environment & Install Dependencies
Navigate to the project directory and run:

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Install required dependencies
pip install -r requirements.txt
```

### 3. API Credentials
Create or edit the `.env` file in the root directory:

```ini
GEMINI_API_KEY="your-gemini-api-key"
HF_API_TOKEN="your-huggingface-api-token"
```
*Note: If no API keys are configured, the pipeline will still execute successfully and output high-quality results using local rule-based generators and Pillow.*

---

## How to Use

### 1. Command Line Interface (CLI)
Generate campaigns directly via terminal arguments:

```bash
# General run (uses default 'glass' template)
.\.venv\Scripts\python.exe main.py --url https://github.com

# Run for LinkedIn with product launch objective using the 'minimal' template
.\.venv\Scripts\python.exe main.py -u https://apple.com -p linkedin -g launch -t minimal

# Run for Twitter with a special promo objective using the 'quote' template
.\.venv\Scripts\python.exe main.py -u https://tesla.com -p twitter -g promo -t quote -o my_marketing_runs
```

### 2. Campaign Dashboard (GUI)
Launch the Flask server:

```bash
.\.venv\Scripts\python.exe app.py
```
Open **`http://localhost:5000`** in your browser:
1. Enter a landing page URL.
2. Select your **Target Platform**, **Campaign Goal**, and **Visual Theme**.
3. Click **Generate Campaign** to view real-time log events.
4. Select cards in the **Generated Campaigns Gallery** to focused-view details, search by domain, filter by social platform, or delete campaigns.
5. In the focus panel, type copy refinement instructions (e.g., *"translate to French"* or *"add emojis"*) and click **Refining** to update assets instantly.
