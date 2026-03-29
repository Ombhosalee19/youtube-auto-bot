"""
main.py - Master orchestration pipeline for YouTube Auto Bot (Facts Edition)
Runs the full pipeline: Trends → Script → TTS → AI Images → Animated Video → Upload
"""
import sys
import shutil
import logging
import argparse
from datetime import datetime, date
from pathlib import Path

import config

# ── Logging setup ─────────────────────────────────────────────
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(config.LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


def clean_output_dir():
    """Remove generated files from output directory."""
    extensions = {".png", ".jpg", ".jpeg", ".mp3", ".mp4", ".m4a", ".vtt", ".srt"}
    count = 0
    for f in config.OUTPUT_DIR.glob("*"):
        if f.suffix in extensions:
            f.unlink()
            count += 1
    logger.info(f"🧹 Cleaned {count} files from output directory.")


def run_pipeline(dry_run: bool = False, niche: str = None) -> dict:
    """Run the full video generation and upload pipeline."""
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Override niche if specified
    if niche and niche in config.NICHE_CONFIGS:
        config.CONTENT_NICHE = niche
        config.ACTIVE_NICHE = config.NICHE_CONFIGS[niche]
        config.NICHE_KEYWORDS = config.ACTIVE_NICHE["keywords"]
        scheme = config.ACTIVE_NICHE["color_scheme"]
        config.ACTIVE_COLORS = config.COLOR_SCHEMES.get(scheme, config.COLOR_SCHEMES["blue_electric"])

    logger.info("=" * 60)
    logger.info(f"🚀 YouTube Auto Bot (Facts Edition) — [{run_id}]")
    logger.info(f"   Date     : {date.today()}")
    logger.info(f"   Niche    : {config.CONTENT_NICHE}")
    logger.info(f"   Provider : {config.LLM_PROVIDER}")
    logger.info(f"   Dry Run  : {dry_run}")
    logger.info("=" * 60)

    # ── STEP 1: Find trending topic ───────────────────────────
    logger.info("\n📌 STEP 1/6 — Finding today's trending topic...")
    from trend_finder import get_best_trend
    trend = get_best_trend(dry_run=dry_run)
    topic = trend["topic"]
    summary = trend.get("summary", "")
    logger.info(f"   → Topic: {topic}")
    logger.info(f"   → Source: {trend.get('source', 'unknown')}")

    # ── STEP 2: Generate script ───────────────────────────────
    logger.info("\n📌 STEP 2/6 — Writing AI Shorts Script...")
    from script_writer import generate_script
    script = generate_script(topic, summary=summary, dry_run=dry_run)
    title = script["title"]
    description = script["description"]
    tags = script["tags"]
    scene_prompts = script.get("scene_prompts", [])
    full_script = script["full_script"]
    logger.info(f"   → Title: {title}")
    logger.info(f"   → Scenes: {len(scene_prompts)}")
    logger.info(f"   → Script: {len(full_script)} chars, ~{len(full_script.split())} words")

    # ── STEP 3: Generate Voiceover & Subtitles ────────────────
    logger.info("\n📌 STEP 3/6 — Generating Voiceover & Subtitles...")
    from tts_generator import generate_voiceover
    audio_path = config.OUTPUT_DIR / f"voiceover_{run_id}.mp3"
    vtt_path = config.OUTPUT_DIR / f"subtitles_{run_id}.srt"
    audio_path, vtt_path = generate_voiceover(
        full_script,
        output_audio_path=audio_path,
        output_vtt_path=vtt_path,
        dry_run=dry_run,
    )

    # ── STEP 4: Generate AI Scene Images ──────────────────────
    logger.info("\n📌 STEP 4/6 — Generating AI Scene Images...")
    from image_generator import generate_scene_images
    scene_paths = generate_scene_images(scene_prompts, run_id, dry_run=dry_run)
    thumbnail_path = scene_paths[0] if scene_paths else None

    # ── STEP 5: Build Animated Video ──────────────────────────
    logger.info("\n📌 STEP 5/6 — Building Animated Shorts Video...")
    from video_builder import build_video
    video_path = config.OUTPUT_DIR / f"video_{run_id}.mp4"
    video_path = build_video(
        scene_paths=scene_paths,
        audio_path=audio_path,
        vtt_path=vtt_path,
        output_path=video_path,
        dry_run=dry_run,
    )

    # ── STEP 6: Upload to YouTube ─────────────────────────────
    logger.info("\n📌 STEP 6/6 — Uploading to YouTube...")
    from youtube_uploader import upload_video
    result = upload_video(
        video_path=video_path,
        title=title,
        description=description,
        tags=tags,
        thumbnail_path=thumbnail_path,
        dry_run=dry_run,
    )

    video_id = result.get("id", "N/A")
    video_url = f"https://www.youtube.com/shorts/{video_id}" if video_id != "N/A" else "N/A"

    logger.info("\n" + "=" * 60)
    logger.info("🎉 PIPELINE COMPLETE!")
    logger.info(f"   Title      : {title}")
    logger.info(f"   Video ID   : {video_id}")
    logger.info(f"   Shorts URL : {video_url}")
    logger.info(f"   Niche      : {config.CONTENT_NICHE}")
    logger.info("=" * 60)

    return {
        "run_id": run_id,
        "video_id": video_id,
        "video_url": video_url,
        "title": title,
        "topic": topic,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="YouTube Auto Bot — Automated Facts Shorts Generator")
    parser.add_argument("--dry-run", action="store_true", help="Run without real API calls")
    parser.add_argument("--clean", action="store_true", help="Clean output directory before run")
    parser.add_argument("--niche", type=str, default=None, 
                       choices=["facts", "tech", "motivation", "stories"],
                       help="Content niche (default: from .env)")
    parser.add_argument("--schedule", action="store_true", help="Run in scheduled mode (2 videos/day)")
    args = parser.parse_args()

    if args.clean:
        clean_output_dir()

    if args.schedule:
        from scheduler import run_scheduler
        run_scheduler(dry_run=args.dry_run, niche=args.niche)
    else:
        try:
            run_pipeline(dry_run=args.dry_run, niche=args.niche)
        except Exception as e:
            logger.error(f"💥 Pipeline failed: {e}", exc_info=True)
            sys.exit(1)
