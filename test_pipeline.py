"""
test_pipeline.py - Test each step of the pipeline individually
"""
import logging
import sys

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", handlers=[logging.StreamHandler()])
log = logging.getLogger()

def test_script_generation():
    log.info("=" * 50)
    log.info("TEST: Script Generation (Gemini)")
    from script_writer import generate_script
    s = generate_script("Mind-Blowing Facts About the Human Brain", summary="The brain uses 20 percent of body energy")
    title = s.get("title", "N/A")
    words = len(s.get("full_script", "").split())
    scenes = len(s.get("scene_prompts", []))
    print(f"  Title: {title}")
    print(f"  Script words: {words}")
    print(f"  Scenes: {scenes}")
    assert words > 20, "Script too short!"
    assert scenes >= 2, "Not enough scenes!"
    log.info("PASS: Script Generation")
    return s

def test_tts(script_text):
    log.info("=" * 50)
    log.info("TEST: TTS Voice Generation")
    from tts_generator import generate_voiceover
    audio, vtt = generate_voiceover(script_text)
    audio_kb = audio.stat().st_size / 1024
    vtt_bytes = vtt.stat().st_size
    print(f"  Audio: {audio_kb:.0f} KB")
    print(f"  Subtitles: {vtt_bytes} bytes")
    assert audio_kb > 5, "Audio file too small!"
    assert vtt_bytes > 10, "VTT file too small!"
    log.info("PASS: TTS Generation")
    return audio, vtt

def test_image_generation():
    log.info("=" * 50)
    log.info("TEST: AI Image Generation (Pollinations.ai)")
    from image_generator import generate_scene_images
    prompts = [
        "Digital illustration of the human brain glowing with electric blue neurons, cosmic background, 4k art",
        "Colorful infographic about brain facts, modern flat design, vibrant neon colors",
    ]
    paths = generate_scene_images(prompts, "test")
    for p in paths:
        size_kb = p.stat().st_size / 1024
        print(f"  Scene: {p.name} ({size_kb:.0f} KB)")
        assert size_kb > 1, f"Image {p.name} too small!"
    log.info("PASS: Image Generation")
    return paths

def test_video_build(scenes, audio, vtt):
    log.info("=" * 50)
    log.info("TEST: Video Builder")
    from video_builder import build_video
    import config
    output = config.OUTPUT_DIR / "test_video.mp4"
    result = build_video(scene_paths=scenes, audio_path=audio, vtt_path=vtt, output_path=output)
    size_mb = result.stat().st_size / (1024 * 1024)
    print(f"  Video: {result.name} ({size_mb:.1f} MB)")
    assert size_mb > 0.1, "Video file too small!"
    log.info("PASS: Video Builder")
    return result

if __name__ == "__main__":
    skip_video = "--skip-video" in sys.argv
    
    try:
        # Test 1: Script
        script = test_script_generation()
        
        # Test 2: TTS
        audio, vtt = test_tts(script["full_script"])
        
        # Test 3: Images
        scenes = test_image_generation()
        
        # Test 4: Video (optional, takes a while)
        if not skip_video:
            video = test_video_build(scenes, audio, vtt)
        else:
            log.info("SKIPPED: Video Build (--skip-video)")
        
        print("\n" + "=" * 50)
        print("ALL TESTS PASSED!")
        print("=" * 50)
        
    except Exception as e:
        log.error(f"TEST FAILED: {e}", exc_info=True)
        sys.exit(1)
