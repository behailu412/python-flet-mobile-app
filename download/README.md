# Video Downloader Pro

A professional-grade mobile video downloader application built with Python, Flet, and yt-dlp.

## Features

- **Anti-Bot Protection**: Advanced browser headers and configurations to prevent YouTube bot detection
- **Enhanced Error Handling**: Specific error messages for different failure scenarios
- **Asynchronous Downloads**: Non-blocking UI using asyncio for smooth user experience
- **Real-time Progress**: Live download progress with speed indicators
- **Smart File Management**: Automatic directory creation with fallback paths
- **Clean State Management**: Automatic UI reset after downloads
- **Mobile-Optimized**: Responsive design perfect for mobile devices

## Requirements

- Python 3.8+
- Flet
- yt-dlp

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the application:
```bash
python main.py
```

## Usage

1. **Paste URL**: Click "Paste" to paste a video/playlist URL from clipboard
2. **Select Media Type**: Choose between Video or Audio using radio buttons
3. **Choose Quality**: Select your preferred quality (Video: 1080p/720p/480p/360p, Audio: 320kbps/256kbps/192kbps/128kbps)
4. **Edit Filename**: Click the edit icon next to the title to customize the filename
5. **Playlist Options**: For playlists, choose to download all videos, custom range, or single video
6. **Download**: Click "Start Download" to begin downloading

## Storage

- **Android**: `/storage/emulated/0/BY Download/`
- **Desktop**: `~/Downloads/BY Download/` (fallback)
- **Local**: `./downloads/` (final fallback)

## Error Handling

The app provides specific error messages for:
- Network timeouts
- Region-restricted content
- Age-restricted videos
- Premium content
- Permission issues
- Invalid URLs

## Anti-Bot Features

- Realistic browser headers
- Multiple retry mechanisms
- Socket timeout configuration
- Certificate validation
- Connection keep-alive

## Mobile APK Build

To build for Android:

```bash
flet build apk --permissions="WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE"
```

## File Structure

```
├── main.py              # Main application file
├── requirements.txt     # Python dependencies
└── README.md           # This file
```

## Technical Highlights

- **Single File Architecture**: Everything contained in main.py
- **Modular Design**: Clean separation of concerns
- **Async Execution**: Non-blocking downloads
- **Real-time Updates**: Live progress tracking
- **Robust Error Handling**: Comprehensive exception management
- **Mobile-First UI**: Optimized for touch interfaces

## License

MIT License
