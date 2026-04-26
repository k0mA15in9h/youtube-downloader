import os
import re
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import yt_dlp
import webbrowser

class YouTubeDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Video Downloader")
        self.root.geometry("900x750")
        self.root.resizable(False, False)

        self.video_info = None
        self.search_results = []
        # Default download directory set to user's local Downloads folder
        self.download_dir = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Downloads"))

        self.setup_ui()

    def setup_ui(self):
        # --- Search Frame ---
        search_frame = ttk.Frame(self.root, padding=10)
        search_frame.pack(fill=tk.X)
        
        ttk.Label(search_frame, text="🔍 Search:").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=50)
        self.search_entry.pack(side=tk.LEFT, padx=10)
        self.search_entry.bind('<Return>', lambda e: self.search_videos_thread())
        
        # Filter dropdown
        ttk.Label(search_frame, text="Type:").pack(side=tk.LEFT)
        self.filter_var = tk.StringVar(value="All")
        self.filter_cb = ttk.Combobox(search_frame, textvariable=self.filter_var, 
                                       values=["All", "Videos", "Music", "Playlists", "Channels"], 
                                       state="readonly", width=12)
        self.filter_cb.pack(side=tk.LEFT, padx=5)
        
        self.search_btn = ttk.Button(search_frame, text="🔎 Search", command=self.search_videos_thread)
        self.search_btn.pack(side=tk.LEFT)
        
        # --- Search Results Frame (Card View) ---
        results_frame = ttk.LabelFrame(self.root, text="Search Results - Click on a card to select", padding=5)
        results_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Create scrollable canvas for card view
        self.results_canvas = tk.Canvas(results_frame, bg="white", highlightthickness=0)
        scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.results_canvas.yview)
        self.results_scrollable_frame = ttk.Frame(self.results_canvas)
        
        self.results_scrollable_frame.bind(
            "<Configure>",
            lambda e: self.results_canvas.configure(scrollregion=self.results_canvas.bbox("all"))
        )
        
        self.results_canvas.create_window((0, 0), window=self.results_scrollable_frame, anchor="nw")
        self.results_canvas.configure(yscrollcommand=scrollbar.set)
        
        self.results_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Bind mouse wheel scrolling
        self.results_canvas.bind_all("<MouseWheel>", self.on_mousewheel)
        
        # Store card references for selection
        self.result_cards = []
        
        # --- URL Input Frame ---
        url_frame = ttk.Frame(self.root, padding=10)
        url_frame.pack(fill=tk.X)
        
        ttk.Label(url_frame, text="URL:").pack(side=tk.LEFT)
        self.url_var = tk.StringVar()
        self.url_entry = ttk.Entry(url_frame, textvariable=self.url_var, width=60)
        self.url_entry.pack(side=tk.LEFT, padx=10)
        
        self.fetch_btn = ttk.Button(url_frame, text="Fetch Info", command=self.fetch_info_thread)
        self.fetch_btn.pack(side=tk.LEFT)

        # --- Video Info Frame ---
        info_frame = ttk.LabelFrame(self.root, text="Video Info", padding=10)
        info_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.title_var = tk.StringVar(value="Title: ")
        ttk.Label(info_frame, textvariable=self.title_var, wraplength=600).pack(anchor=tk.W)
        
        self.duration_var = tk.StringVar(value="Duration: ")
        ttk.Label(info_frame, textvariable=self.duration_var).pack(anchor=tk.W)

        # --- Download Options Frame ---
        options_frame = ttk.LabelFrame(self.root, text="Download Options", padding=10)
        options_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(options_frame, text="Format:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.format_var = tk.StringVar()
        self.format_cb = ttk.Combobox(options_frame, textvariable=self.format_var, state="readonly", width=40)
        self.format_cb.grid(row=0, column=1, sticky=tk.W, pady=5, padx=5)
        
        ttk.Label(options_frame, text="Save To:").grid(row=1, column=0, sticky=tk.W, pady=5)
        
        dir_frame = ttk.Frame(options_frame)
        dir_frame.grid(row=1, column=1, sticky=tk.W, pady=5, padx=5)
        ttk.Entry(dir_frame, textvariable=self.download_dir, state="readonly", width=50).pack(side=tk.LEFT)
        ttk.Button(dir_frame, text="Browse", command=self.browse_dir).pack(side=tk.LEFT, padx=5)
        
        self.playlist_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(options_frame, text="Download Entire Playlist (if URL is a playlist)", variable=self.playlist_var).grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=10)

        # --- Actions & Progress Frame ---
        action_frame = ttk.Frame(self.root, padding=10)
        action_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.download_btn = ttk.Button(action_frame, text="Download", state=tk.DISABLED, command=self.start_download_thread)
        self.download_btn.pack(side=tk.TOP, fill=tk.X, pady=5)
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(action_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=5)
        
        self.status_var = tk.StringVar(value="Status: Waiting for input...")
        ttk.Label(action_frame, textvariable=self.status_var).pack(anchor=tk.W)

    def browse_dir(self):
        """Allows user to select download destination directory."""
        directory = filedialog.askdirectory(initialdir=self.download_dir.get(), title="Select Download Folder")
        if directory:
            self.download_dir.set(directory)

    def search_videos_thread(self):
        """Runs search in a separate thread to prevent GUI freezing."""
        query = self.search_var.get().strip()
        if not query:
            messagebox.showwarning("Input Error", "Please enter a search query.")
            return

        self.search_btn.config(state=tk.DISABLED)
        
        # Clear previous results
        for widget in self.results_scrollable_frame.winfo_children():
            widget.destroy()
        self.result_cards = []
        
        # Show loading message
        loading_label = ttk.Label(self.results_scrollable_frame, text="🔍 Searching... Please wait...", font=("Arial", 11))
        loading_label.pack(pady=40)
        self.root.update_idletasks()
        
        self.set_status("🔍 Searching YouTube... (usually 1-3 seconds)")
        
        content_filter = self.filter_var.get()
        threading.Thread(target=self.search_videos, args=(query, content_filter), daemon=True).start()

    def search_videos(self, query, content_filter):
        """Uses yt-dlp to search for different types of content on YouTube - OPTIMIZED FOR SPEED."""
        try:
            # OPTIMIZED for SPEED - minimal metadata extraction
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': True,
                'skip_download': True,
                'no_color': True,
                'socket_timeout': 5,
                'skip_unavailable_videos': True,
                'flat_playlist': True,
            }
            
            # Build search query - REDUCED to 10 for faster results
            if content_filter == "Music":
                search_query = f"ytsearch10:{query} music"
            elif content_filter == "Videos":
                search_query = f"ytsearch10:{query}"
            elif content_filter == "Playlists":
                search_query = f"ytsearch10:playlist {query}"
            elif content_filter == "Channels":
                search_query = f"ytsearch10:{query}"
            else:  # All
                search_query = f"ytsearch10:{query}"
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(search_query, download=False)
                raw_results = info.get('entries', [])
            
            # Filter and categorize results
            filtered_results = self.filter_content_type(raw_results, content_filter)
            self.search_results = filtered_results[:10]  # Limit to 10 for instant display
            
            self.root.after(0, self.display_search_results)
        except Exception as e:
            self.root.after(0, self.handle_error, f"Search failed: {str(e)}")

    def filter_content_type(self, results, content_filter):
        """Filters and categorizes search results by content type."""
        filtered = []
        
        for result in results:
            if result is None:
                continue
            
            try:
                # For "All" filter, include everything
                if content_filter == "All":
                    if result.get('url'):
                        filtered.append(result)
                
                # Music filter
                elif content_filter == "Music":
                    title = result.get('title', '').lower()
                    # Include if it has music keywords
                    if any(keyword in title for keyword in ['music', 'song', 'audio', 'track', 'remix', 'mix', 'beat']):
                        if result.get('url'):
                            filtered.append(result)
                    elif result.get('url'):
                        filtered.append(result)  # Include videos too for music search
                
                # Videos filter
                elif content_filter == "Videos":
                    if result.get('url') and '/@' not in result.get('url', '') and '/channel/' not in result.get('url', ''):
                        filtered.append(result)
                
                # Playlists filter
                elif content_filter == "Playlists":
                    if result.get('_type') == 'playlist' or '/playlist' in result.get('url', ''):
                        if result.get('url'):
                            filtered.append(result)
                
                # Channels filter
                elif content_filter == "Channels":
                    url = result.get('url', '')
                    if '/@' in url or '/channel/' in url or '/user/' in url:
                        if result.get('url'):
                            filtered.append(result)
            except:
                continue
        
        return filtered

    def get_content_type(self, result):
        """Determines the content type of a search result."""
        if '_type' in result:
            result_type = result.get('_type')
            if result_type == 'playlist':
                return "Playlist"
            elif result_type == 'channel':
                return "Channel"
        
        # Check if it's a channel by URL
        if 'url' in result:
            url = result.get('url', '')
            if '/channel/' in url or '/user/' in url or '/@' in url:
                return "Channel"
        
        # Detect music by analyzing title and metadata
        title = result.get('title', '').lower()
        if any(keyword in title for keyword in ['music', 'song', 'audio', 'track', 'remix']):
            return "Music"
        
        # It's a regular video
        return "Video"

    def get_type_emoji(self, content_type):
        """Returns emoji based on content type."""
        emojis = {
            "Video": "🎬",
            "Music": "🎵",
            "Playlist": "📺",
            "Channel": "👤"
        }
        return emojis.get(content_type, "📄")

    def on_mousewheel(self, event):
        """Handle mouse wheel scrolling for canvas."""
        self.results_canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def display_search_results(self):
        """Displays search results as interactive card view."""
        # Clear previous cards
        for widget in self.results_scrollable_frame.winfo_children():
            widget.destroy()
        self.result_cards = []
        
        if not self.search_results:
            label = ttk.Label(self.results_scrollable_frame, text="❌ No results found. Try a different search query.", font=("Arial", 12))
            label.pack(pady=40)
            self.set_status("❌ No results found.")
            self.search_btn.config(state=tk.NORMAL)
            return
        
        # Create cards in a grid layout
        for idx, result in enumerate(self.search_results):
            self.create_result_card(idx, result)
        
        self.set_status(f"✅ Found {len(self.search_results)} results. Click on a card to select.")
        self.search_btn.config(state=tk.NORMAL)

    def create_result_card(self, idx, result):
        """Creates a card widget for a search result."""
        title = result.get('title', 'Unknown')
        duration = result.get('duration', 0)
        content_type = self.get_content_type(result)
        type_emoji = self.get_type_emoji(content_type)
        
        # Format duration
        if duration:
            duration_int = int(duration)
            duration_str = f"{duration_int // 60}:{duration_int % 60:02d}"
        else:
            duration_str = "LIVE" if "LIVE" in title.upper() else "N/A"
        
        # Create card frame
        card = tk.Frame(self.results_scrollable_frame, bg="#f0f0f0", relief=tk.RAISED, bd=2)
        card.pack(fill=tk.X, padx=5, pady=5)
        
        # Make card clickable
        card.bind("<Button-1>", lambda e, i=idx: self.on_card_selected(i))
        
        # Header with emoji and number
        header = tk.Frame(card, bg="#e0e0e0")
        header.pack(fill=tk.X, padx=5, pady=(5, 0))
        
        emoji_label = tk.Label(header, text=f"{type_emoji}", font=("Arial", 28), bg="#e0e0e0", width=3)
        emoji_label.pack(side=tk.LEFT, padx=5, pady=5)
        
        # Title and number
        title_frame = tk.Frame(header, bg="#e0e0e0")
        title_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        num_title = tk.Label(title_frame, text=f"#{idx + 1}", font=("Arial", 10, "bold"), bg="#e0e0e0", fg="gray")
        num_title.pack(anchor=tk.W)
        
        # Title label
        title_label = tk.Label(title_frame, text=title[:70], font=("Arial", 11, "bold"), bg="#e0e0e0", wraplength=500, justify=tk.LEFT)
        title_label.pack(anchor=tk.W, pady=2)
        
        # Duration label
        duration_label = tk.Label(header, text=f"⏱️ {duration_str}", font=("Arial", 9), bg="#e0e0e0", fg="darkblue")
        duration_label.pack(side=tk.RIGHT, padx=5, pady=5)
        
        # Description area with URL preview
        desc_frame = tk.Frame(card, bg="#f0f0f0")
        desc_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        url = result.get('url', 'No URL')
        url_label = tk.Label(desc_frame, text=f"🔗 {url[:60]}...", font=("Arial", 8), bg="#f0f0f0", fg="blue", wraplength=500, justify=tk.LEFT)
        url_label.pack(anchor=tk.W)
        
        # Bind click events to child widgets too
        for widget in [card, header, emoji_label, title_label, duration_label, desc_frame, url_label, title_frame, num_title]:
            widget.bind("<Button-1>", lambda e, i=idx: self.on_card_selected(i))
        
        self.result_cards.append((card, result))

    def on_card_selected(self, idx):
        """Handles when user clicks on a result card."""
        if idx < len(self.search_results):
            result = self.search_results[idx]
            video_url = result.get('url', '')
            
            if video_url:
                content_type = self.get_content_type(result)
                
                # Handle different content types
                if content_type == "Channel":
                    messagebox.showinfo("Channel Selected", 
                                      f"Channel: {result.get('title', 'Unknown')}\n\n"
                                      "You can browse this channel on YouTube.\n"
                                      "Downloading entire channel is not supported.")
                    webbrowser.open(video_url)
                elif content_type == "Playlist":
                    self.url_var.set(video_url)
                    self.playlist_var.set(True)
                    self.fetch_info_thread()
                else:
                    # Regular video or music
                    self.url_var.set(video_url)
                    self.fetch_info_thread()

    def on_result_selected(self, event):
        """Deprecated - use on_card_selected instead."""
        pass

    def set_status(self, msg):
        """Helper method to update status label cleanly."""
        self.status_var.set(f"Status: {msg}")
        self.root.update_idletasks()

    def fetch_info_thread(self):
        """Runs fetch_info in a separate thread to prevent GUI freezing."""
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("Input Error", "Please enter a valid URL.")
            return

        self.fetch_btn.config(state=tk.DISABLED)
        self.download_btn.config(state=tk.DISABLED)
        self.set_status("Fetching video information...")
        self.format_cb.set('')
        
        threading.Thread(target=self.fetch_info, args=(url,), daemon=True).start()

    def fetch_info(self, url):
        """Uses yt-dlp to extract video/playlist information without downloading."""
        ydl_opts = {
            'extract_flat': 'in_playlist',  # Do not extract full info for all playlist items quickly
            'quiet': True,
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                self.video_info = ydl.extract_info(url, download=False)
                
            # Update UI on the main thread safely
            self.root.after(0, self.update_ui_with_info)
        except Exception as e:
            self.root.after(0, self.handle_error, f"Failed to fetch info: {str(e)}")

    def update_ui_with_info(self):
        """Updates the GUI with fetched video title, duration, and formats."""
        if not self.video_info:
            return
            
        title = self.video_info.get('title', 'Unknown Title')
        
        if 'entries' in self.video_info:
            # Handle playlist info specifically
            entries_count = len(list(self.video_info['entries']))
            self.title_var.set(f"Playlist: {title} ({entries_count} videos)")
            self.duration_var.set("Duration: N/A (Playlist)")
        else:
            # Handle single video info
            self.title_var.set(f"Title: {title}")
            duration = self.video_info.get('duration_string', 'Unknown')
            self.duration_var.set(f"Duration: {duration}")

        # Basic default formats everybody wants
        formats = ["Highest Quality (Video+Audio)", "Audio Only (MP3)"]
        
        # Scrape and add specific resolutions available
        if 'formats' in self.video_info:
            resolutions = set()
            for f in self.video_info['formats']:
                if f.get('vcodec') != 'none' and f.get('height'):
                    resolutions.add(f.get('height'))
            
            sorted_res = sorted(list(resolutions), reverse=True)
            for res in sorted_res:
                if res >= 144: # Add reasonable/common heights dynamically
                    formats.append(f"{res}p")
                    
        self.format_cb['values'] = formats
        if formats:
            self.format_cb.current(0)
            
        self.set_status("Ready to download.")
        self.fetch_btn.config(state=tk.NORMAL)
        
        # Show dialog with Preview and Download options
        self.show_action_dialog()

    def show_action_dialog(self):
        """Shows a dialog asking user whether they want to preview or download."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Video Preview or Download")
        dialog.geometry("400x200")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        
        # Center the dialog relative to the main window
        dialog.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() // 2) - (dialog.winfo_width() // 2)
        y = self.root.winfo_y() + (self.root.winfo_height() // 2) - (dialog.winfo_height() // 2)
        dialog.geometry(f"+{x}+{y}")
        
        # Title label
        title_label = ttk.Label(dialog, text="What would you like to do?", font=("Arial", 12, "bold"))
        title_label.pack(pady=20)
        
        # Info text
        info_label = ttk.Label(dialog, text="Choose an option:", font=("Arial", 10))
        info_label.pack(pady=10)
        
        # Button frame
        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=20)
        
        def preview_action():
            url = self.url_var.get().strip()
            try:
                webbrowser.open(url)
                self.set_status("Opening video in browser for preview...")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to open video: {str(e)}")
            self.download_btn.config(state=tk.DISABLED)
            dialog.destroy()
        
        def download_action():
            self.download_btn.config(state=tk.NORMAL)
            self.set_status("Ready to download.")
            dialog.destroy()
        
        preview_btn = ttk.Button(btn_frame, text="👁️ Preview", command=preview_action, width=20)
        preview_btn.pack(side=tk.LEFT, padx=10)
        
        download_btn = ttk.Button(btn_frame, text="⬇️ Download", command=download_action, width=20)
        download_btn.pack(side=tk.LEFT, padx=10)

    def handle_error(self, msg):
        """Displays error message and resets UI states."""
        self.set_status("Error occurred.")
        messagebox.showerror("Error", msg)
        self.fetch_btn.config(state=tk.NORMAL)
        if self.video_info:
            self.download_btn.config(state=tk.NORMAL)

    def start_download_thread(self):
        """Runs download in a separate thread so GUI remains responsive while downloading."""
        self.fetch_btn.config(state=tk.DISABLED)
        self.download_btn.config(state=tk.DISABLED)
        self.progress_var.set(0)
        
        format_choice = self.format_var.get()
        url = self.url_var.get().strip()
        download_dir = self.download_dir.get()
        is_playlist = self.playlist_var.get()
        
        threading.Thread(target=self.download_video, args=(url, format_choice, download_dir, is_playlist), daemon=True).start()

    def download_video(self, url, format_choice, download_dir, is_playlist):
        """Configures yt-dlp options based on user choices and starts download."""
        ydl_opts = {
            'outtmpl': os.path.join(download_dir, '%(title)s.%(ext)s'),
            'noplaylist': not is_playlist,
            'progress_hooks': [self.progress_hook],
            'quiet': True,
            'no_warnings': True,
        }

        # Setup yt-dlp format rules corresponding to user selection
        if format_choice == "Highest Quality (Video+Audio)":
            ydl_opts['format'] = 'bestvideo+bestaudio/best'
            ydl_opts['merge_output_format'] = 'mp4'
        elif format_choice == "Audio Only (MP3)":
            ydl_opts['format'] = 'bestaudio/best'
            ydl_opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }]
        elif format_choice.endswith('p'):
            # Example parsing: "1080p" -> "1080"
            res = format_choice[:-1]
            ydl_opts['format'] = f'bestvideo[height<={res}]+bestaudio/best[height<={res}]'
            ydl_opts['merge_output_format'] = 'mp4'
        else:
            ydl_opts['format'] = 'best'

        try:
            self.root.after(0, self.set_status, "Starting download...")
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            self.root.after(0, self.download_complete)
        except Exception as e:
            self.root.after(0, self.handle_error, f"Download failed:\\n{str(e)}\\n\\nNote: Did you install FFmpeg? It is required to merge high quality video and audio.")

    def progress_hook(self, d):
        """Callback from yt-dlp to update download progress and status text."""
        if d['status'] == 'downloading':
            percent_str = d.get('_percent_str', '0.0%')
            # Strip ANSI color characters injected by yt-dlp
            percent_str = re.sub(r'\x1b[^m]*m', '', percent_str)
            
            try:
                percent = float(percent_str.replace('%', '').strip())
                self.root.after(0, self.progress_var.set, percent)
            except ValueError:
                pass
                
            speed = d.get('_speed_str', 'N/A')
            eta = d.get('_eta_str', 'N/A')
            
            cleaned_percent = percent_str.strip()
            msg = f"Downloading: {cleaned_percent} | Speed: {speed} | ETA: {eta}"
            
            # Strip ANSI from full message too
            msg = re.sub(r'\x1b[^m]*m', '', msg)
            self.root.after(0, self.set_status, msg)
            
        elif d['status'] == 'finished':
            self.root.after(0, self.set_status, "Download complete! Processing/Merging file...")

    def download_complete(self):
        """Called when yt-dlp finishes downloading and processing."""
        self.progress_var.set(100)
        self.set_status("Done!")
        messagebox.showinfo("Success", "Download completed successfully!")
        self.fetch_btn.config(state=tk.NORMAL)
        self.download_btn.config(state=tk.NORMAL)

if __name__ == "__main__":
    root = tk.Tk()
    app = YouTubeDownloaderApp(root)
    root.mainloop()
