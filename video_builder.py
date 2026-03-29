"""
video_builder.py - Assembles animated YouTube Shorts with multi-scene transitions,
dynamic subtitles, particle effects, and polished visual design.
Uses MoviePy + Pillow + NumPy — all free, no external paid services.
"""
import sys
import math
import random
import logging
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from moviepy import AudioFileClip, VideoClip
import config

logger = logging.getLogger(__name__)

W, H = config.VIDEO_WIDTH, config.VIDEO_HEIGHT


# ── VTT / SRT Parser ────────────────────────────────────────
def parse_vtt_timestamps(vtt_path: Path) -> list[dict]:
    """Parse VTT/SRT into [{'start': sec, 'end': sec, 'text': str}]."""
    subs = []
    if not vtt_path.exists():
        return subs

    text = vtt_path.read_text(encoding="utf-8")
    blocks = text.split("\n\n")
    for block in blocks:
        lines = block.strip().split("\n")
        time_line = None
        for line in lines:
            if "-->" in line:
                time_line = line
                break

        if time_line:
            start_str, end_str = time_line.split(" --> ")

            def to_sec(s):
                s = s.replace(",", ".").strip()
                parts = s.split(":")
                if len(parts) == 3:
                    h, m, rest = parts
                    sec_parts = rest.split(".")
                    sec = sec_parts[0]
                    ms = sec_parts[1] if len(sec_parts) > 1 else "0"
                    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000.0
                return 0.0

            text_lines = " ".join(
                [l for l in lines if l and not l.strip().isdigit() and "-->" not in l and l.strip() != "WEBVTT"]
            ).strip()
            if text_lines:
                subs.append({
                    "start": to_sec(start_str),
                    "end": to_sec(end_str),
                    "text": text_lines.upper(),
                })
    return subs


def get_active_subtitle(t: float, subs: list[dict]) -> tuple[str, float]:
    """Find which subtitle is active at time t. Returns (text, progress 0-1)."""
    for sub in subs:
        if sub["start"] <= t <= sub["end"]:
            progress = (t - sub["start"]) / max(sub["end"] - sub["start"], 0.01)
            return sub["text"], progress
    return "", 0.0


# ── Visual Effects ───────────────────────────────────────────

class ParticleSystem:
    """Floating particles / sparkle overlay."""
    def __init__(self, count: int = 30, seed: int = 42):
        rng = random.Random(seed)
        accent = config.ACTIVE_COLORS["accent"].lstrip("#")
        ar, ag, ab = int(accent[:2], 16), int(accent[2:4], 16), int(accent[4:6], 16)
        
        self.particles = []
        for _ in range(count):
            self.particles.append({
                "x": rng.uniform(0, W),
                "y": rng.uniform(0, H),
                "vx": rng.uniform(-0.3, 0.3),
                "vy": rng.uniform(-0.8, -0.2),
                "size": rng.uniform(2, 6),
                "alpha": rng.randint(40, 120),
                "color": (
                    min(255, ar + rng.randint(-30, 30)),
                    min(255, ag + rng.randint(-30, 30)),
                    min(255, ab + rng.randint(-30, 30)),
                ),
                "phase": rng.uniform(0, 2 * math.pi),
            })

    def render(self, draw: ImageDraw.Draw, t: float):
        for p in self.particles:
            x = (p["x"] + p["vx"] * t * 60) % W
            y = (p["y"] + p["vy"] * t * 60) % H
            # Pulsing size
            size = p["size"] * (1.0 + 0.3 * math.sin(t * 2 + p["phase"]))
            alpha = int(p["alpha"] * (0.5 + 0.5 * math.sin(t * 3 + p["phase"])))
            color = (*p["color"], max(0, min(255, alpha)))
            draw.ellipse(
                [x - size, y - size, x + size, y + size],
                fill=color,
            )


def draw_progress_bar(draw: ImageDraw.Draw, t: float, duration: float):
    """Thin animated progress bar at the bottom."""
    bar_h = 6
    progress = t / max(duration, 0.01)
    bar_w = int(W * progress)
    
    accent = config.ACTIVE_COLORS["accent"].lstrip("#")
    ar, ag, ab = int(accent[:2], 16), int(accent[2:4], 16), int(accent[4:6], 16)
    
    # Background bar
    draw.rectangle([0, H - bar_h, W, H], fill=(30, 30, 30, 180))
    # Progress bar
    draw.rectangle([0, H - bar_h, bar_w, H], fill=(ar, ag, ab, 220))


def draw_vignette(img: Image.Image) -> Image.Image:
    """Add dark vignette effect on top and bottom for readability."""
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    # Top gradient (dark → transparent)
    for y in range(300):
        alpha = int(180 * (1 - y / 300))
        draw.line([(0, y), (W, y)], fill=(0, 0, 0, alpha))
    
    # Bottom gradient (transparent → dark)
    for y in range(H - 400, H):
        alpha = int(200 * ((y - (H - 400)) / 400))
        draw.line([(0, y), (W, y)], fill=(0, 0, 0, alpha))
    
    return Image.alpha_composite(img.convert("RGBA"), overlay)


def draw_watermark(draw: ImageDraw.Draw, t: float, duration: float):
    """Draw animated channel watermark."""
    # Fade in during first 2 seconds, fade out last 2 seconds
    if t < 2:
        alpha = int(180 * (t / 2))
    elif t > duration - 2:
        alpha = int(180 * ((duration - t) / 2))
    else:
        alpha = 180
    
    alpha = max(0, min(255, alpha))
    
    try:
        wm_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 36)
    except Exception:
        wm_font = ImageFont.load_default()
    
    draw.text((40, 50), config.WATERMARK_TEXT, font=wm_font, fill=(255, 255, 255, alpha))


def draw_subtitle(draw: ImageDraw.Draw, text: str, progress: float, t: float, font: ImageFont.FreeTypeFont):
    """Draw animated subtitle with pop-in effect."""
    if not text:
        return
    
    # Word wrapping — max ~15 chars per line for big text
    words = text.split()
    lines = []
    current_line = ""
    for word in words:
        test_line = f"{current_line} {word}".strip()
        if len(test_line) > 15:
            if current_line:
                lines.append(current_line)
            current_line = word
        else:
            current_line = test_line
    if current_line:
        lines.append(current_line)
    
    # Pop-in animation scale
    pop_scale = min(1.0, progress * 5)  # Quick pop-in
    if pop_scale < 1.0:
        scale = 0.8 + 0.2 * pop_scale
    else:
        scale = 1.0
    
    # Calculate total text block height
    line_spacing = int(config.SUBTITLE_FONT_SIZE * 1.2)
    total_height = len(lines) * line_spacing
    
    # Position: lower-center area of the screen
    start_y = H // 2 + 250 - total_height // 2
    
    accent = config.ACTIVE_COLORS["accent"].lstrip("#")
    glow_r, glow_g, glow_b = int(accent[:2], 16), int(accent[2:4], 16), int(accent[4:6], 16)
    
    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font)
        text_w = bbox[2] - bbox[0]
        x = (W - text_w) // 2
        y = start_y + i * line_spacing
        
        stroke = config.SUBTITLE_OUTLINE_WIDTH
        
        # Glow effect (subtle colored shadow)
        for dx in range(-stroke - 2, stroke + 3):
            for dy in range(-stroke - 2, stroke + 3):
                if abs(dx) > stroke or abs(dy) > stroke:
                    draw.text((x + dx, y + dy), line, font=font,
                              fill=(glow_r, glow_g, glow_b, 60))
        
        # Black outline 
        for dx in range(-stroke, stroke + 1):
            for dy in range(-stroke, stroke + 1):
                if dx != 0 or dy != 0:
                    draw.text((x + dx, y + dy), line, font=font, fill=(0, 0, 0, 255))
        
        # Main text (white)
        draw.text((x, y), line, font=font, fill=(255, 255, 255, 255))


def draw_emoji_overlay(draw: ImageDraw.Draw, t: float, duration: float):
    """Floating emoji during key moments."""
    emojis = config.ACTIVE_NICHE["emoji_set"]
    
    # Show emojis at certain intervals
    interval = duration / 6
    phase = t % interval
    
    if phase < 1.5:  # Show for 1.5 seconds every interval
        rng = random.Random(int(t / interval) * 100)
        emoji = emojis[rng.randint(0, len(emojis) - 1)]
        
        try:
            emoji_font = ImageFont.truetype("C:/Windows/Fonts/seguiemj.ttf", 80)
        except Exception:
            return  # Skip if emoji font not available
        
        # Float upward animation
        x = rng.randint(50, W - 150)
        base_y = H - 400
        y = base_y - int(phase * 100)
        alpha = int(255 * (1 - phase / 1.5))
        
        draw.text((x, y), emoji, font=emoji_font, fill=(255, 255, 255, max(0, alpha)))


# ── Scene Management ─────────────────────────────────────────

def load_and_prepare_scenes(scene_paths: list[Path]) -> list[Image.Image]:
    """Load scene images and resize them to fill the video frame."""
    scenes = []
    for path in scene_paths:
        try:
            img = Image.open(str(path)).convert("RGBA")
            
            # Resize to fill frame (cover mode)
            aspect_img = img.width / img.height
            aspect_vid = W / H
            
            if aspect_img > aspect_vid:
                new_h = H
                new_w = int(H * aspect_img)
            else:
                new_w = W
                new_h = int(W / aspect_img)
            
            img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            
            # Center crop to exact dimensions
            left = (new_w - W) // 2
            top = (new_h - H) // 2
            img = img.crop((left, top, left + W, top + H))
            
            scenes.append(img)
        except Exception as e:
            logger.warning(f"⚠️ Failed to load scene {path}: {e}")
            # Create fallback solid color
            img = Image.new("RGBA", (W, H), (20, 20, 40, 255))
            scenes.append(img)
    
    if not scenes:
        scenes.append(Image.new("RGBA", (W, H), (20, 20, 40, 255)))
    
    return scenes


def get_scene_frame(scenes: list[Image.Image], t: float, duration: float) -> Image.Image:
    """Get the current scene with Ken Burns effect and crossfade transitions."""
    if not scenes:
        return Image.new("RGBA", (W, H), (20, 20, 40, 255))
    
    num_scenes = len(scenes)
    scene_duration = duration / num_scenes
    transition_time = min(config.SCENE_TRANSITION_DURATION, scene_duration * 0.3)
    
    # Which scene are we in?
    scene_idx = min(int(t / scene_duration), num_scenes - 1)
    scene_progress = (t - scene_idx * scene_duration) / scene_duration
    
    # Ken Burns: slow zoom + pan
    def ken_burns(img: Image.Image, progress: float, seed: int) -> Image.Image:
        rng = random.Random(seed)
        zoom_start = 1.0
        zoom_end = 1.12
        zoom = zoom_start + (zoom_end - zoom_start) * progress
        
        # Pan direction varies per scene
        pan_x = rng.choice([-1, 1]) * progress * 30
        pan_y = rng.choice([-1, 1]) * progress * 20
        
        crop_w = int(W / zoom)
        crop_h = int(H / zoom)
        cx = W // 2 + int(pan_x)
        cy = H // 2 + int(pan_y)
        
        left = max(0, cx - crop_w // 2)
        top = max(0, cy - crop_h // 2)
        right = min(W, left + crop_w)
        bottom = min(H, top + crop_h)
        
        cropped = img.crop((left, top, right, bottom))
        return cropped.resize((W, H), Image.Resampling.BILINEAR)
    
    current_scene = ken_burns(scenes[scene_idx], scene_progress, scene_idx)
    
    # Crossfade transition
    time_in_scene = t - scene_idx * scene_duration
    time_to_next = scene_duration - time_in_scene
    
    if time_to_next < transition_time and scene_idx < num_scenes - 1:
        # Blending with next scene
        next_idx = scene_idx + 1
        next_scene = ken_burns(scenes[next_idx], 0.0, next_idx)
        blend_alpha = 1.0 - (time_to_next / transition_time)
        current_scene = Image.blend(current_scene, next_scene, blend_alpha)
    
    return current_scene


# ── Main Video Builder ───────────────────────────────────────

def build_video(
    scene_paths: list[Path] = None,
    audio_path: Path = None,
    vtt_path: Path = None,
    output_path: Path = None,
    # Legacy params (backward compatibility)
    image_path: Path = None,
    dry_run: bool = False,
) -> Path:
    """Build an animated YouTube Shorts video with multi-scene transitions."""
    output_path = output_path or (config.OUTPUT_DIR / "final_shorts.mp4")

    # Legacy: if only image_path provided, use it as single scene
    if scene_paths is None and image_path is not None:
        scene_paths = [image_path]

    if dry_run:
        logger.info(f"🧪 DRY RUN: Would build animated video at {output_path}")
        output_path.touch()
        return output_path

    logger.info("🎬 Building animated Shorts video...")
    
    # Load audio
    audio = AudioFileClip(str(audio_path))
    duration = audio.duration
    
    # Parse subtitles
    subs = parse_vtt_timestamps(vtt_path)
    logger.info(f"   Audio: {duration:.1f}s | Subtitles: {len(subs)} segments")
    
    # Load and prepare scene images
    scenes = load_and_prepare_scenes(scene_paths or [])
    logger.info(f"   Scenes loaded: {len(scenes)}")
    
    # Initialize effects
    particles = ParticleSystem(count=25, seed=42)
    
    # Load subtitle font
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", config.SUBTITLE_FONT_SIZE)
    except Exception:
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", config.SUBTITLE_FONT_SIZE)
        except Exception:
            font = ImageFont.load_default()
    
    def make_frame(t):
        # 1. Get current scene with Ken Burns + transitions
        frame = get_scene_frame(scenes, t, duration)
        
        # 2. Apply vignette (dark edges for readability)
        frame = draw_vignette(frame)
        
        # 3. Create overlay for effects
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        
        # 4. Draw particles
        particles.render(overlay_draw, t)
        
        # 5. Draw progress bar
        draw_progress_bar(overlay_draw, t, duration)
        
        # 6. Draw watermark
        draw_watermark(overlay_draw, t, duration)
        
        # 7. Draw subtitles
        sub_text, sub_progress = get_active_subtitle(t, subs)
        draw_subtitle(overlay_draw, sub_text, sub_progress, t, font)
        
        # 8. Draw emoji overlay
        draw_emoji_overlay(overlay_draw, t, duration)
        
        # 9. Composite everything
        frame = Image.alpha_composite(frame.convert("RGBA"), overlay)
        
        return np.array(frame.convert("RGB"))

    video = VideoClip(make_frame, duration=duration)
    video = video.with_audio(audio)

    logger.info(f"💾 Rendering final video → {output_path.name}...")
    video.write_videofile(
        str(output_path),
        fps=config.VIDEO_FPS,
        codec="libx264",
        audio_codec="aac",
        temp_audiofile=str(config.OUTPUT_DIR / "temp_audio.m4a"),
        remove_temp=True,
        ffmpeg_params=["-pix_fmt", "yuv420p"],
        logger=None,
    )

    size_mb = output_path.stat().st_size / (1024 * 1024)
    logger.info(f"✅ Video ready: {output_path.name} ({size_mb:.1f} MB)")
    return output_path


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Test with existing scene images
    test_scenes = sorted(config.OUTPUT_DIR.glob("scene_*.jpg"))
    if test_scenes:
        build_video(
            scene_paths=test_scenes,
            audio_path=config.OUTPUT_DIR / "voiceover.mp3",
            vtt_path=config.OUTPUT_DIR / "subtitles.vtt",
            dry_run=("--dry-run" in sys.argv),
        )
    else:
        print("No scene images found. Run image_generator.py first.")
