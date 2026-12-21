import os
import json
import subprocess

# Change these paths
TV_SHOWS_DIR = r"G:\TV Shows"
OUTPUT_FILE = r"h264_files_tv_shows.txt"

# Video file extensions to check
VIDEO_EXTENSIONS = {
    ".mkv", ".mp4", ".avi", ".mov", ".wmv",
    ".m4v", ".ts", ".m2ts", ".flv", ".webm"
}


def to_number(value):
    """Convert an ffprobe value to float, or None if missing/N/A."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def get_video_info(file_path):
    """Return (codec, video_mbps) for the first video stream, or (None, None) on error."""
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v", "error",
                "-select_streams", "v:0",
                "-show_entries", "stream=codec_name,bit_rate:stream_tags:format=duration,size",
                "-of", "json",
                file_path,
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )

        data = json.loads(result.stdout or "{}")
        streams = data.get("streams", [])
        if not streams:
            return None, None

        stream = streams[0]
        codec = stream.get("codec_name", "").lower()

        # 1) Bitrate reported for the video stream itself (common in MP4)
        bitrate = to_number(stream.get("bit_rate"))

        # 2) MKV files usually store it in a BPS tag instead
        if bitrate is None:
            tags = {k.upper(): v for k, v in stream.get("tags", {}).items()}
            bitrate = to_number(tags.get("BPS") or tags.get("BPS-ENG"))

        # 3) Fallback: whole file size / duration (includes audio, so slightly high)
        if bitrate is None:
            fmt = data.get("format", {})
            duration = to_number(fmt.get("duration"))
            size = to_number(fmt.get("size")) or os.path.getsize(file_path)
            if duration:
                bitrate = size * 8 / duration

        mbps = bitrate / 1_000_000 if bitrate else None
        return codec, mbps

    except Exception:
        print(f"Error occurred in trying to scan: {file_path}")
        return None, None


def main():
    count = 0

    with open(OUTPUT_FILE, "w", encoding="utf-8") as outfile:
        outfile.write("Path\tVideo Bitrate\n")

        for root, _, files in os.walk(TV_SHOWS_DIR):
            for file in files:
                if os.path.splitext(file)[1].lower() in VIDEO_EXTENSIONS:
                    full_path = os.path.join(root, file)
                    codec, mbps = get_video_info(full_path)

                    if codec == "h264":
                        count += 1
                        rate = f"{mbps:.1f}Mbps" if mbps is not None else "Unknown"
                        line = f"{full_path}\t{rate}"
                        outfile.write(line + "\n")
                        print(f"Found H.264: {full_path} ({rate})")

    print(f"\nDone! {count} H.264 files. Results saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
