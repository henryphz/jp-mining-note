#!/usr/bin/env python3

"""
Streamlined build and install script for JP Mining Note

This script combines the build and install process into a single command,
ensuring that SCSS changes are properly compiled and deployed to Anki.

Usage:
    python tools/build_and_install.py
    python tools/build_and_install.py --no-install  # Just build
    python tools/build_and_install.py --dev         # Use dev build
"""

import argparse
import glob
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import utils
from install import add_args as install_add_args
from install import main as install_main
from make import main as make_main


def copy_build_to_final():
    """Copy built files from build/ to the final jp-mining-note/ directory"""
    root = Path(utils.get_root_folder())
    build_dir = root / "build" / "jp-mining-note"
    final_dir = root / "jp-mining-note"

    if not build_dir.exists():
        raise FileNotFoundError(f"Build directory not found: {build_dir}")

    print("Copying built files to final directory...")

    # Copy main CSS file
    css_src = build_dir / "style.css"
    css_dst = final_dir / "style.css"
    if css_src.exists():
        shutil.copy2(css_src, css_dst)
        print(f"  ✓ Copied {css_src.name}")

    # Copy HTML templates for each card type
    card_types = ["main", "pa_sent", "pa_word", "cloze_deletion"]

    for card_type in card_types:
        src_dir = build_dir / card_type
        dst_dir = final_dir / card_type

        if src_dir.exists():
            dst_dir.mkdir(exist_ok=True)
            for html_file in src_dir.glob("*.html"):
                dst_file = dst_dir / html_file.name
                shutil.copy2(html_file, dst_file)
                print(f"  ✓ Copied {card_type}/{html_file.name}")


# Maybe integrate with existing
# And only copy when necessary check for files
def install_custom_media():
    """Bulk copy generated WaniKani/Kanji assets to Anki"""
    print("\n📦 Installing Custom Media...")

    try:
        anki_media_path = utils.invoke("getMediaDirPath")
        if not anki_media_path:
            print("❌ Could not find Anki media folder via AnkiConnect.")
            return

        anki_media = Path(anki_media_path)
        project_media = Path(utils.get_root_folder()) / "media"

        patterns = [
            "_wk_rad_*.svg",  # WaniKani Radicals
            "_kanji_stroke_*.svg",  # Stroke Order Images
            "_kanji_data.json",  # The fallback JSON
        ]

        count = 0
        for pattern in patterns:
            for file_path in project_media.glob(pattern):
                shutil.copy2(file_path, anki_media / file_path.name)
                count += 1

        print(f"✅ Copied {count} custom media files to Anki.")

    except Exception as e:
        print(f"⚠️ Warning: Could not copy custom media: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Build and install JP Mining Note with proper SCSS compilation"
    )
    parser.add_argument(
        "--no-install", action="store_true", help="Only build, don't install to Anki"
    )
    parser.add_argument(
        "--dev", action="store_true", help="Use development build settings"
    )
    parser.add_argument(
        "--force", action="store_true", help="Force update even if already installed"
    )

    args = parser.parse_args()

    print("JP Mining Note - Build and Install")
    print("=" * 40)

    # Step 1: Build
    print("\n🔨 Building project...")
    try:
        # Create args for the make script manually
        make_args = argparse.Namespace()
        make_args.config_file = None
        make_args.release = False
        make_args.build_folder = os.path.join(utils.get_root_folder(), "build")
        make_args.dev_input_version = None
        make_args.dev_output_version = None
        make_args.dev_read_json5 = True
        make_args.dev_emit_json = True
        make_args.to_release = not args.dev
        make_args.dev_generate_consts = False
        make_args.dev_ignore_ts = False
        make_args.build_dev = args.dev

        make_main(make_args)
        print("✅ Build completed successfully")

    except Exception as e:
        print(f"❌ Build failed: {e}")
        return 1

    # Step 2: Copy built files to final directory
    print("\n📁 Copying built files...")
    try:
        copy_build_to_final()
        print("✅ Files copied successfully")

    except Exception as e:
        print(f"❌ Copy failed: {e}")
        return 1

    # Step 3: Install to Anki (optional)
    if not args.no_install:
        install_custom_media()
        print("\n📤 Installing to Anki...")
        try:
            # Create args for the install script
            install_args = utils.get_args(utils.add_args, install_add_args)
            install_args.dev_read_json5 = True
            install_args.dev_emit_json = True
            install_args.update = True
            install_args.no_backup = False
            install_args.from_build = False  # Use final directory, not build
            install_args.backup_folder = "backup"  # Default backup folder

            if args.force:
                install_args.override_styling = True

            install_main(install_args)
            print("✅ Installation completed successfully")

        except Exception as e:
            print(f"❌ Installation failed: {e}")
            return 1

    print("\n🎉 All done!")
    if not args.no_install:
        print("Your SCSS changes should now be visible in Anki.")
        print("If you don't see changes, try refreshing your cards or restarting Anki.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
