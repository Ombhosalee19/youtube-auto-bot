"""
tts_generator.py - Generates Edge TTS audio AND dynamic VTT subtitles
100% FREE — uses Microsoft Edge neural voices via edge-tts library.
"""
import sys
import asyncio
import logging
from pathlib import Path
import edge_tts
import config

logger = logging.getLogger(__name__)


async def _synthesize_with_subtitles(text: str, audio_path: Path, vtt_path: Path, voice: str, rate: str, pitch: str):
    """Generate audio and word-level subtitles using Edge TTS."""
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    submaker = edge_tts.SubMaker()

    with open(audio_path, "wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                submaker.feed(chunk)

    # Generate SRT subtitles (word-level timing)
    srt_content = submaker.get_srt()
    with open(vtt_path, "w", encoding="utf-8") as vtt_file:
        vtt_file.write(srt_content)
    
    logger.info(f"   Generated {len(srt_content.split(chr(10)))} subtitle lines")


def generate_voiceover(
    script_text: str,
    output_audio_path: Path = None,
    output_vtt_path: Path = None,
    dry_run: bool = False,
) -> tuple[Path, Path]:
    """Generate voiceover audio and subtitles from script text."""
    output_audio_path = output_audio_path or (config.OUTPUT_DIR / "voiceover.mp3")
    output_vtt_path = output_vtt_path or (config.OUTPUT_DIR / "subtitles.vtt")

    if dry_run:
        output_audio_path.touch()
        output_vtt_path.write_text(
            "1\n00:00:00,000 --> 00:00:02,000\nMock Subtitles\n\n"
            "2\n00:00:02,000 --> 00:00:04,000\nFor Testing\n"
        )
        logger.info(f"🧪 DRY RUN: Mock audio & subtitles created")
        return output_audio_path, output_vtt_path

    logger.info(f"🗣️ Generating TTS voiceover ({config.TTS_VOICE})...")
    logger.info(f"   Script length: {len(script_text)} chars, ~{len(script_text.split())} words")
    
    try:
        asyncio.run(_synthesize_with_subtitles(
            script_text,
            output_audio_path,
            output_vtt_path,
            config.TTS_VOICE,
            config.TTS_RATE,
            config.TTS_PITCH,
        ))
    except Exception as e:
        logger.error(f"❌ TTS generation failed: {e}")
        raise

    audio_size = output_audio_path.stat().st_size / 1024
    logger.info(f"✅ Audio saved: {output_audio_path.name} ({audio_size:.0f} KB)")
    logger.info(f"✅ Subtitles saved: {output_vtt_path.name}")
    return output_audio_path, output_vtt_path


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_text = (
        "Did you know that the human brain uses twenty percent of your body's total energy? "
        "That's absolutely mind-blowing when you think about it! "
        "Follow for more amazing facts every day!"
    )
    generate_voiceover(test_text, dry_run=("--dry-run" in sys.argv))
