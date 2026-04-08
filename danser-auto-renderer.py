"""
Batch import osu! beatmaps into osu!stable's Songs folder and render all .osr replays with danser-cli.
"""

import argparse, json, shutil, os, subprocess, sys, zipfile

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
MAPS_DIR = SCRIPT_DIR / "maps"
REPLAYS_DIR = SCRIPT_DIR / "replays"

# Initialise the parser
parser = argparse.ArgumentParser(
    description="A python script to automatically render every replay file in a directory"
)

# Add the -s/--settings argument
parser.add_argument(
    "-s",
    "--settings",
    type=str,
    default="default",
    help="Name of the settings file to use",
)

# Add the -o/--output argument
parser.add_argument(
    "-o",
    "--output",
    type=Path,
    default=SCRIPT_DIR / "output",
    help="Path to the output directory",
)

# Add the -m/--max-renders argument
parser.add_argument(
    "-m",
    "--max-render",
    type=int,
    default=3,
    help="Change how many replays will be rendered at once",
)

# Add the -n/--no-delete argument
parser.add_argument(
    "-n",
    "--no-delete",
    action="store_true",
    help="Keep input files (replays and beatmaps)",
)

# Parse the arguments
args = parser.parse_args()


# Set all the needed variables as their defaults or user set values and tell the user
SETTINGS_PROFILE = args.settings
SETTINGS_FILE = SCRIPT_DIR / f"{SETTINGS_PROFILE}.json"
OUTPUT_PATH = args.output
RENDER_LIMIT = max(1, args.max_render)
DELETE = not args.no_delete

print(f"Using settings: {SETTINGS_FILE}")
print(f"Output path: {OUTPUT_PATH}")
print(f"Parallel renders: {RENDER_LIMIT}")
print(f"Delete after render: {DELETE}")


# Find the danser exe (check path and working directory)
def find_danser():
    candidates = [shutil.which("danser-cli"), shutil.which("danser-cli.exe")]

    for candidate in candidates:
        if candidate:
            return Path(candidate).resolve()

    raise FileNotFoundError("Could not find danser-cli in PATH.")


# get the path to osu songs directory and create it if it doesnt exist
def get_osu_songs_dir():
    local_appdata = os.environ.get("LOCALAPPDATA")

    if not local_appdata:
        raise EnvironmentError("LOCALAPPDATA is not set.")

    songs_dir = Path(local_appdata) / "osu!" / "Songs"
    songs_dir.mkdir(parents=True, exist_ok=True)
    return songs_dir


# Copy the provided settings file unless it already exists in danser's settings folder
def prepare_settings(danser_dir: Path):
    settings_dir = danser_dir / "settings"
    settings_dir.mkdir(parents=True, exist_ok=True)

    target_settings = settings_dir / f"{SETTINGS_PROFILE}.json"

    # Check if settings file exists in working directory and then copy it
    if SETTINGS_FILE.exists():
        shutil.copy2(SETTINGS_FILE, target_settings)
        print(f"Copied {SETTINGS_FILE} -> {target_settings}")
        return

    # Check if settings file exists in danser settings directory
    if target_settings.exists():
        print(f"Using existing settings file: {target_settings}")
        return

    # Neither exists
    raise FileNotFoundError(
        f"Could not find settings file '{SETTINGS_FILE}' or '{target_settings}'."
    )


# Check if a map already exists in the osu! songs directory
def map_already_exists(target_dir: Path):
    if not target_dir.exists() or not target_dir.is_dir():
        return False

    return any(target_dir.rglob("*.osu"))


# Import map files (extract osz's) from MAP_DIR to osu! songs folder
def import_maps(songs_dir: Path):
    MAPS_DIR.mkdir(parents=True, exist_ok=True)

    osz_files = sorted(
        p for p in MAPS_DIR.iterdir() if p.is_file() and p.suffix.lower() == ".osz"
    )

    imported = 0
    skipped = 0

    # Loop through each song
    for osz_file in osz_files:
        target_dir = songs_dir / osz_file.stem
        try:
            # Check if it exists in the osu! song directory
            if map_already_exists(target_dir):
                skipped += 1
                print(f"Skipped existing map: {osz_file.name}")
                if DELETE:
                    osz_file.unlink()
                continue

            # Create the song folder if it doesnt exist
            target_dir.mkdir(parents=True, exist_ok=True)

            # Extract song to it's folder
            with zipfile.ZipFile(osz_file, "r") as archive:
                archive.extractall(target_dir)

            imported += 1
            print(f"Imported map: {osz_file.name}")
            if DELETE:
                osz_file.unlink()

        except Exception as e:
            print(f"Failed to import map: {osz_file.name} with error: {e}")
            raise

    return imported, skipped


# Patch the output and songs directory into the settings
def create_settings_patch(songs_dir: Path, output_dir: Path):
    patch = {
        "General": {"OsuSongsDir": str(songs_dir)},
        "Recording": {"OutputDir": str(output_dir)},
    }

    return json.dumps(patch, separators=(",", ":"))


# Run osu danser
def run_danser(
    danser_exe: Path,
    danser_dir: Path,
    songs_dir: Path,
    replay_file: Path,
    skip_db_check: bool,
):
    # Create a settings patch
    settings_patch = create_settings_patch(
        songs_dir=songs_dir.resolve(),
        output_dir=OUTPUT_PATH.resolve(),
    )

    # Build the command
    cmd = [
        str(danser_exe),
        f"-settings={SETTINGS_PROFILE}",
        "-record",
        "-noupdatecheck",
        "-preciseprogress",
        f"-replay={replay_file.resolve()}",
        f"-out={replay_file.stem}",
        f"-sPatch={settings_patch}",
    ]

    # Dont check the database for new songs
    if skip_db_check:
        cmd.append("-nodbcheck")

    # Start rendering the replay
    print(f"Rendering replay: {replay_file.name}")
    subprocess.run(cmd, cwd=danser_dir, check=True)

    if DELETE:
        replay_file.unlink(missing_ok=True)

    return replay_file.name


def render_replays(danser_exe: Path, danser_dir: Path, songs_dir: Path):
    REPLAYS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.mkdir(parents=True, exist_ok=True)

    replay_files = sorted(
        p for p in REPLAYS_DIR.iterdir() if p.is_file() and p.suffix.lower() == ".osr"
    )

    if not replay_files:
        print(f"No replays found in {REPLAYS_DIR}")
        return 0

    rendered = 0

    first_replay = replay_files[0]
    run_danser(
        danser_exe,
        danser_dir,
        songs_dir,
        first_replay,
        skip_db_check=False,
    )
    print(f"Finished replay: {first_replay.name}")
    rendered += 1

    remaining = replay_files[1:]
    if not remaining:
        return rendered

    workers = min(RENDER_LIMIT, len(remaining))

    # Open multiple threads rendering replays
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [
            executor.submit(
                run_danser,
                danser_exe,
                danser_dir,
                songs_dir,
                replay_file,
                True,
            )
            for replay_file in remaining
        ]

        for future in as_completed(futures):
            replay_name = future.result()
            print(f"Finished replay: {replay_name}")
            rendered += 1

    return rendered


def main():
    try:
        danser_exe = find_danser()
        danser_dir = danser_exe.parent
        songs_dir = get_osu_songs_dir()

        prepare_settings(danser_dir)

        imported_count, skipped_count = import_maps(songs_dir)
        rendered_count = render_replays(danser_exe, danser_dir, songs_dir)

        print()
        print(f"Done. Imported {imported_count} map(s).")
        print(f"Skipped {skipped_count} existing map(s)")
        print(f"Rendered {rendered_count} replay(s)")
        print(f"Output directory: {OUTPUT_PATH.resolve()}")
        return 0

    except subprocess.CalledProcessError as e:
        print(f"Danser exited with code {e.returncode}")
        return e.returncode

    except Exception as e:
        print(f"Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
