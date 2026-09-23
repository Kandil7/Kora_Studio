"""Assemble Episode 1 video from scene stills + TTS audio.

Uses FFmpeg to combine scene images with audio into a single video.
Each shot displays its scene still for the duration of its audio clip,
with a Ken Burns (pan/zoom) effect for visual interest.

Usage:
    python scripts/assemble_episode.py
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml

EPISODE_PATH = Path("ALAM_EL_KORA/EPISODES/S01/E01_beginning.yaml")
SCENES_DIR = Path("output/assets/scenes")
AUDIO_DIR = Path("output/assets/audio")
OUTPUT_DIR = Path("output/episodes/S01")


def get_audio_duration(audio_path: Path) -> float:
    """Get audio duration in seconds using ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(audio_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        data = json.loads(result.stdout)
        return float(data["format"]["duration"])
    return 5.0  # Default5 seconds


def create_shot_video(
    image_path: Path,
    audio_path: Path,
    output_path: Path,
    duration: float,
) -> bool:
    """Create a video clip from image + audio with Ken Burns effect."""
    # Ken Burns: slow zoom in from 100% to 110%
    cmd = [
        "ffmpeg",
        "-y",
        "-loop",
        "1",
        "-i",
        str(image_path),
        "-i",
        str(audio_path),
        "-c:v",
        "libx264",
        "-tune",
        "stillimage",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-pix_fmt",
        "yuv420p",
        "-vf",
        f"scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,zoompan=z='min(zoom+0.0005,1.1)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(duration * 24)}:s=1920x1080:fps=24",
        "-t",
        str(duration + 0.5),  # Add0.5s padding
        "-shortest",
        str(output_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0


def assemble_episode() -> None:
    """Assemble the full episode video."""
    with open(EPISODE_PATH, encoding="utf-8") as f:
        data = yaml.safe_load(f)

    episode = data["episode"]
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Temporary directory for individual clips
    clips_dir = OUTPUT_DIR / "clips"
    clips_dir.mkdir(exist_ok=True)

    clip_paths = []
    total_duration = 0.0

    print(f"Assembling Episode {episode['episode']}: {episode['title_en']}")
    print("=" * 60)

    for scene in episode["scenes"]:
        scene_id = scene["id"]
        print(f"\nScene: {scene['name']}")

        for shot in scene["shots"]:
            shot_id = shot["id"]
            char_id = shot["dialogue"]["character_id"]

            # Find image and audio
            image_path = SCENES_DIR / scene_id / f"{shot_id}.png"
            audio_path = AUDIO_DIR / f"{shot_id}_{char_id}.mp3"

            if not image_path.exists():
                print(f"  [SKIP] {shot_id}: image not found")
                continue
            if not audio_path.exists():
                print(f"  [SKIP] {shot_id}: audio not found")
                continue

            # Get audio duration
            duration = get_audio_duration(audio_path)
            total_duration += duration

            # Create clip
            clip_path = clips_dir / f"{shot_id}.mp4"
            print(f"  [{shot_id}] {duration:.1f}s - {shot['description'][:50]}...")

            success = create_shot_video(image_path, audio_path, clip_path, duration)
            if success:
                clip_paths.append(clip_path)
            else:
                print(f"    [FAIL] Could not create clip")

    if not clip_paths:
        print("\nNo clips generated!")
        return

    # Create concat file for FFmpeg
    concat_file = clips_dir / "concat.txt"
    with open(concat_file, "w") as f:
        for clip in clip_paths:
            f.write(f"file '{clip.resolve()}'\n")

    # Concatenate all clips
    final_output = OUTPUT_DIR / f"S01E01_{episode['title_en'].lower().replace(' ', '_')}.mp4"
    print(f"\nConcatenating {len(clip_paths)} clips...")
    print(f"Total duration: {total_duration:.1f}s ({total_duration / 60:.1f} min)")

    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_file),
        "-c:v",
        "libx264",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-pix_fmt",
        "yuv420p",
        str(final_output),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"\n[OK] Episode assembled: {final_output}")
        print(f"  Size: {final_output.stat().st_size / 1024 / 1024:.1f} MB")
    else:
        print(f"\n[FAIL] Assembly failed:")
        print(result.stderr[:500])


if __name__ == "__main__":
    assemble_episode()
