import os
import json
import subprocess
import sys
from urllib.parse import urlparse

script_path = ""
script_dir = ""


def remove_first_9_bytes(input_file, output_file, buffer_size=8192):
    with open(input_file, "rb") as fin, open(output_file, "wb") as fout:
        fin.seek(9)

        while True:
            chunk = fin.read(buffer_size)
            if not chunk:
                break
            fout.write(chunk)


def get_video_name(folder_path):
    for filename in os.listdir(folder_path):
        if filename == ".videoInfo":
            file_path = os.path.join(folder_path, filename)

            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            if data["groupTitle"] != data["title"]:
                video_name = os.path.join(data["groupTitle"], data["title"])
            else:
                video_name = data["title"]

            return video_name


def get_m4s_filenames(folder_path):
    filenames = []

    for filename in os.listdir(folder_path):
        file_path = os.path.join(folder_path, filename)

        if filename != ".playurl":
            continue

        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if "result" in data:
            data = data["result"]
        elif "data" in data:
            data = data["data"]
        else:
            return (None, None)

        for m4s_type in ["video", "audio"]:
            base_url = data["dash"][m4s_type][0]["base_url"]

            parsed_url = urlparse(base_url)
            filename = os.path.basename(parsed_url.path)

            filenames.append(os.path.join(folder_path, filename))

        return (filenames[0], filenames[1])


def merge_video_audio(video_file, audio_file, output_file):
    ffmpeg_path = os.path.join(script_dir, "ffmpeg", "ffmpeg")
    subprocess.run(
        [
            ffmpeg_path,
            "-y",
            "-i",
            video_file,
            "-i",
            audio_file,
            "-c:v",
            "copy",
            "-c:a",
            "copy",
            output_file,
        ]
    )


def process_video(input_folder, output_folder):
    print(f"\nProcessing video in folder: {input_folder}")

    tmp_folder = output_folder
    video_name = get_video_name(input_folder) + ".mp4"
    video_path = os.path.join(output_folder, video_name)

    if os.path.exists(video_path):
        print(f"Video already exists: {video_path}")
        return
    else:
        os.makedirs(os.path.dirname(video_path), exist_ok=True)

    (mp4name, mp3name) = get_m4s_filenames(input_folder)
    if not mp4name or not mp3name:
        print("Could not find m4s files")
        return

    mp4_path = os.path.join(tmp_folder, "video.mp4")
    mp3_path = os.path.join(tmp_folder, "audio.mp4")

    remove_first_9_bytes(mp4name, mp4_path)
    remove_first_9_bytes(mp3name, mp3_path)

    merge_video_audio(mp4_path, mp3_path, video_path)

    os.remove(mp4_path)
    os.remove(mp3_path)

    print(f"\nMerge completed successfully: {video_name}\n")


if __name__ == "__main__":
    script_path = sys.argv[0]
    script_dir = os.path.dirname(script_path)

    if len(sys.argv) < 2:
        print(f"Usage: {script_path} <bilibili_folder> [<output_folder>]")
        sys.exit(1)

    input_folder = sys.argv[1]
    if not os.path.exists(input_folder):
        print(f"Folder does not exist: {input_folder}")
        sys.exit(1)

    if len(sys.argv) > 2:
        output_folder = sys.argv[2]
    else:
        output_folder = os.path.dirname(input_folder)

    for dirpath, dirnames, filenames in os.walk(input_folder):
        if "videoInfo.json" in filenames:
            process_video(dirpath, output_folder)
