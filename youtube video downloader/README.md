# YouTube Video Downloader

A clean, user-friendly graphical application to download YouTube videos or playlists built with Python, `tkinter`, and `yt-dlp`.

## Features
- **Fetch video info**: Retrieve video title, duration, and available format resolutions.
- **Multiple formats**: Download in the highest quality, a specific resolution (e.g., 1080p, 720p), or audio-only (MP3).
- **Playlist support**: Detects playlists and allows you to download all entire playlist contents in one go.
- **Custom folder selection**: Browse and choose your download destination folder.
- **Real-time feedback**: Shows current progress percentage, download speed, and ETA.
- **Responsive GUI**: Built using `tkinter`, operations are handled in background threads so the application runs smoothly without freezing.

## Prerequisites

1. **Python 3.7+** must be installed on your machine.
2. **FFmpeg** is **strongly recommended** (and often strictly required) for `yt-dlp` to merge high-quality video and audio tracks together, or to convert videos into MP3 audio formats.

### Installing FFmpeg (Windows)
1. Download a pre-compiled Windows zip from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) or [BtbN](https://github.com/BtbN/FFmpeg-Builds/releases).
2. Extract the ZIP file and place the folder somewhere safe (e.g., `C:\ffmpeg`).
3. Add the `C:\ffmpeg\bin` directory to your system's `PATH` environment variable.
4. Restart your terminal or computer to ensure the changes take effect. 
*(Alternatively, you can install it easily if you have Winget: run `winget install ffmpeg` in your terminal)*

## Setup & Installation

1. **Open your terminal or command prompt** and navigate to this project's directory.
2. **Install the required Python packages**:
   ```bash
   pip install -r requirements.txt
   ```
   *(This will install `yt-dlp`, which does all the heavy lifting for communicating with YouTube's servers)*

## How to Run

1. Open your terminal or command prompt in the project directory.
2. Run the application:
   ```bash
   python youtube_downloader.py
   ```
3. The graphical window will appear. 
   - Paste a YouTube URL into the input field.
   - Click **Fetch Info** to load information and get the list of available resolutions.
   - Select your desired **Format**.
   - Pick the target **Save To** folder (defaults to your Downloads folder).
   - Check the **Download Entire Playlist** box if your URL is a playlist and you want everything.
   - Click **Download** and watch the progress bar update in real-time!
