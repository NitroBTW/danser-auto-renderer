# Danser Auto Renderer

Danser Auto Renderer is a Python tool that uses [danser-cli](https://github.com/Wieku/danser-go) to automatically import beatmaps and render multiple osu! replay files.

## What is it for?

I run a weekly osu! news series called [TWIO](https://youtube.com/@nitrobtw) where I use danser to render sometimes up to 10 replays in a short amount of time. Automating this process would allow me to focus on other parts of my creative process while they render in the background. 

## Features

- Imports `.osz` beatmap archives from `./maps`
- Extracts beatmaps into your osu!stable `Songs` folder
- Renders all `.osr` replay files from `./replays`
- Outputs rendered videos to `./output`
- Supports configurable Danser settings profiles
- Can render multiple replays in parallel

## Requirements

Before using this script, make sure you have:

- Python installed
- `danser-cli` installed and available in your system `PATH` (or run this script inside danser's directory with `danser-cli.exe`)
- Danser configured correctly
- FFmpeg set up for Danser recording
- osu!stable installed

The script uses osu!stable's Songs directory at:

```text
%LOCALAPPDATA%\osu!\Songs
```

## Installation

Clone this repository with Git:

```bash
git clone https://github.com/NitroBTW/danser-auto-renderer
cd danser-auto-renderer
```

Or download it as a ZIP using the green `Code` button on GitHub.

## Usage

Place:

- replay files in `./replays`
- undownloaded beatmap files (`.osz`) in `./maps`

Then run:

```bash
python danser-auto-renderer.py
```

The script will:

1. Extract all beatmap archives from `./maps` into your osu!stable
   `Songs` folder
2. Render the replay files found in `./replays`
3. Output the rendered videos to `./output`
4. Delete imported beatmaps and replay files after use, unless disabled

By default, the script renders up to 3 replays at once.

## Arguments

You can use the following arguments to customize behaviour:

- `-s`, `--settings <name>`
  - Name of the Danser settings profile to use
  - Example: `-s pp_counter` uses `pp_counter.json`

- `-o`, `--output <path>`
  - Set a custom output directory

- `-m`, `--max-render <number>`
  - Set how many replays may be rendered at once

- `-n`, `--no-delete`
  - Keep input files after rendering

## Examples

Use a custom settings profile:

```bash
python danser-auto-renderer.py -s pp_counter
```

Use a custom output directory:

```bash
python danser-auto-renderer.py -o ./renders
```

Render up to 5 replays at once:

```bash
python danser-auto-renderer.py -m 5
```

Keep replay and beatmap files after processing:

```bash
python danser-auto-renderer.py -n
```

## Contributing

Pull requests are welcome, however this was simply a built-in-a-day automation tool as developers tend to do. It will not really be maintained further than fixing any problems caused by future danser updates or any features I personally find a need for.

## Social Media & Community

Connect with me and my community:

- **YouTube**: ![@nitrobtw](https://www.youtube.com/@nitrobtw) - osu! news series
- **Discord**: [Join the TWIO community](https://discord.com/invite/U3BaaB5a6t) - Get support, share your plays, and chat with other players


## License

[MIT](https://choosealicense.com/licenses/mit/)

## Acknowledgements

Parts of the code and documentation in this repository were developed with the assistance of GPT-5.4

---

Made with ❤️ for the osu! community