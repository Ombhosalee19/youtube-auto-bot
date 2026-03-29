"""
scheduler.py - Daily scheduler for automated YouTube Shorts uploads
Runs the pipeline at configured times (default: 2 videos/day at 10:00 AM and 6:00 PM)
"""
import sys
import time
import logging
import schedule
from datetime import datetime, date
from pathlib import Path

import config

logger = logging.getLogger(__name__)

# Track daily runs 
_daily_run_count = 0
_last_run_date = None


def _reset_daily_counter():
    """Reset run counter at midnight."""
    global _daily_run_count, _last_run_date
    today = date.today()
    if _last_run_date != today:
        _daily_run_count = 0
        _last_run_date = today


def scheduled_run(dry_run: bool = False, niche: str = None):
    """Execute a single scheduled pipeline run."""
    global _daily_run_count
    _reset_daily_counter()
    
    if _daily_run_count >= config.VIDEOS_PER_DAY:
        logger.info(f"📊 Daily limit reached ({config.VIDEOS_PER_DAY} videos). Skipping.")
        return
    
    _daily_run_count += 1
    logger.info(f"\n{'🔔' * 20}")
    logger.info(f"⏰ SCHEDULED RUN #{_daily_run_count}/{config.VIDEOS_PER_DAY} — {datetime.now()}")
    logger.info(f"{'🔔' * 20}\n")
    
    try:
        from main import run_pipeline
        result = run_pipeline(dry_run=dry_run, niche=niche)
        
        # Log success to history file
        history_file = config.LOGS_DIR / "upload_history.log"
        with open(history_file, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat()} | #{_daily_run_count} | "
                    f"{result.get('title', 'N/A')} | {result.get('video_url', 'N/A')}\n")
        
        logger.info(f"✅ Scheduled run #{_daily_run_count} complete!")
        
    except Exception as e:
        logger.error(f"💥 Scheduled run failed: {e}", exc_info=True)
        # Don't crash the scheduler — log and continue
        error_file = config.LOGS_DIR / "errors.log"
        with open(error_file, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat()} | RUN #{_daily_run_count} FAILED | {str(e)}\n")


def run_scheduler(dry_run: bool = False, niche: str = None):
    """Start the daily scheduler. Runs indefinitely until stopped."""
    logger.info("=" * 60)
    logger.info("📅 YouTube Auto Bot — Scheduler Started")
    logger.info(f"   Videos/day : {config.VIDEOS_PER_DAY}")
    logger.info(f"   Upload times: {config.UPLOAD_TIMES}")
    logger.info(f"   Niche      : {niche or config.CONTENT_NICHE}")
    logger.info(f"   Dry Run    : {dry_run}")
    logger.info(f"   Current Time: {datetime.now()}")
    logger.info("=" * 60)
    logger.info("\n💡 Press Ctrl+C to stop the scheduler.\n")

    # Schedule jobs at configured times
    for upload_time in config.UPLOAD_TIMES:
        upload_time = upload_time.strip()
        schedule.every().day.at(upload_time).do(
            scheduled_run, dry_run=dry_run, niche=niche
        )
        logger.info(f"   ⏰ Scheduled daily run at {upload_time}")

    # Also run immediately on first start
    logger.info("\n🚀 Running first video immediately...")
    scheduled_run(dry_run=dry_run, niche=niche)

    # Main loop
    try:
        while True:
            schedule.run_pending()
            next_run = schedule.next_run()
            if next_run:
                delta = next_run - datetime.now()
                hours, remainder = divmod(int(delta.total_seconds()), 3600)
                minutes, _ = divmod(remainder, 60)
                # Only log every 5 minutes to avoid spam
                if int(time.time()) % 300 == 0:
                    logger.info(f"⏳ Next run in {hours}h {minutes}m")
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        logger.info("\n\n🛑 Scheduler stopped by user.")
        sys.exit(0)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(config.LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    
    is_dry = "--dry-run" in sys.argv
    niche = None
    for i, arg in enumerate(sys.argv):
        if arg == "--niche" and i + 1 < len(sys.argv):
            niche = sys.argv[i + 1]
    
    run_scheduler(dry_run=is_dry, niche=niche)
