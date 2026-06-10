import os
import json
import time
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

# Initialize Gemini API
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)
    # Use gemini-2.5-flash as default fast model
    model = genai.GenerativeModel("gemini-2.5-flash")
else:
    model = None
    print("[Warning] GEMINI_API_KEY not found in environment. Using rule-based fallback.")

def generate_fallback_campaign(title: str, domain: str, content: str, platform: str = None, objective: str = None) -> dict:
    """
    Rule-based campaign generator when Gemini API is unavailable.
    """
    clean_title = title.replace(" - Fallback", "").strip()
    words = clean_title.split()
    subject = words[0] if words else "Product"
    
    # Simple color generation heuristics based on domain name length/characters
    char_sum = sum(ord(c) for c in domain)
    colors = [
        {"primary": "#8338ec", "secondary": "#00f5d4"}, # Purple/Cyan
        {"primary": "#ff007f", "secondary": "#3a86c8"}, # Pink/Blue
        {"primary": "#ff5500", "secondary": "#ffcc00"}, # Orange/Yellow
        {"primary": "#059669", "secondary": "#34d399"}, # Green
        {"primary": "#2563eb", "secondary": "#60a5fa"}  # Royal Blue
    ]
    theme_colors = colors[char_sum % len(colors)]

    objective_text = ""
    obj_lower = str(objective).lower() if objective else "general"
    if obj_lower == "launch":
        objective_text = f"Introducing the all-new {clean_title}! "
    elif obj_lower == "promo":
        objective_text = f"Exclusive Offer! Elevate your experience with {clean_title}. "
    elif obj_lower == "lead":
        objective_text = f"Unlock new possibilities. Explore the key insights from {clean_title}. "
    else:
        objective_text = f"Discover the future of {subject} today. "

    caption = f"{objective_text}Experience premium quality, innovative design, and top-tier features tailored to your needs."
    cta = f"Learn more at {domain}!"

    # Platform customization
    platform_lower = str(platform).lower() if platform else "general"
    if platform_lower == "linkedin":
        caption = (
            f"💼 {objective_text}\n\n"
            f"We are excited to share what makes {clean_title} stand out:\n"
            f"• Premium Quality & Professional Standards\n"
            f"• Innovative Features Designed for Growth\n"
            f"• Exceptional Reliability You Can Trust\n\n"
            f"🚀 {cta}\n\n"
            f"#Innovation #Technology #BusinessGrowth"
        )
    elif platform_lower == "instagram":
        caption = (
            f"✨ {objective_text} ✨\n\n"
            f"Ready to level up? Experience premium quality and sleek design with {clean_title}! ⚡\n\n"
            f"👉 Tap the link in bio or visit {domain} to learn more! 🔗\n\n"
            f"#aesthetic #innovation #lifestyle #trending"
        )
    elif platform_lower in ["twitter", "x"]:
        # Keep it under 280 characters
        short_caption = f"Ready to level up with {clean_title}? Discover premium quality and next-gen features. {cta}"
        if len(short_caption) > 270:
            short_caption = f"Discover {clean_title}. Premium quality and next-gen features. {cta}"
        caption = short_caption
    else:
        caption = f"{caption} {cta}"
        
    image_prompt = (
        f"A clean, modern commercial banner for {clean_title}. "
        f"Featuring a premium product display, sleek minimal aesthetic, "
        f"professional studio lighting, smooth gradient background matching {theme_colors['primary']} and {theme_colors['secondary']}, "
        f"depth of field, high-end commercial style, 8k resolution, photorealistic."
    )
    
    return {
        "tone": f"Dynamic & Modern ({platform_lower.capitalize()} Fallback)",
        "caption": caption,
        "image_prompt": image_prompt,
        "theme_colors": theme_colors
    }

def generate_campaign_data(scraped_data: dict, platform: str = None, objective: str = None) -> dict:
    """
    Analyze brand tone, synthesize a platform-specific marketing caption + CTA, 
    and translate it into an image generation prompt.
    """
    title = scraped_data.get("title", "Modern Brand")
    content = scraped_data.get("content", "")
    domain = scraped_data.get("domain", "website")
    
    # Check if Gemini model is available
    if not model or not api_key:
        print("[Info] Gemini API not configured. Triggering rule-based fallback campaign.")
        return generate_fallback_campaign(title, domain, content, platform, objective)
        
    platform_str = platform if platform else "General Ad Copy"
    objective_str = objective if objective else "General Marketing"
    
    prompt = f"""
You are an elite digital marketing specialist, creative copywriter, and art director.
Analyze the following scraped website data (Title, Domain, Content):

Title: {title}
Domain: {domain}
Content: {content[:3000]}

Generate a campaign tailored for:
- Target Platform: {platform_str}
- Campaign Objective: {objective_str}

Please respect these guidelines for formatting and copy based on the Target Platform:
- **X/Twitter**: The combined text (caption + cta) must be strictly short and fit within 280 characters. Make it high-impact and punchy.
- **LinkedIn**: Structure the copy like a high-value professional post. Use bullet points for key features/benefits, a professional greeting/hook, emojis, and 3 professional hashtags (e.g., #Business #Tech).
- **Instagram**: Write an engaging, highly visual caption. Use friendly emojis and include 4-5 relevant marketing hashtags at the bottom.
- **Facebook / General Ad**: Create a structured, persuasive ad with a strong headline/hook and clear benefit statements.

Generate a structured JSON output with the following keys:
1. "tone": Briefly describe the brand's tone (e.g. "Sleek, minimalist, luxurious" or "Vibrant, friendly, energetic").
2. "caption": Create the marketing caption tailored for the target platform and campaign objective.
3. "cta": A strong call-to-action (e.g., "Elevate your workspace today at domain.com" or "Learn more: domain.com").
4. "image_prompt": A highly detailed prompt for an Image Generation AI (like Stable Diffusion) to create a matching marketing graphic. Avoid text/logos in the image prompt, and focus on physical objects, composition, colors, mood, lighting, and textures that match the tone.
5. "theme_colors": A JSON object containing "primary" and "secondary" hex codes (e.g. {{"primary": "#8338ec", "secondary": "#00f5d4"}}) reflecting the brand's visual identity. Choose vibrant, modern, high-contrast digital marketing colors.

Return raw JSON only, fitting this schema:
{{
  "tone": "string",
  "caption": "string",
  "cta": "string",
  "image_prompt": "string",
  "theme_colors": {{
    "primary": "string",
    "secondary": "string"
  }}
}}
"""

    # Retry logic for API calls
    for attempt in range(3):
        try:
            # Set response schema to JSON
            response = model.generate_content(
                prompt,
                generation_config={
                    "response_mime_type": "application/json",
                    "temperature": 0.7
                }
            )
            
            # Parse response text
            data = json.loads(response.text)
            
            # Combine caption and CTA if separated
            caption_text = data.get("caption", "").strip()
            cta_text = data.get("cta", "").strip()
            
            # Format combined text
            if cta_text and cta_text not in caption_text:
                if "\n" in caption_text or len(caption_text) > 100:
                    full_caption = f"{caption_text}\n\n{cta_text}"
                else:
                    full_caption = f"{caption_text} {cta_text}"
            else:
                full_caption = caption_text
                
            # Enforce Twitter limit just in case
            if str(platform).lower() in ["twitter", "x"] and len(full_caption) > 280:
                full_caption = full_caption[:277] + "..."
                
            return {
                "tone": data.get("tone", "Professional & Clean"),
                "caption": full_caption,
                "image_prompt": data.get("image_prompt", ""),
                "theme_colors": data.get("theme_colors", {"primary": "#8338ec", "secondary": "#00f5d4"})
            }
            
        except Exception as e:
            print(f"[Warning] Gemini API attempt {attempt + 1} failed: {e}")
            time.sleep(2 ** attempt)  # Exponential backoff
            
    print("[Error] All Gemini API attempts failed. Falling back to rule-based generation.")
    return generate_fallback_campaign(title, domain, content, platform, objective)

def refine_caption_with_llm(campaign_metadata: dict, user_instruction: str) -> dict:
    """
    Refine the campaign copy/caption using the Gemini LLM based on specific user instructions.
    """
    title = campaign_metadata.get("title", "Modern Brand")
    domain = campaign_metadata.get("domain", "website")
    current_caption = campaign_metadata.get("caption", "")
    current_tone = campaign_metadata.get("tone", "General")
    
    if not model or not api_key:
        print("[Info] Gemini API not configured for refinement. Using rule-based text adjustment.")
        refined_caption = f"{current_caption}\n\n[Refined fallback instruction: {user_instruction}]"
        return {
            "tone": f"{current_tone} (Refined Local)",
            "caption": refined_caption
        }
        
    prompt = f"""
You are an elite digital marketing specialist and copywriter.
You previously generated a marketing campaign with the following details:
- Title: {title}
- Domain: {domain}
- Current Caption: {current_caption}
- Current Brand Tone: {current_tone}

The user has requested a refinement to this caption with the following feedback:
"{user_instruction}"

Please adjust the caption accordingly. Keep in mind the platform constraints from the original post (if any). If they ask to make it shorter, comply. If they ask to translate it, translate it. If they ask for emojis, add emojis.

Generate a structured JSON output with the following keys:
1. "tone": Briefly describe the brand's updated tone (e.g. "Sleek & Professional" or "Excited, Friendly, Spanish Translation").
2. "caption": The refined marketing caption.

Return raw JSON only, fitting this schema:
{{
  "tone": "string",
  "caption": "string"
}}
"""

    for attempt in range(3):
        try:
            response = model.generate_content(
                prompt,
                generation_config={
                    "response_mime_type": "application/json",
                    "temperature": 0.7
                }
            )
            data = json.loads(response.text)
            return {
                "tone": data.get("tone", current_tone),
                "caption": data.get("caption", current_caption).strip()
            }
        except Exception as e:
            print(f"[Warning] Gemini API refinement attempt {attempt + 1} failed: {e}")
            time.sleep(2 ** attempt)
            
    return {
        "tone": f"{current_tone} (Refined Fallback)",
        "caption": f"{current_caption}\n\nNote: Refinement API timed out. User requested: {user_instruction}"
    }