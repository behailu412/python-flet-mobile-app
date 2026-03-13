import flet as ft
import yt_dlp
import asyncio
import threading
import os
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
import json
import time
from datetime import datetime

class VideoDownloaderApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.setup_page()
        
        # Initialize variables
        self.url = ""
        self.media_info = None
        self.video_title = ""
        self.original_title = ""
        self.thumbnail_url = ""
        self.download_path = self.get_download_path()
        
        # Progress tracking variables
        self.current_progress = 0
        self.is_download_finished = False
        self.is_downloading = False
        
        self.url_field = ft.TextField(
            label="Video URL",
            hint_text="Paste video URL here",
            width=280,
            height=50,
            border_radius=10,
            autofocus=True,
            on_change=self.on_url_change
        )
        
        # File directory picker
        self.directory_field = ft.TextField(
            label="Save Location",
            value=self.download_path,
            width=280,
            height=50,
            border_radius=8,
            read_only=True
        )
        
        self.browse_button = ft.Button(
            "Browse",
            on_click=self.browse_directory,
            width=95,
            height=35,
            disabled=self.is_downloading
        )
        
        
        # UI Components
        self.thumbnail_image = ft.Image(
            src="",
            width=350,
            height=200,
            border_radius=10
        )
        
        self.title_field = ft.TextField(
            label="Video Title",
            width=300,
            height=50,
            border_radius=8,
            read_only=True
        )
        
        self.file_size_label = ft.Text(
            "",
            size=14,
            color=ft.Colors.GREY_400
        )
        
        # Radio buttons for media type (horizontal)
        self.media_type_radio = ft.RadioGroup(
            content=ft.Row([
                ft.Radio(value="video", label="Video"),
                ft.Radio(value="audio", label="Audio")
            ]),
            value="video"
        )
        
        # Video quality selection with dropdown
        self.video_quality_dropdown = ft.Dropdown(
            options=[
                ft.dropdown.Option("1080p", "1080p: --"),
                ft.dropdown.Option("720p", "720p: --"),
                ft.dropdown.Option("480p", "480p: --"),
                ft.dropdown.Option("360p", "360p: --")
            ],
            value="720p",  # Set 720p as default (key, not display text)
            width=250,  # Increased width to accommodate size info
            height=40,
            border_radius=8
        )
        
        # Audio quality selection with dropdown
        self.audio_quality_dropdown = ft.Dropdown(
            options=[
                ft.dropdown.Option("320kbps", "320kbps"),
                ft.dropdown.Option("256kbps", "256kbps"),
                ft.dropdown.Option("192kbps", "192kbps"),
                ft.dropdown.Option("128kbps", "128kbps")
            ],
            value="192kbps",  # Set 192kbps as default (key, not display text)
            width=250,  # Increased width to accommodate size info
            height=40,
            border_radius=8
        )
        
        # Audio quality size label
        self.audio_size_label = ft.Text(
            
            size=12,
            color=ft.Colors.GREY_400
        )
        
        # Store references to quality columns for easier access
        self.video_size_label = ft.Text(
           
            size=12,
            color=ft.Colors.GREY_400
        )
        
        self.video_quality_column = ft.Column([
            ft.Text("Video Quality:", size=14),
            self.video_quality_dropdown,
            self.video_size_label
        ], visible=True)
        
        self.audio_quality_column = ft.Column([
            ft.Text("Audio Quality:", size=14),
            self.audio_quality_dropdown,
            self.audio_size_label
        ], visible=False)
        
        # Modern Progress Display Components
        self.progress_ring = ft.ProgressRing(
            width=40,
            height=40,
            stroke_width=3,
            color=ft.Colors.BLUE_600,
            bgcolor=ft.Colors.with_opacity(0.2, ft.Colors.BLUE_600)
        )
        
        self.progress_percentage = ft.Text(
            "0%",
            size=16,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.BLUE_600
        )
        
        # Enhanced Progress Section with thin horizontal bar
        self.progress_status = ft.Text(
            "Preparing...",
            size=14,
            color=ft.Colors.GREY_600,
            text_align=ft.TextAlign.CENTER
        )
        
        self.progress_details = ft.Text(
            "",
            size=12,
            color=ft.Colors.GREY_500,
            text_align=ft.TextAlign.CENTER
        )
        
        self.speed_indicator = ft.Text(
            "",
            size=12,
            color=ft.Colors.GREEN_600,
            text_align=ft.TextAlign.CENTER
        )
        
        # Modern progress bar with smooth animation
        self.progress_bar = ft.ProgressBar(
            value=0.0,
            height=8,
            border_radius=4,
            color=ft.Colors.BLUE_600,
            bgcolor=ft.Colors.with_opacity(0.2, ft.Colors.BLUE_600)
        )
        
        self.progress_container = ft.Container(
            content=ft.Column([
                # Header with icon and percentage
                ft.Row([
                    self.progress_ring,
                    ft.Column([
                        self.progress_percentage,
                        self.progress_status
                    ], spacing=2, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
                
                # Modern progress bar
                ft.Container(
                    content=self.progress_bar,
                    margin=ft.Margin.symmetric(vertical=10)
                ),
                
                # Details row
                ft.Row([
                    self.progress_details,
                    self.speed_indicator
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
            ], spacing=8),
            padding=20,
            border_radius=12,
            bgcolor=ft.Colors.with_opacity(0.05, ft.Colors.BLUE_50),
            border=ft.Border.all(1, ft.Colors.with_opacity(0.2, ft.Colors.BLUE_200)),
            visible=False
        )
        
        # Create download directory
        self.create_download_directory()
        
        # Build UI
        self.build_ui()
    
    def get_download_path(self):
        """Get the download path for saving files"""
        # Default download directory
        default_path = os.path.join(os.path.expanduser("~"), "Downloads", "BY Download")
        
        # Try to create the directory if it doesn't exist
        try:
            os.makedirs(default_path, exist_ok=True)
            return default_path
        except Exception as e:
            print(f"Error creating download directory: {e}")
            # Fallback to user's Downloads folder
            fallback_path = os.path.join(os.path.expanduser("~"), "Downloads")
            try:
                os.makedirs(fallback_path, exist_ok=True)
                return fallback_path
            except:
                # Last resort - current directory
                return os.getcwd()
    
    def setup_page(self):
        """Setup page configuration"""
        self.page.title = "BY Video Downloader "
        self.page.theme_mode = ft.ThemeMode.DARK
        self.page.vertical_alignment = ft.MainAxisAlignment.START
        self.page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        self.page.padding = 10
        self.page.window.width = 450
        self.page.window.height = 800
        self.page.window.min_width = 400
        self.page.window.min_height = 600
        self.page.scroll = ft.ScrollMode.AUTO
        self.page.bgcolor = ft.Colors.with_opacity(1, "#0a1929")
    
    def create_download_directory(self):
        """Create download directory with proper error handling"""
        try:
            # Try Android path first
            if os.path.exists("/storage/emulated/0"):
                self.download_path = "/storage/emulated/0/BY Download"
            else:
                # Fallback to user's downloads directory
                home_dir = Path.home()
                self.download_path = str(home_dir / "Downloads" / "BY Download")
            
            os.makedirs(self.download_path, exist_ok=True)
            print(f"Download directory: {self.download_path}")
        except Exception as e:
            print(f"Error creating download directory: {e}")
            # Final fallback to current directory
            self.download_path = "./downloads"
            os.makedirs(self.download_path, exist_ok=True)
    
    def get_anti_bot_config(self):
        """Get anti-bot configuration for yt-dlp"""
        return {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
            # Anti-bot headers
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Cache-Control': 'max-age=0'
            },
            # Additional anti-bot measures
            'socket_timeout': 60,
            'retries': 3,
            'fragment_retries': 3,
            'extractor_retries': 3,
            'file_access_retries': 3,
            'no_check_certificate': False,
        }
    
    def build_ui(self):
        """Build the main UI"""
        # Main container
        main_container = ft.Container(
            content=ft.Column(
                [
                    # Header
                    ft.Text(
                        "BY Video Downloader",
                        size=24,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.BLUE_300
                    ),
                    
                    ft.Divider(height=20),
                    
                    # URL Input Section
                    ft.Container(
                        content=ft.Column([
                            ft.Row([
                                self.url_field,
                                ft.Button(
                                    "Paste",
                                    on_click=self.paste_url,
                                    width=90,
                                    height=35,
                                    disabled=self.is_downloading
                                )
                            ], spacing=10)
                        ]),
                        padding=10
                    ),
                    
                    ft.Divider(height=15),
                    
                    # Directory Selection Section
                    ft.Container(
                        content=ft.Column([
                            ft.Row([
                                self.directory_field,
                                self.browse_button
                            ])
                        ]),
                        padding=10
                    ),
                    
                    ft.Divider(height=15),
                    
                    # Media Preview Section
                    ft.Container(
                        content=ft.Column([
                            self.thumbnail_image,
                            ft.Row([
                                self.title_field,
                                ft.TextButton(
                                    "Edit",
                                    on_click=self.edit_title,
                                    tooltip="Edit filename"
                                )
                            ]),
                            self.file_size_label
                        ]),
                        padding=10,
                        visible=False
                    ),
                    
                    ft.Divider(height=15),
                    
                    # Media Type Selection
                    ft.Container(
                        content=ft.Column([
                            ft.Text("Media Type:", size=16, weight=ft.FontWeight.BOLD),
                            self.media_type_radio,
                            ft.Row([
                                self.video_quality_column,
                                self.audio_quality_column
                            ])
                        ]),
                        padding=10,
                        visible=False
                    ),
                    
                    # Enhanced Download Progress (positioned above buttons)
                    self.progress_container,
                    
                    # Action Buttons Section
                    ft.Container(
                        content=ft.Row([
                            ft.Button(
                                "Clear",
                                on_click=self.clear_url,
                                width=90,
                                height=35,
                                disabled=self.is_downloading
                            ),
                            ft.Button(
                                "Fetch",
                                on_click=self.fetch_media_info,
                                width=90,
                                height=35,
                                bgcolor=ft.Colors.ORANGE_600,
                                disabled=self.is_downloading
                            ),
                            ft.Button(
                                "Download",
                                on_click=self.start_download,
                                width=115,
                                height=35,
                                bgcolor=ft.Colors.BLUE_600,
                                disabled=self.is_downloading
                            )
                        ], alignment=ft.MainAxisAlignment.SPACE_AROUND),
                        padding=10
                    ),
                ],
                scroll=ft.ScrollMode.AUTO,
                spacing=10
            ),
            padding=20,
            border_radius=15,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            shadow=ft.BoxShadow(
                spread_radius=1,
                blur_radius=10,
                color=ft.Colors.BLACK38
            )
        )
        
        self.page.add(main_container)
        
        # Bind radio group changes
        self.media_type_radio.on_change = self.on_media_type_change
        self.video_quality_dropdown.on_change = self.update_file_size
        self.audio_quality_dropdown.on_change = self.update_audio_size
        
        # Initial scale for current screen size
        self.apply_mobile_scale()
        # Keep layout but rescale when window/screen size changes
        self.page.on_resize = self.on_page_resize
    
    def on_page_resize(self, e):
        """Handle page resize events to keep layout scaling proportional on mobile/desktop."""
        try:
            self.apply_mobile_scale()
        except Exception as ex:
            print(f"Error applying mobile scale on resize: {ex}")
    
    def apply_mobile_scale(self):
        """Scale controls proportionally based on available width without changing layout."""
        try:
            base_width = 450.0
            # Prefer logical page width; fall back to window width or base width
            available_width = getattr(self.page, "width", None) or getattr(self.page, "window_width", None) or base_width
            scale = min(1.0, float(available_width) / base_width) if available_width else 1.0
            
            # Scale key controls horizontally/vertically but keep their positions (layout unchanged)
            self.url_field.width = 280 * scale
            self.directory_field.width = 280 * scale
            self.title_field.width = 300 * scale
            self.video_quality_dropdown.width = 250 * scale
            self.audio_quality_dropdown.width = 250 * scale
            self.thumbnail_image.width = 350 * scale
            self.thumbnail_image.height = 200 * scale
            
            # Progress container remains full-width; no structural change needed
            self.page.update()
        except Exception as ex:
            print(f"Error in apply_mobile_scale: {ex}")
        
        # Start progress UI updater
        self.start_progress_updater()
    
    def start_progress_updater(self):
        """Start the progress UI updater that runs on main thread with smooth updates"""
        def update_progress_ui():
            last_progress = -1
            last_update_time = 0
            
            while True:
                if self.is_downloading:
                    current_time = time.time()
                    
                    # Lower threshold for more responsive updates
                    progress_changed = abs(self.current_progress - last_progress) >= 0.01  # Update on 0.01% changes
                    time_elapsed = (current_time - last_update_time) >= 0.03  # 30ms for smoother updates
                    
                    if progress_changed or time_elapsed:
                        # Update UI with current progress
                        progress_value = self.current_progress / 100.0
                        
                        # Update progress bar
                        self.progress_bar.value = progress_value
                        
                        # Update percentage text
                        if self.current_progress < 1:
                            self.progress_percentage.value = f"{self.current_progress:.1f}%"
                        else:
                            self.progress_percentage.value = f"{self.current_progress:.0f}%"
                        
                        # Update progress ring
                        self.progress_ring.value = progress_value
                        
                        # Update status with smooth transitions
                        if self.is_download_finished:
                            self.progress_status.value = "Completed"
                            self.progress_status.color = ft.Colors.GREEN_600
                            self.progress_percentage.color = ft.Colors.GREEN_600
                            self.progress_ring.color = ft.Colors.GREEN_600
                            self.progress_bar.color = ft.Colors.GREEN_600
                        else:
                            # Dynamic status messages based on progress
                            if self.current_progress < 1:
                                self.progress_status.value = "Starting..."
                            elif self.current_progress < 10:
                                self.progress_status.value = "Connecting..."
                            elif self.current_progress < 50:
                                self.progress_status.value = "Downloading..."
                            elif self.current_progress < 90:
                                self.progress_status.value = "Processing..."
                            elif self.current_progress < 99:
                                self.progress_status.value = "Almost done..."
                            else:
                                self.progress_status.value = "Finalizing..."
                            
                            self.progress_status.color = ft.Colors.GREY_600
                            self.progress_percentage.color = ft.Colors.BLUE_600
                            self.progress_ring.color = ft.Colors.BLUE_600
                            self.progress_bar.color = ft.Colors.BLUE_600
                        
                        # Force immediate UI update for smoothness
                        try:
                            self.page.update()
                        except Exception as e:
                            print(f"UI update error: {e}")
                        
                        last_progress = self.current_progress
                        last_update_time = current_time
                
                time.sleep(0.01)  # 10ms refresh rate for ultra-smooth animation
        
        # Start the updater in a separate thread
        updater_thread = threading.Thread(target=update_progress_ui, daemon=True)
        updater_thread.start()
    
    def check_duplicate_file(self, filename):
        """Check if file already exists in download directory"""
        try:
            # Check for common video and audio extensions
            extensions = ['.mp4', '.mkv', '.avi', '.mov', '.mp3', '.wav', '.aac', '.ogg', '.m4a']
            base_filename = os.path.splitext(filename)[0]
            
            # Check exact matches first
            for ext in extensions:
                file_path = os.path.join(self.download_path, base_filename + ext)
                if os.path.exists(file_path):
                    return True
            
            # Also check for files with timestamps using a simpler approach
            if os.path.exists(self.download_path):
                try:
                    files = os.listdir(self.download_path)
                    for file in files:
                        try:
                            # Check if any file starts with our base filename + underscore
                            if file.startswith(base_filename + '_'):
                                # Check if it has a valid video/audio extension
                                if any(file.lower().endswith(ext) for ext in extensions):
                                    return True
                        except (UnicodeEncodeError, UnicodeDecodeError):
                            # Skip files with encoding issues
                            continue
                except (OSError, UnicodeEncodeError, UnicodeDecodeError):
                    # If we can't read the directory, just continue with exact match check
                    pass
            
            return False
        except Exception as ex:
            print(f"Error checking duplicate file: {ex}")
            return False
    
    def browse_directory(self, e):
        """Browse for directory selection"""
        try:
            # Use file dialog to select directory
            import tkinter as tk
            from tkinter import filedialog
            
            root = tk.Tk()
            # Keep window hidden but make dialog appear on top of all windows
            root.withdraw()
            try:
                root.attributes("-topmost", True)
            except Exception:
                pass
            
            directory = filedialog.askdirectory(
                title="Select Download Directory",
                initialdir=self.download_path
            )
            
            if directory:
                self.download_path = directory
                self.directory_field.value = directory
                self.directory_field.update()
                self.show_snackbar(f"Directory selected: {directory}", ft.Colors.GREEN_400)
            
            root.destroy()
        except Exception as ex:
            self.show_snackbar("Error browsing directory", ft.Colors.RED_400)
    
    def calculate_exact_file_size(self, format_selector, is_audio=False, target_bitrate=None):
        """Calculate exact file size for a given format"""
        if not self.media_info:
            return "--"
        
        try:
            # Get format information
            formats = self.media_info.get('formats', [])
            target_format = None
            
            if is_audio:
                # Use the provided target_bitrate or get from dropdown
                if target_bitrate is None:
                    selected_bitrate = self.audio_quality_dropdown.value
                    target_bitrate = int(selected_bitrate.replace('kbps', ''))
                
                for fmt in formats:
                    if fmt.get('acodec') != 'none' and fmt.get('abr'):
                        current_abr = fmt.get('abr', 0)
                        # Find format closest to target bitrate
                        if target_format is None or abs(current_abr - target_bitrate) < abs(target_format.get('abr', 0) - target_bitrate):
                            target_format = fmt
                
                # If no exact match, find any audio format
                if not target_format:
                    for fmt in formats:
                        if fmt.get('acodec') != 'none':
                            target_format = fmt
                            break
            else:
                # Find video format matching quality
                target_height = int(format_selector.replace('best[height<=', '').replace(']', ''))
                for fmt in formats:
                    if fmt.get('vcodec') != 'none' and fmt.get('height'):
                        current_height = fmt.get('height', 0)
                        target_height_fmt = target_format.get('height', 0) if target_format else 0
                        if current_height <= target_height:
                            if target_format is None or current_height > target_height_fmt:
                                target_format = fmt
            
            if target_format:
                if target_format.get('filesize'):
                    size_bytes = target_format['filesize']
                    return self.format_bytes(size_bytes)
                elif target_format.get('filesize_approx'):
                    size_bytes = target_format['filesize_approx']
                    return self.format_bytes(size_bytes)
            
            # If no exact format found for audio, estimate based on duration and target bitrate
            if is_audio and target_bitrate and self.media_info.get('duration'):
                duration_seconds = self.media_info['duration']
                # Calculate estimated size: (bitrate in kbps * duration in seconds) / 8
                estimated_size_bytes = (target_bitrate * 1000 * duration_seconds) / 8
                return self.format_bytes(estimated_size_bytes)
            
            return "Size unavailable"
                
        except Exception as ex:
            print(f"Error calculating file size: {ex}")
            return "Unknown"
    
    def update_audio_size(self, e):
        """Update audio size display based on selected bitrate"""
        if not self.media_info:
            return
        
        try:
            selected_bitrate = self.audio_quality_dropdown.value
            target_bitrate = int(selected_bitrate.replace('kbps', ''))
            audio_size = self.calculate_exact_file_size('', is_audio=True, target_bitrate=target_bitrate)
            self.audio_size_label.value = f"Audio size: {audio_size}"
            self.page.update()
        except Exception as ex:
            print(f"Error updating audio size: {ex}")
    
    def update_video_dropdown_sizes(self):
        """Update video dropdown options with exact file sizes"""
        if not self.media_info:
            return
        
        try:
            qualities = ["1080p", "720p", "480p", "360p"]
            updated_options = []
            
            # Store current selection to maintain it after update
            current_selection = self.video_quality_dropdown.value
            
            for quality in qualities:
                height = quality.replace("p", "")
                exact_size = self.calculate_exact_file_size(f'best[height<={height}]', is_audio=False)
                option_text = f"{quality}: {exact_size}"
                updated_options.append(ft.dropdown.Option(quality, option_text))
            
            # Update dropdown options
            self.video_quality_dropdown.options = updated_options
            
            # Restore user selection or use default if no selection made
            if current_selection and current_selection in [q.key for q in updated_options]:
                # User has made a selection, keep it
                self.video_quality_dropdown.value = current_selection
            else:
                # No selection made, use default (720p)
                self.video_quality_dropdown.value = "720p"
            
            self.page.update()
        except Exception as ex:
            print(f"Error updating video dropdown sizes: {ex}")
    
    def update_audio_dropdown_sizes(self):
        """Update audio dropdown options with exact file sizes"""
        if not self.media_info:
            return
        
        try:
            bitrates = ["320kbps", "256kbps", "192kbps", "128kbps"]
            updated_options = []
            
            # Store current selection to maintain it after update
            current_selection = self.audio_quality_dropdown.value
            
            for bitrate in bitrates:
                # Pass the specific bitrate for calculation
                target_bitrate = int(bitrate.replace('kbps', ''))
                exact_size = self.calculate_exact_file_size('', is_audio=True, target_bitrate=target_bitrate)
                
                option_text = f"{bitrate}: {exact_size}"
                updated_options.append(ft.dropdown.Option(bitrate, option_text))
            
            # Update dropdown options
            self.audio_quality_dropdown.options = updated_options
            
            # Restore user selection or use default if no selection made
            if current_selection and current_selection in [b.key for b in updated_options]:
                # User has made a selection, keep it
                self.audio_quality_dropdown.value = current_selection
            else:
                # No selection made, use default (192kbps)
                self.audio_quality_dropdown.value = "192kbps"
            
            self.page.update()
        except Exception as ex:
            print(f"Error updating audio dropdown sizes: {ex}")
    def on_url_change(self, e):
        """Handle URL field changes"""
        # Don't auto-fetch on paste, let user control when to fetch
        pass
    
    def paste_url(self, e):
        """Paste URL from clipboard with error handling"""
        try:
            # Try to get clipboard data using a simple approach
            import tkinter as tk
            
            def get_clipboard_text():
                try:
                    root = tk.Tk()
                    root.withdraw()  # Hide the main window
                    clipboard_data = root.clipboard_get()
                    root.destroy()
                    return clipboard_data
                except:
                    return None
            
            clipboard_data = get_clipboard_text()
            if clipboard_data and clipboard_data.strip():
                self.url_field.value = clipboard_data.strip()
                self.url_field.update()
                # Don't auto-fetch, just paste the URL
                self.show_snackbar("URL pasted successfully", ft.Colors.GREEN_400)
            else:
                self.show_snackbar("Clipboard is empty or invalid", ft.Colors.ORANGE_400)
                
        except Exception as ex:
            # Fallback: try old method if tkinter fails
            try:
                if hasattr(self.page, 'clipboard'):
                    self.show_snackbar("Paste manually - clipboard access limited", ft.Colors.ORANGE_400)
                else:
                    self.show_snackbar("Clipboard not available on this platform", ft.Colors.RED_400)
            except:
                self.show_snackbar("Please paste URL manually", ft.Colors.ORANGE_400)
    
    def clear_url(self, e):
        """Clear URL field and reset UI"""
        self.url_field.value = ""
        self.reset_media_preview()
        self.url_field.update()
    
    def reset_media_preview(self):
        """Reset media preview section"""
        self.thumbnail_image.src = ""
        self.title_field.value = ""
        self.file_size_label.value = "File size: --"
        self.media_info = None
        
        # Hide preview sections
        self.thumbnail_image.parent.parent.visible = False
        self.media_type_radio.parent.parent.visible = False
        self.progress_container.visible = False
        
        self.page.update()
    
    def fetch_media_info(self, e):
        """Fetch media information from URL with enhanced error handling"""
        url = self.url_field.value.strip()
        if not url:
            self.show_snackbar("Please enter a URL", ft.Colors.ORANGE_400)
            return
        
        def fetch_info():
            try:
                # Configure yt-dlp with anti-bot measures
                ydl_opts = self.get_anti_bot_config()
                
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=False)
                    
                    # Handle single video
                    self.video_title = info.get('title', 'Unknown Video')
                    self.thumbnail_url = info.get('thumbnail', '')
                    self.media_info = info
                    
                    # Use Flet's threading to update UI safely
                    def update_ui():
                        self.update_media_preview()
                        self.page.update()
                    
                    self.page.run_thread(update_ui)
                    
            except yt_dlp.utils.DownloadError as e:
                error_msg = str(e)
                def show_error():
                    if "Video unavailable" in error_msg:
                        self.show_snackbar("Video unavailable or private", ft.Colors.RED_400)
                    elif "Video requires payment" in error_msg:
                        self.show_snackbar("Premium video - not downloadable", ft.Colors.RED_400)
                    elif "age restricted" in error_msg.lower():
                        self.show_snackbar("Age restricted video", ft.Colors.RED_400)
                    elif "region" in error_msg.lower():
                        self.show_snackbar("Video restricted in your region", ft.Colors.RED_400)
                    else:
                        self.show_snackbar(f"Download error: {error_msg}", ft.Colors.RED_400)
                self.page.run_thread(show_error)
            except yt_dlp.utils.ExtractorError as e:
                def show_extractor_error():
                    self.show_snackbar("Extractor error - try again later", ft.Colors.RED_400)
                self.page.run_thread(show_extractor_error)
            except Exception as ex:
                def show_general_error():
                    if "timeout" in str(ex).lower():
                        self.show_snackbar("Network timeout - check connection", ft.Colors.RED_400)
                    elif "network" in str(ex).lower() or "connection" in str(ex).lower():
                        self.show_snackbar("Network error - check internet", ft.Colors.RED_400)
                    else:
                        self.show_snackbar(f"Error fetching info: {str(ex)}", ft.Colors.RED_400)
                self.page.run_thread(show_general_error)
        
        # Run in background thread
        threading.Thread(target=fetch_info, daemon=True).start()
    
    def update_media_preview(self):
        """Update media preview section"""
        if self.video_title:
            self.title_field.value = self.video_title
            
            if self.thumbnail_url:
                self.thumbnail_image.src = self.thumbnail_url
            
            # Show preview sections
            self.thumbnail_image.parent.parent.visible = True
            self.media_type_radio.parent.parent.visible = True
            
            # Update exact file sizes for all quality options
            self.update_video_dropdown_sizes()
            self.update_audio_dropdown_sizes()
            self.page.update()
    
    def edit_title(self, e):
        """Enable title editing with auto-save on focus loss"""
        # Store original title for reference
        self.original_title = self.video_title
        
        # Enable editing
        self.title_field.read_only = False
        self.title_field.focus()
        
        # Select all text for easy editing
        try:
            self.title_field.select_all()
        except:
            # Fallback if select_all doesn't work
            pass
        
        # Set up auto-save when field loses focus
        def on_focus_change(e):
            if not e.data:  # Field lost focus
                self.auto_save_title()
        
        self.title_field.on_focus_change = on_focus_change
        
        # Set up auto-save on Enter key
        def on_key_press(e):
            if e.key == "Enter":
                self.auto_save_title()
        
        self.title_field.on_key_down = on_key_press
        self.page.update()
    
    def auto_save_title(self):
        """Auto-save title when editing is complete"""
        # Only process if field is currently editable
        if not self.title_field.read_only:
            new_title = self.title_field.value.strip()
            
            if new_title and new_title != self.original_title:
                # Update the video title
                self.video_title = new_title
                self.original_title = new_title  # Update reference
                print(f"Auto-saved title: {self.video_title}")
                self.show_snackbar("Title updated", ft.Colors.GREEN_400)
            elif new_title:
                # Even if title is the same, ensure video_title is current
                self.video_title = new_title
                print(f"Title confirmed: {self.video_title}")
            
            # Make field read-only again
            self.title_field.read_only = True
            
            # Clear event listeners
            self.title_field.on_focus_change = None
            self.title_field.on_key_down = None
            
            self.page.update()
    
    def on_media_type_change(self, e):
        """Handle media type change"""
        media_type = self.media_type_radio.value
        try:
            if media_type == "video":
                self.video_quality_column.visible = True
                self.audio_quality_column.visible = False
                # Update video dropdown sizes when switching to video
                self.update_video_dropdown_sizes()
            else:  # audio
                self.video_quality_column.visible = False
                self.audio_quality_column.visible = True
                # Update audio dropdown sizes when switching to audio
                self.update_audio_dropdown_sizes()
            
            self.page.update()
        except Exception as ex:
            print(f"Error in media type change: {ex}")
    
    def update_file_size(self, e):
        """Update file size display"""
        if not self.media_info:
            return
        
        try:
            media_type = self.media_type_radio.value
            
            if media_type == "video":
                # Get the selected quality (dropdown.value is now the key like "720p")
                quality = self.video_quality_dropdown.value
                
                # Find the corresponding option text to extract the size
                size = "Unknown"
                for option in self.video_quality_dropdown.options:
                    if option.key == quality:
                        if ":" in option.text:
                            size = option.text.split(":")[1].strip()
                        break
                
                self.file_size_label.value = f"File size: {size}"
                self.video_size_label.value = f"Video size: {size}"
            else:
                # Get the selected bitrate (dropdown.value is now the key like "192kbps")
                bitrate = self.audio_quality_dropdown.value
                
                # Find the corresponding option text to extract the size
                size = "Unknown"
                for option in self.audio_quality_dropdown.options:
                    if option.key == bitrate:
                        if ":" in option.text:
                            size = option.text.split(":")[1].strip()
                        break
                
                self.file_size_label.value = f"File size: {size}"
                self.audio_size_label.value = f"Audio size: {size}"
            
            self.file_size_label.update()
        except Exception as ex:
            self.file_size_label.value = "File size: Unknown"
            self.file_size_label.update()
    
    def start_download(self, e):
        """Start the download process with async execution"""
        if self.is_downloading:
            self.show_snackbar("Download already in progress", ft.Colors.ORANGE_400)
            return
        
        url = self.url_field.value.strip()
        if not url:
            self.show_snackbar("Please enter a URL", ft.Colors.ORANGE_400)
            return
        
        if not self.video_title:
            self.show_snackbar("Please wait for media info to load", ft.Colors.ORANGE_400)
            return
        
        # Set downloading state
        self.is_downloading = True
        self.update_button_states()
        
        # Ensure any edited title is saved before starting download
        if not self.title_field.read_only:
            # Force save the current title if user is editing
            current_field_value = self.title_field.value.strip()
            if current_field_value:
                self.video_title = current_field_value
                self.title_field.read_only = True
                self.title_field.on_focus_change = None
                self.title_field.on_key_down = None
                print(f"Force-saved title before download: {self.video_title}")
        
        # Show and initialize progress section
        self.progress_container.visible = True
        self.progress_status.value = "Preparing..."
        self.progress_status.color = ft.Colors.GREY_600
        self.progress_bar.value = 0.0
        self.progress_bar.color = ft.Colors.BLUE_600
        self.progress_percentage.value = "0%"
        self.progress_percentage.color = ft.Colors.BLUE_600
        self.progress_ring.value = 0.0
        self.progress_ring.color = ft.Colors.BLUE_600
        self.progress_details.value = "Initializing download..."
        self.speed_indicator.value = ""
        
        # Reset progress tracking variables
        self.current_progress = 0
        self.is_download_finished = False
        
        self.page.update()
        
        # Start download in background thread
        threading.Thread(target=self.download_media, args=(url,), daemon=True).start()
    
    def download_media(self, url):
        """Download media using yt-dlp"""
        try:
            media_type = self.media_type_radio.value
            # Dropdown value is now the key (e.g., "720p" or "192kbps")
            quality = self.video_quality_dropdown.value if media_type == "video" else self.audio_quality_dropdown.value
            
            # Ensure we have the latest edited title
            # If the title field is currently being edited, save it first
            if not self.title_field.read_only:
                current_field_value = self.title_field.value.strip()
                if current_field_value and current_field_value != self.video_title:
                    self.video_title = current_field_value
            
            # Clean filename using the current video_title (which should be edited if user changed it)
            safe_title = re.sub(r'[<>:"/\\|?*]', '', self.video_title)
            
            # Check for duplicate files using the base title (without timestamp)
            if self.check_duplicate_file(safe_title):
                self.show_snackbar("This video already exists", ft.Colors.ORANGE_400)
                self.reset_download_state()
                return
            
            # Generate the actual filename that will be used (with timestamp) only after passing duplicate check
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Configure yt-dlp options with anti-bot measures
            base_opts = self.get_anti_bot_config()
            
            if media_type == "video":
                format_map = {
                    "1080p": "best[height<=1080]",
                    "720p": "best[height<=720]",
                    "480p": "best[height<=480]",
                    "360p": "best[height<=360]"
                }
                format_selector = format_map.get(quality, "best[height<=720]")
                
                ydl_opts = {
                    **base_opts,
                    'format': format_selector,
                    'outtmpl': os.path.join(self.download_path, f"{safe_title}_{timestamp}.%(ext)s"),
                    'progress_hooks': [self.progress_hook],
                }
            else:  # Audio
                quality_map = {
                    "320kbps": "320",
                    "256kbps": "256",
                    "192kbps": "192",
                    "128kbps": "128"
                }
                audio_quality = quality_map.get(quality, "192")  # Default to 192kbps
                
                ydl_opts = {
                    **base_opts,
                    'format': 'bestaudio/best',
                    'postprocessors': [{
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': 'mp3',
                        'preferredquality': audio_quality,
                    }],
                    'outtmpl': os.path.join(self.download_path, f"{safe_title}_{timestamp}.%(ext)s"),
                    'progress_hooks': [self.progress_hook],
                }
            
            # Show progress section
            self.progress_container.visible = True
            self.progress_status.value = "Starting download..."
            self.progress_status.color = ft.Colors.GREY_600
            self.progress_details.value = "Connecting to server..."
            self.page.update()
            
            # Show success message
            self.show_snackbar(f"Download started: {self.video_title}", ft.Colors.GREEN_400)
            
            # Start download
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            
            # Show completion message
            self.show_snackbar(f"Download completed: {self.video_title}", ft.Colors.GREEN_400)
            
            # Reset state after successful completion
            self.reset_download_state()
            
        except Exception as e:
            error_msg = str(e)
            if "Video unavailable" in error_msg:
                self.show_snackbar("Video unavailable or private", ft.Colors.RED_400)
            elif "Video requires payment" in error_msg:
                self.show_snackbar("Premium video - not downloadable", ft.Colors.RED_400)
            elif "age restricted" in error_msg.lower():
                self.show_snackbar("Age restricted video", ft.Colors.RED_400)
            else:
                self.show_snackbar(f"Download failed: {error_msg}", ft.Colors.RED_400)
            
            self.reset_download_state()
    
    def reset_download_state(self):
        """Reset download state and clean UI"""
        self.is_downloading = False
        
        # Hide progress container after completion
        self.progress_container.visible = False
        
        # Reset progress values
        self.progress_status.value = "Preparing..."
        self.progress_status.color = ft.Colors.GREY_600
        self.progress_bar.value = 0.0
        self.progress_bar.color = ft.Colors.BLUE_600
        self.progress_percentage.value = "0%"
        self.progress_percentage.color = ft.Colors.BLUE_600
        self.progress_ring.value = 0.0
        self.progress_ring.color = ft.Colors.BLUE_600
        self.progress_details.value = ""
        self.speed_indicator.value = ""
        
        # Reset progress tracking variables
        self.current_progress = 0
        self.is_download_finished = False
        
        # Clear media info and preview
        self.media_info = None
        self.video_title = ""
        self.original_title = ""
        self.thumbnail_url = ""
        
        # Clear media preview
        self.thumbnail_image.parent.parent.visible = False
        self.title_field.value = ""
        self.title_field.read_only = True
        self.file_size_label.value = ""
        
        # Reset button states
        self.update_button_states()
        
        # Clear URL field for new download
        self.url_field.value = ""
        
        self.page.update()
    
    def update_button_states(self):
        """Update button states based on download status"""
        try:
            # Navigate to the button rows safely
            url_container = self.url_field.parent
            
            # Update paste button
            if hasattr(url_container, 'controls') and len(url_container.controls) > 0:
                first_row = url_container.controls[0]
                if hasattr(first_row, 'controls') and len(first_row.controls) > 0:
                    paste_button = first_row.controls[0]
                    paste_button.disabled = self.is_downloading
            
            # Update action buttons
            if hasattr(url_container, 'controls') and len(url_container.controls) > 1:
                second_row = url_container.controls[1]
                if hasattr(second_row, 'controls') and len(second_row.controls) > 0:
                    button_row = second_row.controls[0]
                    for button in button_row.controls:
                        button.disabled = self.is_downloading
        except Exception as e:
            print(f"Error updating button states: {e}")
        self.page.update()
    
    def progress_hook(self, d):
        """Enhanced progress hook for yt-dlp with detailed information and smooth updates"""
        try:
            if d['status'] == 'downloading':
                total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate', 1)
                downloaded_bytes = d.get('downloaded_bytes', 0)
                speed = d.get('speed', 0)
                eta = d.get('eta', 0)
                
                if total_bytes > 0:
                    # Calculate progress with higher precision for smooth animation
                    progress = (downloaded_bytes / total_bytes) * 100
                    
                    # Always update for smooth movement, but reduce debug output
                    self.current_progress = progress
                    self.is_download_finished = False
                    
                    # Update detailed progress information
                    self.progress_details.value = f"{self.format_bytes(downloaded_bytes)} / {self.format_bytes(total_bytes)}"
                    
                    # Update progress bar directly from hook for immediate response
                    progress_value = progress / 100.0
                    self.progress_bar.value = progress_value
                    self.progress_ring.value = progress_value
                    
                    # Update percentage text
                    if progress < 1:
                        self.progress_percentage.value = f"{progress:.1f}%"
                    else:
                        self.progress_percentage.value = f"{progress:.0f}%"
                    
                    # Update speed indicator with smooth transitions
                    if speed and speed > 0:
                        speed_text = f"{self.format_bytes(speed)}/s"
                        if eta and eta > 0:
                            eta_minutes = int(eta // 60)
                            eta_seconds = int(eta % 60)
                            speed_text += f" • {eta_minutes}:{eta_seconds:02d}"
                        self.speed_indicator.value = speed_text
                    else:
                        self.speed_indicator.value = "Calculating..."
                    
                    # Force UI update
                    try:
                        self.page.update()
                    except:
                        pass  # Ignore UI update errors in hook
            
            elif d['status'] == 'finished':
                self.current_progress = 100
                self.is_download_finished = True
                
                # Update final details immediately
                if 'total_bytes' in d:
                    final_size = self.format_bytes(d['total_bytes'])
                    self.progress_details.value = f"Completed: {final_size}"
                
                self.speed_indicator.value = "Download complete!"
                self.progress_status.value = "Completed"
                self.progress_status.color = ft.Colors.GREEN_600
                self.progress_percentage.color = ft.Colors.GREEN_600
                self.progress_ring.color = ft.Colors.GREEN_600
                self.progress_bar.color = ft.Colors.GREEN_600
                
                # Force immediate UI update
                self.page.update()
                
                print("Download completed - Progress: 100%")
                
        except Exception as e:
            print(f"Progress hook error: {e}")
    
    def format_bytes(self, bytes_value):
        """Format bytes into human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes_value < 1024.0:
                return f"{bytes_value:.1f} {unit}"
            bytes_value /= 1024.0
        return f"{bytes_value:.1f} TB"
    
    def show_snackbar(self, message: str, color):
        """Show a snackbar notification"""
        snackbar = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=color,
            duration=3000
        )
        self.page.overlay.append(snackbar)
        snackbar.open = True
        self.page.update()

def main(page: ft.Page):
    """Main function to run the app"""
    app = VideoDownloaderApp(page)
    page.update()

if __name__ == "__main__":
    ft.run(main)
