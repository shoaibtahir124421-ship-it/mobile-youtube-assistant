import subprocess
import textwrap
from pathlib import Path


def render_text_video(
    title: str,
    script: str,
    output_dir: str = "rendered",
    duration: int = 45,
) -> Path:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    video = output / f"{title[:48].replace('/', '-')}.mp4"

    safe_title = title.replace("'", "").replace(":", "-")
    safe_script = " ".join(script.split())[:180].replace("'", "")
    filter_text = textwrap.shorten(
        f"{safe_title}\\n{safe_script}",
        width=100,
        placeholder="...",
    ).replace("\n", "\\n")

    command = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=#101827:s=1280x720:d=45",
        "-vf",
        f"drawtext=text='{filter_text}':fontcolor=white:fontsize=42:x=(w-text_w)/2:y=(h-text_h)/2",
        "-t",
        str(duration),
        "-r",
        "30",
        "-pix_fmt",
        "yuv420p",
        "-an",
        str(video),
    ]
    subprocess.run(command, check=True, capture_output=True)
    return video


def quality_gate(
    title: str,
    script: str,
    rights_confirmed: bool,
) -> tuple[bool, str]:
    if len(title.strip()) < 8:
        return False, "Title is too short"
    if len(script.strip()) < 100:
        return False, "Script is too short or incomplete"
    if not rights_confirmed:
        return False, "Rights or source clearance is not confirmed"
    if "guaranteed" in script.lower() or "get rich" in script.lower():
        return False, "Script contains prohibited earnings claims"
    return True, "Quality gates passed"
