import os
import time
import requests
import urllib3
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont

# Suppress insecure request warnings for environment fallback (e.g. self-signed cert blocks)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv()

HF_TOKEN = os.getenv("HF_API_TOKEN")

# Available SD models to fall back
MODEL_URLS = [
    "https://api-inference.huggingface.co/models/stabilityai/stable-diffusion-xl-base-1.0",
    "https://api-inference.huggingface.co/models/stabilityai/stable-diffusion-2-1",
    "https://api-inference.huggingface.co/models/runwayml/stable-diffusion-v1-5"
]

def hex_to_rgb(hex_str, default=(131, 56, 236)):
    """Convert hex string (e.g. #ff007f or ff007f) to RGB tuple."""
    if not hex_str:
        return default
    hex_str = hex_str.strip().lstrip('#')
    try:
        if len(hex_str) == 3:
            hex_str = ''.join([c*2 for c in hex_str])
        if len(hex_str) == 6:
            return int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16)
    except Exception:
        pass
    return default

def download_fonts_if_needed():
    """Download Outfit-Bold and Inter-Regular fonts if not already cached in local fonts folder."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    fonts_dir = os.path.join(script_dir, "fonts")
    os.makedirs(fonts_dir, exist_ok=True)
    
    fonts = {
        "Outfit-Bold.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/outfit@latest/latin-700-normal.ttf",
        "Inter-Regular.ttf": "https://cdn.jsdelivr.net/fontsource/fonts/inter@latest/latin-400-normal.ttf"
    }
    
    for font_name, url in fonts.items():
        font_path = os.path.join(fonts_dir, font_name)
        if not os.path.exists(font_path):
            print(f"[Info] Downloading font {font_name} from Google Fonts...")
            try:
                # Use requests to download
                response = requests.get(url, timeout=12)
                if response.status_code == 200:
                    with open(font_path, "wb") as f:
                        f.write(response.content)
                    print(f"[Success] Font {font_name} downloaded successfully.")
                else:
                    print(f"[Warning] Font download for {font_name} returned status code {response.status_code}.")
            except Exception as e:
                print(f"[Warning] Failed to download font {font_name}: {e}")

def generate_local_fallback_image(caption, title, output_path, primary_color=None, secondary_color=None, visual_template="glass"):
    """
    Programmatically creates a premium-looking marketing graphic
    using a curated gradient background and clean typography layout templates (glass, minimal, quote).
    Ensure zero-dependency offline rendering capability.
    """
    print(f"[Info] Generating a local premium graphic fallback using Pillow (template: {visual_template}, colors: {primary_color}, {secondary_color})...")
    width, height = 1024, 1024
    
    p_rgb = hex_to_rgb(primary_color, (131, 56, 236))  # Default purple
    s_rgb = hex_to_rgb(secondary_color, (0, 245, 212))  # Default cyan
    
    # 1. Create base gradient background (Vibrant Purple to Deep Indigo)
    base = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(base)
    
    # Darken colors slightly to keep background premium and not overly bright
    r1, g1, b1 = [int(c * 0.25) for c in p_rgb]
    r2, g2, b2 = [int(c * 0.45) for c in s_rgb]
    
    # Draw soft vertical gradient
    for y in range(height):
        ratio = y / height
        r = int(r1 + (r2 - r1) * ratio)
        g = int(g1 + (g2 - g1) * ratio)
        b = int(b1 + (b2 - b1) * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))
        
    # Draw a decorative modern geometric accent (glowing orb)
    overlay_orb = Image.new("RGBA", base.size, (0, 0, 0, 0))
    orb_draw = ImageDraw.Draw(overlay_orb)
    orb_draw.ellipse([600, -100, 1100, 400], fill=(p_rgb[0], p_rgb[1], p_rgb[2], 40))
    orb_draw.ellipse([-200, 700, 300, 1200], fill=(s_rgb[0], s_rgb[1], s_rgb[2], 40))
    
    # 2. Load high-quality system or downloaded fonts (failsafe logic)
    download_fonts_if_needed()
    script_dir = os.path.dirname(os.path.abspath(__file__))
    fonts_dir = os.path.join(script_dir, "fonts")
    
    title_font_paths = [
        os.path.join(fonts_dir, "Outfit-Bold.ttf"),
        "C:\\Windows\\Fonts\\SegoeUIb.ttf",   # Segoe UI Bold
        "C:\\Windows\\Fonts\\Arialbd.ttf",    # Arial Bold
        "C:\\Windows\\Fonts\\Calibrib.ttf"    # Calibri Bold
    ]
    
    body_font_paths = [
        os.path.join(fonts_dir, "Inter-Regular.ttf"),
        "C:\\Windows\\Fonts\\SegoeUI.ttf",    # Segoe UI Regular
        "C:\\Windows\\Fonts\\Arial.ttf",      # Arial Regular
        "C:\\Windows\\Fonts\\Calibri.ttf"     # Calibri Regular
    ]
    
    # Helper to load first available font or default
    def load_font(paths, size):
        for path in paths:
            if os.path.exists(path):
                try:
                    return ImageFont.truetype(path, size)
                except Exception:
                    continue
        return ImageFont.load_default()
        
    # Helper to get text width safely across Pillow versions
    def get_text_width(text, font):
        if hasattr(font, "getlength"):
            return font.getlength(text)
        elif hasattr(font, "getsize"):
            return font.getsize(text)[0]
        return len(text) * 10
        
    # Helper to get text height safely
    def get_text_height(text, font):
        if hasattr(font, "getbbox"):
            bbox = font.getbbox(text)
            return bbox[3] - bbox[1] if bbox else 24
        elif hasattr(font, "getsize"):
            return font.getsize(text)[1]
        return 24

    template = str(visual_template).lower()
    
    if template == "minimal":
        # Minimalist Accent Bar Layout
        img = Image.alpha_composite(base.convert("RGBA"), overlay_orb)
        final_draw = ImageDraw.Draw(img)
        
        title_font = load_font(title_font_paths, 52)
        body_font = load_font(body_font_paths, 32)
        cta_font = load_font(title_font_paths, 26)
        
        # Vertical glowing line on the left side
        final_draw.rounded_rectangle(
            [80, 180, 88, 820],
            radius=4,
            fill=(p_rgb[0], p_rgb[1], p_rgb[2], 255)
        )
        
        # Title
        title_text = title.upper()
        if len(title_text) > 30:
            title_text = title_text[:27] + "..."
        final_draw.text((120, 180), title_text, fill=(255, 255, 255, 255), font=title_font)
        
        # Subtitle tag
        final_draw.text((120, 245), "EXCLUSIVE BRAND UPDATE", fill=(s_rgb[0], s_rgb[1], s_rgb[2], 220), font=cta_font)
        
        # Text wrapping
        max_text_width = width - 240
        words = caption.split()
        wrapped_lines = []
        current_line = []
        for word in words:
            test_line = " ".join(current_line + [word])
            if get_text_width(test_line, body_font) <= max_text_width:
                current_line.append(word)
            else:
                if current_line:
                    wrapped_lines.append(" ".join(current_line))
                current_line = [word]
        if current_line:
            wrapped_lines.append(" ".join(current_line))
            
        # Draw text
        start_y = 310
        line_spacing = 18
        for idx, line in enumerate(wrapped_lines[:8]):
            line_h = get_text_height(line, body_font)
            y = start_y + idx * (line_h + line_spacing)
            final_draw.text((120, y), line, fill=(235, 235, 240, 240), font=body_font)
            
        # Clean white-outline CTA button
        cta_text = "LEARN MORE"
        cta_w = get_text_width(cta_text, cta_font)
        cta_h = get_text_height(cta_text, cta_font)
        btn_w = cta_w + 50
        btn_h = cta_h + 24
        btn_x0 = 120
        btn_y0 = 760
        
        final_draw.rounded_rectangle(
            [btn_x0, btn_y0, btn_x0 + btn_w, btn_y0 + btn_h],
            radius=12,
            fill=(255, 255, 255, 20),
            outline=(255, 255, 255, 120),
            width=2
        )
        final_draw.text((btn_x0 + 25, btn_y0 + 12 - cta_h // 2), cta_text, fill=(255, 255, 255, 255), font=cta_font)
        
    elif template == "quote":
        # High Typography Bold Quote Layout
        img = Image.alpha_composite(base.convert("RGBA"), overlay_orb)
        final_draw = ImageDraw.Draw(img)
        
        title_font = load_font(title_font_paths, 42)
        body_font = load_font(title_font_paths, 38)  # Bold typography
        cta_font = load_font(body_font_paths, 28)
        quote_mark_font = load_font(title_font_paths, 180)
        
        # Giant aesthetic quote mark
        final_draw.text((100, 120), "“", fill=(p_rgb[0], p_rgb[1], p_rgb[2], 65), font=quote_mark_font)
        
        # Wrap Caption Text
        max_text_width = width - 240
        words = caption.split()
        wrapped_lines = []
        current_line = []
        for word in words:
            test_line = " ".join(current_line + [word])
            if get_text_width(test_line, body_font) <= max_text_width:
                current_line.append(word)
            else:
                if current_line:
                    wrapped_lines.append(" ".join(current_line))
                current_line = [word]
        if current_line:
            wrapped_lines.append(" ".join(current_line))
            
        # Draw wrapped lines centered vertically
        total_text_height = len(wrapped_lines[:6]) * (38 + 18)
        start_y = (height - total_text_height) // 2
        
        for idx, line in enumerate(wrapped_lines[:6]):
            line_w = get_text_width(line, body_font)
            line_h = get_text_height(line, body_font)
            x = (width - line_w) // 2
            y = start_y + idx * (line_h + 18)
            final_draw.text((x + 2, y + 2), line, fill=(0, 0, 0, 80), font=body_font)
            final_draw.text((x, y), line, fill=(255, 255, 255, 255), font=body_font)
            
        # Close quote mark
        final_draw.text((width - 200, start_y + total_text_height - 60), "”", fill=(s_rgb[0], s_rgb[1], s_rgb[2], 65), font=quote_mark_font)
        
        # Signature
        sig_text = f"—  {title.upper()}  —"
        if len(sig_text) > 40:
            sig_text = f"—  {title[:30].upper()}...  —"
        sig_w = get_text_width(sig_text, title_font)
        final_draw.text(((width - sig_w) // 2, height - 160), sig_text, fill=(255, 255, 255, 230), font=title_font)
        
    else:  # "glass" or default
        # Glassmorphic Card (Default Template)
        card_margin_x = 100
        card_margin_y = 150
        card_box = [card_margin_x, card_margin_y, width - card_margin_x, height - card_margin_y]
        orb_draw.rounded_rectangle(
            card_box,
            radius=35,
            fill=(255, 255, 255, 20),       # Translucent white
            outline=(255, 255, 255, 70),     # Semi-transparent border
            width=3
        )
        
        img = Image.alpha_composite(base.convert("RGBA"), overlay_orb)
        final_draw = ImageDraw.Draw(img)
        
        title_font = load_font(title_font_paths, 46)
        body_font = load_font(body_font_paths, 32)
        cta_font = load_font(title_font_paths, 26)
        
        # Header/Title
        title_text = title.upper()
        if len(title_text) > 30:
            title_text = title_text[:27] + "..."
        title_w = get_text_width(title_text, title_font)
        title_x = (width - title_w) // 2
        final_draw.text((title_x, card_margin_y + 60), title_text, fill=(255, 255, 255, 255), font=title_font)
        
        # Thin line below title
        line_y = card_margin_y + 130
        final_draw.line([(width // 2 - 100, line_y), (width // 2 + 100, line_y)], fill=(255, 255, 255, 120), width=2)
        
        # Wrap body text
        max_text_width = width - (card_margin_x * 2) - 80
        words = caption.split()
        wrapped_lines = []
        current_line = []
        for word in words:
            test_line = " ".join(current_line + [word])
            if get_text_width(test_line, body_font) <= max_text_width:
                current_line.append(word)
            else:
                if current_line:
                    wrapped_lines.append(" ".join(current_line))
                current_line = [word]
        if current_line:
            wrapped_lines.append(" ".join(current_line))
            
        # Draw body text lines
        start_y = card_margin_y + 200
        line_spacing = 15
        for idx, line in enumerate(wrapped_lines[:8]):
            line_w = get_text_width(line, body_font)
            line_h = get_text_height(line, body_font)
            x = (width - line_w) // 2
            y = start_y + idx * (line_h + line_spacing)
            final_draw.text((x, y), line, fill=(240, 240, 245, 240), font=body_font)
            
        # CTA Button
        cta_text = "LEARN MORE"
        cta_w = get_text_width(cta_text, cta_font)
        cta_h = get_text_height(cta_text, cta_font)
        btn_w = cta_w + 60
        btn_h = cta_h + 30
        btn_x0 = (width - btn_w) // 2
        btn_y0 = height - card_margin_y - 120
        
        final_draw.rounded_rectangle(
            [btn_x0, btn_y0, btn_x0 + btn_w, btn_y0 + btn_h],
            radius=15,
            fill=(s_rgb[0], s_rgb[1], s_rgb[2], 230),  # Theme accent highlight
            outline=(255, 255, 255, 255),
            width=1
        )
        final_draw.text((btn_x0 + (btn_w - cta_w) // 2, btn_y0 + (btn_h - cta_h) // 2 - 2), cta_text, fill=(255, 255, 255, 255), font=cta_font)
        
    # Save image
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    img.convert("RGB").save(output_path, "PNG")
    print(f"[Success] Local premium graphic fallback ({template}) saved to {output_path}")
    return output_path

def _post_request_with_ssl_fallback(url, headers, json_data, timeout):
    """
    Tries requests.post normally. If it fails with an SSL verification error,
    retries with verify=False.
    """
    try:
        return requests.post(url, headers=headers, json=json_data, timeout=timeout)
    except requests.exceptions.SSLError:
        print("[Warning] SSL Verification failed. Retrying request with verify=False...")
        return requests.post(url, headers=headers, json=json_data, timeout=timeout, verify=False)

def generate_image(prompt, caption, title, output_path="output/marketing_image.png", primary_color=None, secondary_color=None, visual_template="glass"):
    """
    Generate an image from prompt using Hugging Face Stable Diffusion,
    supporting loading retry logic, multiple model failover, and PIL local fallback.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    if not HF_TOKEN:
        print("[Warning] HF_API_TOKEN not found in environment. Utilizing local graphic generator.")
        return generate_local_fallback_image(caption, title, output_path, primary_color, secondary_color, visual_template)

    # Iterate through models for fallback
    for model_idx, api_url in enumerate(MODEL_URLS):
        model_name = api_url.split("/models/")[-1]
        print(f"[Info] Attempting image generation with model {model_idx + 1}: {model_name}...")
        
        headers = {
            "Authorization": f"Bearer {HF_TOKEN}"
        }
        
        # Retry loop for model loading (HTTP 503)
        max_retries = 4
        for attempt in range(max_retries):
            try:
                response = _post_request_with_ssl_fallback(
                    api_url,
                    headers=headers,
                    json_data={"inputs": prompt},
                    timeout=45
                )
                
                # Check status code
                if response.status_code == 200:
                    # Validate content is actually a valid image format (PNG/JPEG)
                    content_type = response.headers.get("Content-Type", "").lower()
                    is_image_header = content_type.startswith("image/")
                    
                    # Check magic bytes for JPEG (FF D8) or PNG (89 50 4E 47)
                    has_magic_bytes = (
                        response.content.startswith(b"\x89PNG") or 
                        response.content.startswith(b"\xff\xd8")
                    )
                    
                    if not (is_image_header or has_magic_bytes):
                        print(f"[Warning] Model {model_name} returned non-image content (headers: {content_type}). Likely blocked or intercepted by network filter.")
                        break  # Break retry loop to try next model or fall back
                        
                    with open(output_path, "wb") as f:
                        f.write(response.content)
                    print(f"[Success] Image successfully generated and saved via HF model {model_name}!")
                    return output_path
                    
                elif response.status_code == 503:
                    # Model is loading on Hugging Face
                    try:
                        error_data = response.json()
                        estimated_time = error_data.get("estimated_time", 15.0)
                    except Exception:
                        estimated_time = 15.0
                        
                    wait_time = min(estimated_time, 20.0)
                    print(f"[Info] HF Model is loading. Attempt {attempt + 1}/{max_retries}. Waiting {wait_time}s...")
                    time.sleep(wait_time)
                    
                else:
                    print(f"[Warning] Model {model_name} failed with HTTP status {response.status_code}.")
                    print(response.text[:200])
                    break  # Break retry loop to try next model
                    
            except requests.exceptions.RequestException as e:
                print(f"[Warning] Request exception for model {model_name}: {e}")
                time.sleep(2)
                
    # If all API attempts fail, trigger local premium graphic rendering
    print("[Error] All Hugging Face image generation models failed or timed out.")
    return generate_local_fallback_image(caption, title, output_path, primary_color, secondary_color, visual_template)