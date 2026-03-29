"""
config.py - Central configuration for YouTube Auto Bot (Facts Edition)
Fully free stack: Gemini (free tier) + Edge TTS + Pollinations.ai + Pexels
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Paths ────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"
LOGS_DIR = BASE_DIR / "logs"
FONTS_DIR = BASE_DIR / "fonts"
ASSETS_DIR = BASE_DIR / "assets"

for d in [OUTPUT_DIR, LOGS_DIR, FONTS_DIR, ASSETS_DIR]:
    d.mkdir(exist_ok=True)

# ── LLM Provider ─────────────────────────────────────────────
# "gemini" = Google Gemini free tier (15 req/min)
# "ollama" = Local Ollama (if installed)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini")

# Gemini Settings
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

# Ollama Settings (optional, if installed)
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")

# ── API Keys ─────────────────────────────────────────────────
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "")
YOUTUBE_CLIENT_SECRET_FILE = os.getenv("YOUTUBE_CLIENT_SECRET_FILE", "client_secret.json")
YOUTUBE_TOKEN_FILE = BASE_DIR / "token.json"

# ── Content Niche ────────────────────────────────────────────
CONTENT_NICHE = os.getenv("CONTENT_NICHE", "facts")  # facts, tech, motivation, stories

NICHE_CONFIGS = {
    "facts": {
        "keywords": ["amazing facts", "did you know", "mind blowing facts", "science facts",
                      "history facts", "psychology facts", "space facts", "nature facts"],
        "style": "educational and mind-blowing",
        "voice_tone": "enthusiastic and authoritative",
        "emoji_set": ["🤯", "🧠", "💡", "🔬", "🌍", "⚡", "🔥", "😱"],
        "color_scheme": "blue_electric",
    },
    "tech": {
        "keywords": ["tech news", "AI news", "gadgets", "future technology", "innovation"],
        "style": "futuristic and exciting",
        "voice_tone": "energetic and knowledgeable",
        "emoji_set": ["🤖", "💻", "🚀", "⚡", "🔮", "🧪", "📱", "🌐"],
        "color_scheme": "cyber_purple",
    },
    "motivation": {
        "keywords": ["motivation", "success mindset", "self improvement", "life lessons"],
        "style": "inspirational and powerful",
        "voice_tone": "deep and motivational",
        "emoji_set": ["💪", "🔥", "🏆", "⭐", "👑", "🎯", "💎", "🦁"],
        "color_scheme": "gold_dark",
    },
    "stories": {
        "keywords": ["true stories", "mystery", "unsolved cases", "scary stories", "urban legends"],
        "style": "mysterious and suspenseful",
        "voice_tone": "dramatic and eerie",
        "emoji_set": ["😱", "👻", "🔍", "💀", "🕵️", "🌙", "⚠️", "🫣"],
        "color_scheme": "dark_red",
    },
}

ACTIVE_NICHE = NICHE_CONFIGS.get(CONTENT_NICHE, NICHE_CONFIGS["facts"])

# ── Trends ───────────────────────────────────────────────────
TRENDS_COUNTRY = os.getenv("TRENDS_COUNTRY", "US")
NICHE_KEYWORDS = ACTIVE_NICHE["keywords"]
TOP_TRENDS_COUNT = 5

# ── Video Settings ───────────────────────────────────────────
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 24
SCENES_PER_VIDEO = 4           # how many AI-generated scenes per video
SCENE_TRANSITION_DURATION = 0.5  # seconds for crossfade between scenes

# ── Visual Design ────────────────────────────────────────────
COLOR_SCHEMES = {
    "blue_electric": {
        "gradients": [
            ("#0a0a2e", "#00d4ff"),   # deep navy → electric blue
            ("#0d1117", "#58a6ff"),   # dark → bright blue
            ("#1a1a3e", "#7c3aed"),   # navy → violet
            ("#0f172a", "#06b6d4"),   # dark → cyan
        ],
        "accent": "#00d4ff",
        "subtitle_color": "#FFFFFF",
        "subtitle_glow": "#00d4ff",
    },
    "cyber_purple": {
        "gradients": [
            ("#0a0a1a", "#a855f7"),
            ("#1a0a2e", "#ec4899"),
            ("#0d0d2e", "#8b5cf6"),
            ("#1a1a2e", "#c084fc"),
        ],
        "accent": "#a855f7",
        "subtitle_color": "#FFFFFF",
        "subtitle_glow": "#a855f7",
    },
    "gold_dark": {
        "gradients": [
            ("#0a0a0a", "#f59e0b"),
            ("#1a1a0a", "#eab308"),
            ("#0d0d0d", "#d97706"),
            ("#1a1a1a", "#fbbf24"),
        ],
        "accent": "#f59e0b",
        "subtitle_color": "#FFFFFF",
        "subtitle_glow": "#f59e0b",
    },
    "dark_red": {
        "gradients": [
            ("#0a0a0a", "#dc2626"),
            ("#1a0a0a", "#ef4444"),
            ("#0d0d0d", "#b91c1c"),
            ("#1a1a1a", "#f87171"),
        ],
        "accent": "#dc2626",
        "subtitle_color": "#FFFFFF",
        "subtitle_glow": "#dc2626",
    },
}

ACTIVE_COLORS = COLOR_SCHEMES.get(ACTIVE_NICHE["color_scheme"], COLOR_SCHEMES["blue_electric"])

SUBTITLE_FONT_SIZE = 110
SUBTITLE_OUTLINE_WIDTH = 5
WATERMARK_TEXT = os.getenv("WATERMARK_TEXT", "@FactsUnlocked")

# ── TTS Voice ────────────────────────────────────────────────
TTS_VOICE = os.getenv("TTS_VOICE", "en-US-GuyNeural")
TTS_RATE = os.getenv("TTS_RATE", "+8%")     # slightly faster for engagement
TTS_PITCH = os.getenv("TTS_PITCH", "-2Hz")  # slightly deeper

# ── YouTube Upload ───────────────────────────────────────────
YT_CATEGORY_ID = os.getenv("YT_CATEGORY_ID", "27")  # 27 = Education, 28 = Science & Tech
YT_DEFAULT_TAGS = [
    "facts", "did you know", "amazing facts", "mind blown",
    "science", "education", "shorts", "viral", "trending", "learn"
]
YT_PRIVACY = os.getenv("YT_PRIVACY", "public")

# ── Scheduler ────────────────────────────────────────────────
VIDEOS_PER_DAY = int(os.getenv("VIDEOS_PER_DAY", 2))
UPLOAD_TIMES = os.getenv("UPLOAD_TIMES", "10:00,18:00").split(",")  # 2 uploads at 10 AM and 6 PM

# ── Logging ──────────────────────────────────────────────────
LOG_FILE = LOGS_DIR / "run.log"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
