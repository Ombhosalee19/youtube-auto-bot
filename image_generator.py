"""
image_generator.py - Generates AI images using Pollinations.ai (100% FREE, no API key)
Falls back to Pexels stock images or procedural generation.
"""
import sys
import time
import logging
import requests
from pathlib import Path
from urllib.parse import quote
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
import config

logger = logging.getLogger(__name__)


def generate_pollinations_image(prompt: str, output_path: Path, width: int = 1080, height: int = 1920) -> bool:
    """Generate an image using Pollinations.ai — completely free, no API key needed."""
    try:
        # Pollinations.ai free image generation API
        encoded_prompt = quote(prompt)
        url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width={width}&height={height}&nologo=true"
        
        logger.info(f"   🎨 Pollinations.ai: generating image...")
        resp = requests.get(url, timeout=60, stream=True)
        
        if resp.status_code == 200:
            with open(output_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            # Verify it's a valid image
            img = Image.open(output_path)
            img.verify()
            logger.info(f"   ✅ Pollinations image saved: {output_path.name}")
            return True
        else:
            logger.warning(f"   ⚠️ Pollinations returned status {resp.status_code}")
            return False
    except Exception as e:
        logger.warning(f"   ⚠️ Pollinations failed: {e}")
        return False


def generate_pexels_image(query: str, output_path: Path) -> bool:
    """Fetch a stock image from Pexels API (free with API key)."""
    if not config.PEXELS_API_KEY or config.PEXELS_API_KEY == "your_pexels_api_key_here":
        return False
    
    try:
        headers = {"Authorization": config.PEXELS_API_KEY}
        resp = requests.get(
            f"https://api.pexels.com/v1/search?query={quote(query)}&per_page=1&orientation=portrait",
            headers=headers,
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
        
        if data.get("photos"):
            img_url = data["photos"][0]["src"]["portrait"]
            img_resp = requests.get(img_url, timeout=30)
            with open(output_path, "wb") as f:
                f.write(img_resp.content)
            logger.info(f"   ✅ Pexels image saved: {output_path.name}")
            return True
        return False
    except Exception as e:
        logger.warning(f"   ⚠️ Pexels failed: {e}")
        return False


def generate_procedural_image(prompt: str, output_path: Path, scene_index: int = 0) -> Path:
    """Generate a beautiful procedural background as fallback."""
    W, H = config.VIDEO_WIDTH, config.VIDEO_HEIGHT
    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)
    
    # Choose gradient from active color scheme
    gradients = config.ACTIVE_COLORS["gradients"]
    grad = gradients[scene_index % len(gradients)]
    
    # Parse hex colors
    def hex_to_rgb(h):
        h = h.lstrip("#")
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    
    c1 = hex_to_rgb(grad[0])
    c2 = hex_to_rgb(grad[1])
    
    # Draw gradient
    for y in range(H):
        ratio = y / H
        r = int(c1[0] + (c2[0] - c1[0]) * ratio)
        g = int(c1[1] + (c2[1] - c1[1]) * ratio)
        b = int(c1[2] + (c2[2] - c1[2]) * ratio)
        draw.line([(0, y), (W, y)], fill=(r, g, b))
    
    # Add some geometric shapes for visual interest
    import random
    random.seed(scene_index * 42)
    
    accent = hex_to_rgb(config.ACTIVE_COLORS["accent"])
    
    # Floating circles
    for _ in range(15):
        x = random.randint(0, W)
        y = random.randint(0, H)
        r = random.randint(20, 120)
        opacity = random.randint(20, 80)
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)
        color = (*accent, opacity)
        overlay_draw.ellipse([x-r, y-r, x+r, y+r], fill=color)
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    
    # Apply slight blur for a softer look
    img = img.filter(ImageFilter.GaussianBlur(radius=3))
    
    img.save(str(output_path), "JPEG", quality=90)
    logger.info(f"   ✅ Procedural background saved: {output_path.name}")
    return output_path


def generate_scene_images(scene_prompts: list[str], run_id: str, dry_run: bool = False) -> list[Path]:
    """Generate multiple scene images for the video."""
    scene_paths = []
    
    for i, prompt in enumerate(scene_prompts):
        output_path = config.OUTPUT_DIR / f"scene_{run_id}_{i:02d}.jpg"
        
        if dry_run:
            logger.info(f"   🧪 DRY RUN: scene {i+1}/{len(scene_prompts)}")
            # Create a small placeholder
            img = Image.new("RGB", (config.VIDEO_WIDTH, config.VIDEO_HEIGHT), (20, 20, 40))
            img.save(str(output_path), "JPEG")
            scene_paths.append(output_path)
            continue
        
        logger.info(f"   🖼️  Generating scene {i+1}/{len(scene_prompts)}: {prompt[:60]}...")
        
        # Try Pollinations.ai first (free, no key)
        success = generate_pollinations_image(
            prompt + ", high quality digital art, vibrant, 4k",
            output_path
        )
        
        if not success:
            # Try Pexels (free with key)
            keywords = " ".join(prompt.split()[:5])
            success = generate_pexels_image(keywords, output_path)
        
        if not success:
            # Procedural fallback (always works)
            generate_procedural_image(prompt, output_path, scene_index=i)
        
        scene_paths.append(output_path)
        
        # Small delay between Pollinations requests to be polite
        if i < len(scene_prompts) - 1:
            time.sleep(2)
    
    logger.info(f"✅ Generated {len(scene_paths)} scene images")
    return scene_paths


# Legacy function for backward compatibility
def generate_background_image(main_character: str, output_path: Path = None, dry_run: bool = False) -> Path:
    """Legacy wrapper — generates a single background image."""
    output_path = output_path or (config.OUTPUT_DIR / "background.jpg")
    prompts = [f"Digital illustration of {main_character}, vibrant colors, dramatic lighting, modern art style"]
    paths = generate_scene_images(prompts, "legacy", dry_run=dry_run)
    
    if paths and paths[0] != output_path:
        import shutil
        shutil.copy2(paths[0], output_path)
    
    return output_path


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    prompts = [
        "Digital illustration of the human brain glowing with electric blue neural connections, cosmic background",
        "Colorful infographic showing brain facts, modern flat design, vibrant colors",
        "Dramatic 3D visualization of neurons firing, neon purple and blue",
        "Abstract digital art of knowledge and discovery, gold and blue cosmic theme",
    ]
    generate_scene_images(prompts, "test", dry_run=("--dry-run" in sys.argv))
