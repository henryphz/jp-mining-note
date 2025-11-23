import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
load_dotenv(dotenv_path)

BASE_URL = "https://api.wanikani.com/v2/subjects"
RADICAL_URL = f"{BASE_URL}?object=radical"

API_TOKEN = os.getenv("API_KEY")
FILE_NAME = "api_result.json"
MINIFIED_NAME = "_kanji_data.json"
DATA_PATH = "/home/henry/Projects/jp-mining-note/data/"
OUTPUT_PATH = Path(f"{DATA_PATH}{FILE_NAME}")
MEDIA_PATH = Path("/home/henry/Projects/jp-mining-note/media/")
# need to fix this


def main():
    parser = argparse.ArgumentParser(description="Wanikani Data Manager for Anki")
    parser.add_argument(
        "--token",
        type=str,
        default=API_TOKEN,
        help="Wanikani API V2 Token",
    )

    parser.add_argument(
        "--full-json", action="store_true", help="Download full json database from API"
    )
    parser.add_argument("--minify", action="store_true", help="Optimize Output Json")
    parser.add_argument(
        "--outdir",
        type=str,
        default=DATA_PATH,
        help="Directory to save the file (default: ../data)",
    )
    parser.add_argument(
        "--radical-svg", action="store_true", help="Download Radical SVGs"
    )
    args = parser.parse_args()
    outpu_dir = Path(args.outdir)
    # Make it so that one argument is required in list and fast without checking for element
    # if not args.minify and not args.full_json:
    #     parser.error("You must provide at least one mode: --minify or --full")
    if args.full_json:
        fetch_all_wanikani_data()
    if args.minify:
        minify_data(FILE_NAME, MINIFIED_NAME)
    if args.radical_svg:
        fetch_radical_svgs()


def fetch_all_wanikani_data():
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    headers = {
        "Authorization": f"Bearer {API_TOKEN}",
        # "Wanikani-Revision": "20170710"
    }

    next_url = "https://api.wanikani.com/v2/subjects"

    master_list = []
    page_count = 1

    print("Starting download...")

    # loop until Null
    while next_url:
        print(f"Fetching page {page_count}...")
        response = requests.get(next_url, headers=headers)
        if response.status_code != 200:
            print(f"Error: {response.status_code}")
            break
        data = response.json()
        if page_count == 1:
            with open(f"{DATA_PATH}test.json", "w", encoding="utf-8") as t:
                json.dump(data, t, ensure_ascii=False, indent=4)
        master_list.extend(data["data"])

        next_url = data["pages"]["next_url"]
        page_count += 1

    print(f"Finished. Saving {len(master_list)} items to {OUTPUT_PATH}...")

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(master_list, f, ensure_ascii=False, indent=4)


def minify_data(input_file: str, output_file: str):
    primary_only = True
    data_by_id = {}
    id_by_char = {}

    with open(f"{DATA_PATH}{input_file}") as json_data:
        d = json.load(json_data)
        for d_entry in d:
            entry = {}
            data = d_entry.get("data", {})
            obj_id = d_entry.get("id")
            char = data.get("characters")
            if d_entry["object"] != "vocabuluary":
                entry = {
                    "object": d_entry.get("object"),
                    "slug": data.get("slug"),
                    "characters": char,
                    "level": data.get("level"),
                    "meanings": [
                        r["meaning"]
                        for r in data.get("meanings", [])
                        if not primary_only or r["primary"]
                    ],
                    "radicals": data.get("component_subject_ids", []),
                    "similar": data.get("visually_similar_subject_ids"),
                    "meaning_mnemonic": data.get("meaning_mnemonic"),
                    "reading_mnemonic": data.get("reading_mnemonic"),
                }
            if d_entry["object"] == "kanji":
                entry.update(
                    {
                        "primary-reading": [
                            {"type": r["type"], "val": r["reading"]}
                            for r in data.get("readings", [])
                            if r["primary"]
                        ],
                        "on": [
                            r["reading"]
                            for r in data.get("readings", [])
                            if r["type"] == "onyomi" and not r["primary"]
                        ],
                        "kun": [
                            r["reading"]
                            for r in data.get("readings", [])
                            if r["type"] == "kunyomi" and not r["primary"]
                        ],
                    }
                )
                if char:
                    id_by_char[char] = obj_id
            if d_entry["object"] == "radical":
                entry["makes_up"] = data.get("amalgamation_subject_ids")
            if entry:
                data_by_id[obj_id] = entry
        final_output = {"items": data_by_id, "index": id_by_char}
        with open(MEDIA_PATH / output_file, "w", encoding="utf-8") as f:
            json.dump(final_output, f, ensure_ascii=False, separators=(",", ":"))


def fetch_radical_svgs():
    print("Scanning for Image Radicals...")
    with open(OUTPUT_PATH, "r", encoding="utf-8") as f:
        d = json.load(f)
    count = 0
    for d_entry in d:
        if d_entry["object"] != "radical":
            continue
        data = d_entry.get("data", {})

        images = data.get("character_images", [])
        target_img = next(
            (img for img in images if img["content_type"] == "image/svg+xml"), None
        )

        if target_img:
            download_url = target_img["url"]
            r_id = d_entry["id"]

            filename = f"_wk_rad_{r_id}.svg"
            file_path = Path(MEDIA_PATH) / filename

            if not file_path.exists():
                print(f"Downloading {filename}...")
                try:
                    img_res = requests.get(download_url)
                    if img_res.status_code == 200:
                        with open(file_path, "wb") as f:
                            f.write(img_res.content)
                        count += 1
                    else:
                        print(f"Failed to download {filename}: {img_res.status_code}")

                except Exception as e:
                    print(f"Error downloading {filename}: {e}")
            else:
                # print(f"Skipping {filename} (Exists)")
                pass

    print(f"Finished. Downloaded {count} new radical images.")


if __name__ == "__main__":
    main()
