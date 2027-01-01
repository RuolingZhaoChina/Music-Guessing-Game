# Music Guessing Game

Can you name a song or its artist from the first five seconds? This Python desktop game turns your local music collection into a multiple-choice quiz. Replay an intro, ask for a hint, or race the clock. After a game, review your results and export your answers as JSON or your charts as PNG files.

**Bring your own music.** The repository includes song tags but no audio files. You can play offline without an API key or Ollama. The game interface is in Chinese.

## Quick start on Windows

Use PowerShell with Git, Python 3.11, Tkinter, and a working audio output device.

### 1. Install the game

```powershell
git clone https://github.com/RuolingZhaoChina/Music-Guessing-Game.git
cd Music-Guessing-Game
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install pygame matplotlib
```

### 2. Add music

Create a folder called `music_library` next to `music_gui.py`. For four choices in both quiz modes, start with at least four tracks with distinct titles and artists.

```text
Music-Guessing-Game/
├── music_gui.py
├── music_tags.json
└── music_library/
    ├── Harbor Lights - June Vale.mp3
    ├── Last Train - River North.mp3
    ├── Sunday Walk - Mira Lane.mp3
    └── Old Camera - The Pines.mp3
```

Name each file **`Song Title - Artist.mp3`**, with a space on each side of the hyphen. The game reads answers from filenames. Reversing the order swaps the answers, and omitting the separator makes the artist appear as “Unknown Artist.”

The game scans only the top level of the selected folder. Start with MP3 files. It also recognizes WAV, FLAC, and M4A files, though playback depends on which formats your Pygame installation can decode.

### 3. Play a round

```powershell
.\.venv\Scripts\python.exe music_gui.py
```

If the game finds no tracks, click **选择音乐目录** (Select Music Folder) and choose the folder that directly contains your audio files. Enter a nickname, follow or skip the tutorial, and choose a level. Then select **猜歌名** (Guess the Title) or **猜歌手** (Guess the Artist).

## Levels

| Level | Questions | Time per question | Song selection |
| --- | ---: | --- | --- |
| Level 1 | 10 | Unlimited | Optional category preferences |
| Level 2 | 20 | Unlimited | Optional category preferences |
| Level 3 | 25 | 8 seconds | Optional category preferences |
| ⚡ Challenge | 50 | 8 seconds | Entire library |
| ⚡ Test | 3 | 8 seconds | Entire library |

Try **⚡ Test** for a quick check of audio playback, answer selection, and scoring.

## Optional features

### Choose songs by category

The [tag library](music_tags.json) contains 320 entries. The game currently looks for this file at an absolute Windows path. To load the copy in your project folder, replace the `TAG_FILE` assignment near the top of [music_gui.py](music_gui.py) with this line.

```python
TAG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "music_tags.json")
```

To tag your own tracks, add entries to the JSON object. Use the filename without its extension as the key. The values must match the Chinese category names in `MUSIC_CATEGORIES`. This example tags the first track as folk and nostalgic, and the second as rock.

```json
{
  "Harbor Lights - June Vale": ["民谣", "怀旧"],
  "Last Train - River North": ["摇滚"]
}
```

The game also checks older tag entries in `Artist - Song Title` order. When matching tracks exist, each question has an 80% chance of drawing from your preferred categories. Otherwise, the game draws from the full library.

To generate tags in bulk, install Ollama and download the `qwen2.5:7b` model. In [tag_music.py](tag_music.py), set `MUSIC_DIR` to your music folder, `TAG_FILE` to your JSON file, and `MODEL_EXEC` to the Ollama executable. Back up your tag file before running the script.

### AI-generated summaries

By default, the game generates a summary locally using built-in rules. To enable the [AI assistant](ai_assistant.py), install Requests in the same virtual environment and set the `OPENAI_API_KEY` environment variable before launching the game.

```powershell
.\.venv\Scripts\python.exe -m pip install requests
```

When enabled, the assistant sends your answer history for the current game to the OpenAI API. API charges may apply. Keep your key out of source files and Git commits.

## Project report

[Download the PowerPoint presentation](Music+Guessing+Game+Project+Report.pptx)
