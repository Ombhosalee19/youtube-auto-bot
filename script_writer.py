"""
script_writer.py - Generates viral YouTube Shorts scripts using Gemini AI (FREE tier)
Supports facts, tech, motivation, and stories niches.
"""
import sys
import json
import logging
import requests
import config

logger = logging.getLogger(__name__)


def _call_gemini(prompt: str) -> str:
    """Call Gemini API (free tier: 15 requests/minute)."""
    if not config.GEMINI_API_KEY:
        raise ValueError("❌ GEMINI_API_KEY is not set in .env")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{config.GEMINI_MODEL}:generateContent?key={config.GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.9,
            "maxOutputTokens": 1024,
        }
    }

    resp = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    raw = data["candidates"][0]["content"]["parts"][0]["text"]
    return raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()


def _call_ollama(prompt: str) -> str:
    """Call local Ollama for script generation (100% free, runs locally)."""
    url = f"{config.OLLAMA_HOST}/api/generate"
    payload = {
        "model": config.OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
    }
    
    resp = requests.post(url, json=payload, timeout=120)
    resp.raise_for_status()
    return resp.json()["response"].strip()


def _build_prompt(topic: str, summary: str = "") -> str:
    """Build the script generation prompt based on niche."""
    niche = config.CONTENT_NICHE
    style = config.ACTIVE_NICHE["style"]
    
    niche_instructions = {
        "facts": """You are a viral YouTube Shorts "Facts" channel scriptwriter. Your style is {style}, fast-paced, and makes viewers say "WOW I didn't know that!"

RULES:
- Share 3-5 mind-blowing facts related to the topic
- Start with a HOOK: "Did you know..." or "This will blow your mind..."
- Each fact should build excitement
- Use dramatic pauses: "And here's the craziest part..."
- End with: "Follow for more mind-blowing facts every day!"
- MUST be 100% factually accurate""",
        
        "tech": """You are a viral YouTube Shorts tech news channel scriptwriter. Your style is {style}.

RULES:
- Cover the MOST exciting angle of this tech topic
- Start with something shocking or futuristic
- Explain complex stuff simply
- End with: "Follow for daily tech updates!"
- Keep it factual and exciting""",
        
        "motivation": """You are a viral YouTube Shorts motivation channel scriptwriter. Your style is {style}.

RULES:
- Share a powerful lesson or mindset shift
- Use a real success story if possible
- Make viewers feel FIRED UP
- End with: "Follow for daily motivation!"
- Keep it authentic, no fluff""",
        
        "stories": """You are a viral YouTube Shorts storyteller. Your style is {style}.

RULES:
- Tell a compelling mini-story
- Build tension and mystery
- End with a twist or powerful conclusion
- End with: "Follow for more incredible stories!"
- Keep it gripping from start to finish""",
    }
    
    base_instruction = niche_instructions.get(niche, niche_instructions["facts"]).format(style=style)
    
    prompt = f"""{base_instruction}

TOPIC: {topic}
CONTEXT: {summary or "No extra context. Research and share the most interesting angle."}

Write a YouTube Short video script in EXACTLY this JSON format:
{{
  "title": "<clickbait title, max 60 chars, include emoji>",
  "description": "<engaging YouTube description with hashtags, 2-3 sentences>",
  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
  "scene_prompts": [
    "<AI image prompt for scene 1: describe a vivid, colorful illustration>",
    "<AI image prompt for scene 2: different visual angle>",
    "<AI image prompt for scene 3: dramatic or surprising visual>",
    "<AI image prompt for scene 4: closing/summary visual>"
  ],
  "full_script": "<The voiceover script. MUST BE UNDER 55 SECONDS (approx 100-120 words). Extremely punchy. No filler.>"
}}

IMPORTANT:
- scene_prompts should describe vivid, colorful, digital art illustrations. NOT photos.
- Example scene_prompt: "Digital illustration of a massive blue whale swimming through a bioluminescent ocean, vibrant colors, dramatic lighting"
- Output ONLY valid JSON, nothing else.
"""
    return prompt


def generate_script(topic: str, summary: str = "", dry_run: bool = False) -> dict:
    """Generate a viral YouTube Shorts script."""
    if dry_run:
        return _mock_script(topic)

    prompt = _build_prompt(topic, summary)
    logger.info(f"🤖 Generating script for: '{topic}' (provider: {config.LLM_PROVIDER})")

    try:
        if config.LLM_PROVIDER == "ollama":
            raw = _call_ollama(prompt)
        else:
            raw = _call_gemini(prompt)
        
        # Try to extract JSON from response
        # Sometimes LLMs wrap JSON in text
        json_start = raw.find("{")
        json_end = raw.rfind("}") + 1
        if json_start >= 0 and json_end > json_start:
            raw = raw[json_start:json_end]
        
        script = json.loads(raw)
        
        # Ensure required fields
        script.setdefault("title", f"🤯 {topic[:50]}")
        script.setdefault("description", f"Mind-blowing facts about {topic}!")
        script.setdefault("tags", [])
        script.setdefault("scene_prompts", [
            f"Digital illustration of {topic}, vibrant colors",
            f"Colorful infographic about {topic}, modern design",
            f"Dramatic visualization of {topic}, neon lights",
            f"Abstract art representing {topic}, cosmic theme",
        ])
        script.setdefault("full_script", _mock_script(topic)["full_script"])
        
        # Merge default tags
        script["tags"] = list(set(script.get("tags", []) + config.YT_DEFAULT_TAGS))[:15]
        
        logger.info(f"✅ Script generated: '{script['title']}'")
        return script

    except json.JSONDecodeError as e:
        logger.error(f"❌ Failed to parse LLM JSON: {e}")
        logger.debug(f"Raw response: {raw[:500]}")
        return _mock_script(topic)
    except Exception as e:
        logger.error(f"❌ LLM call failed: {e}")
        return _mock_script(topic)


def _mock_script(topic: str) -> dict:
    """Fallback script for dry runs or API failures."""
    return {
        "title": f"🤯 {topic[:45]} — Mind Blown!",
        "description": f"You won't believe these facts about {topic}! #facts #didyouknow #mindblown",
        "tags": config.YT_DEFAULT_TAGS,
        "scene_prompts": [
            f"Digital illustration of {topic}, vibrant neon colors, dramatic lighting, modern art style",
            f"Colorful infographic visual about {topic}, sleek design, bright colors",
            f"Dramatic 3D visualization related to {topic}, cosmic space background, glowing elements",
            f"Abstract digital art representing knowledge and discovery, blue and gold colors, brain visualization",
        ],
        "full_script": (
            f"Did you know this incredible fact about {topic}? "
            f"Scientists have discovered something absolutely mind-blowing. "
            f"The truth is, most people have no idea about this. "
            f"Here's what makes it truly insane: the evidence has been right in front of us this whole time! "
            f"And the craziest part? There's so much more we haven't even discovered yet. "
            f"If this blew your mind, follow for more amazing facts every single day!"
        ),
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    result = generate_script(
        "The Human Brain Uses 20% of Body Energy",
        summary="Despite being only 2% of body weight",
        dry_run=("--dry-run" in sys.argv)
    )
    print(json.dumps(result, indent=2))
