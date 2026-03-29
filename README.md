# 🤯 YouTube Auto Bot — Facts Edition

Fully automated YouTube Shorts generator that finds trending topics, creates engaging animated videos, and uploads them to YouTube. **100% FREE** — no paid APIs required.

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Cost](https://img.shields.io/badge/Cost-$0-brightgreen.svg)

## 🎯 What It Does

1. **🔍 Finds Trending Topics** — Scans Google Trends, YouTube Trending, and RSS feeds for hot topics
2. **📝 AI Script Writing** — Uses Gemini AI (free tier) to write engaging fact-based scripts
3. **🗣️ Voice Generation** — Creates realistic voiceovers using Edge TTS (free, no key)
4. **🎨 AI Image Generation** — Generates stunning scene images via Pollinations.ai (free, no key)
5. **🎬 Animated Video Assembly** — Multi-scene transitions, particle effects, animated subtitles
6. **📤 Auto Upload** — Uploads to YouTube via the Data API v3
7. **📅 Daily Scheduler** — Runs 2x/day automatically at 10 AM and 6 PM

## 💰 Cost: $0.00

| Component | Tool | Cost |
|-----------|------|------|
| Script AI | Gemini Free Tier | **$0** |
| Voice | Edge TTS | **$0** |
| Images | Pollinations.ai | **$0** |
| Video | MoviePy + FFmpeg | **$0** |
| Upload | YouTube Data API | **$0** |

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Get Your FREE API Keys

**Gemini AI Key** (required):
1. Go to https://aistudio.google.com/app/apikey
2. Click "Create API Key" — it's free
3. Copy the key

**YouTube Upload** (required for auto-upload):
1. Go to https://console.cloud.google.com/
2. Create a project
3. Enable **YouTube Data API v3**
4. Go to Credentials → Create **OAuth 2.0 Client ID** (Desktop App)
5. Download the JSON → save as `client_secret.json` in project folder
6. Go to OAuth consent screen → Add your email as **Test User**

### 3. Configure
```bash
cp .env.example .env
# Edit .env with your API keys
```

### 4. Test (Dry Run)
```bash
python main.py --dry-run
```

### 5. Generate Your First Video
```bash
python main.py
```

### 6. Run on Schedule (2 videos/day)
```bash
python main.py --schedule
```

## 📁 Project Structure

```
youtube-auto-bot/
├── main.py              # Master pipeline orchestrator
├── config.py            # All configuration & settings
├── trend_finder.py      # Trending topic discovery
├── script_writer.py     # AI script generation (Gemini)
├── tts_generator.py     # Voice & subtitle generation (Edge TTS)
├── image_generator.py   # AI image generation (Pollinations.ai)
├── video_builder.py     # Animated video assembly (MoviePy)
├── youtube_uploader.py  # YouTube upload (OAuth2)
├── scheduler.py         # Daily scheduling engine
├── test_pipeline.py     # Test each pipeline step
├── .env                 # Your configuration (not committed)
├── .env.example         # Configuration template
├── requirements.txt     # Python dependencies
├── output/              # Generated videos & assets
├── logs/                # Run logs & upload history
└── fonts/               # Custom fonts (optional)
```

## 🎨 Video Features

- **Multi-Scene Transitions**: Smooth crossfade between AI-generated images
- **Ken Burns Effect**: Dynamic zoom + pan on each scene
- **Animated Subtitles**: Word-synced with glow effect
- **Particle Overlay**: Floating sparkle particles
- **Dark Vignette**: Gradient overlay for text readability
- **Progress Bar**: Animated bar at the bottom
- **Floating Emojis**: Context-aware emoji animations
- **Channel Watermark**: Fade in/out branding

## 🎯 Content Niches

Switch niches in `.env`:
```
CONTENT_NICHE=facts       # Mind-blowing facts (default)
CONTENT_NICHE=tech        # Tech & AI news
CONTENT_NICHE=motivation  # Motivational content
CONTENT_NICHE=stories     # True stories & mysteries
```

Or via command line:
```bash
python main.py --niche tech
```

## ⚠️ Important Notes

### YouTube Monetization
- You need **1,000 subscribers** + **10M Shorts views in 90 days** to monetize
- YouTube requires the **"Altered or Synthetic Content"** label for AI content
- Add your personal touch to videos for best results
- Don't rely 100% on automation — review videos before uploading

### API Quotas
- YouTube API: ~6 uploads/day (10,000 units daily, ~1,600 per upload)
- Gemini Free Tier: 15 requests/minute
- Pollinations.ai: No official limits, but be polite with request frequency

## 📜 License
MIT License — use freely, modify as needed.
