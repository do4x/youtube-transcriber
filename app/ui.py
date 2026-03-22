import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

from app.downloader import VideoDownloader
from app.transcriber import Transcriber
from app.formatter import format_human, format_agent


# ── Appearance ──────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

MODEL_SIZES = ["tiny", "base", "small", "medium", "large-v3"]
DEFAULT_MODEL = "medium"


class PyTranscriberApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # ── Window setup ────────────────────────────────────────────────────
        self.title("PyTranscriber")
        self.geometry("960x760")
        self.minsize(720, 560)

        # State
        self._transcription_data = None  # raw transcription result
        self._video_info = None          # video metadata
        self._running = False

        # ── Build UI ────────────────────────────────────────────────────────
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(5, weight=1)  # output area expands

        self._build_header(row=0)
        self._build_url_bar(row=1)
        self._build_settings(row=2)
        self._build_action(row=3)
        self._build_progress(row=4)
        self._build_output(row=5)
        self._build_bottom_buttons(row=6)

    # ── Header ──────────────────────────────────────────────────────────────
    def _build_header(self, row):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.grid(row=row, column=0, sticky="ew", padx=28, pady=(22, 4))

        ctk.CTkLabel(
            frame, text="PyTranscriber",
            font=ctk.CTkFont(size=26, weight="bold"),
        ).pack(anchor="w")

        ctk.CTkLabel(
            frame, text="YouTube video transcription  —  local Whisper, GPU-accelerated",
            font=ctk.CTkFont(size=13),
            text_color=("gray50", "gray60"),
        ).pack(anchor="w")

    # ── URL bar ─────────────────────────────────────────────────────────────
    def _build_url_bar(self, row):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.grid(row=row, column=0, sticky="ew", padx=28, pady=(14, 4))
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(frame, text="YouTube URL", font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 4)
        )

        self.url_entry = ctk.CTkEntry(
            frame, placeholder_text="https://www.youtube.com/watch?v=...",
            height=40, font=ctk.CTkFont(size=14),
        )
        self.url_entry.grid(row=1, column=0, sticky="ew", padx=(0, 8))

        ctk.CTkButton(
            frame, text="Paste", width=72, height=40,
            command=self._paste_url,
        ).grid(row=1, column=1)

    # ── Settings ────────────────────────────────────────────────────────────
    def _build_settings(self, row):
        frame = ctk.CTkFrame(self)
        frame.grid(row=row, column=0, sticky="ew", padx=28, pady=(14, 4))

        # Model size
        ctk.CTkLabel(frame, text="Model", font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=16, pady=(14, 4)
        )
        self.model_var = ctk.StringVar(value=DEFAULT_MODEL)
        ctk.CTkOptionMenu(
            frame, variable=self.model_var, values=MODEL_SIZES,
            width=160, height=32,
        ).grid(row=0, column=1, sticky="w", padx=(0, 32), pady=(14, 4))

        # Output mode
        ctk.CTkLabel(frame, text="Output", font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=2, sticky="w", padx=(0, 8), pady=(14, 4)
        )
        self.output_mode_var = ctk.StringVar(value="Human")
        self.output_toggle = ctk.CTkSegmentedButton(
            frame, values=["Human", "Agent"],
            variable=self.output_mode_var,
            command=self._on_output_mode_change,
        )
        self.output_toggle.grid(row=0, column=3, sticky="w", padx=(0, 32), pady=(14, 4))

        # Device
        ctk.CTkLabel(frame, text="Device", font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=4, sticky="w", padx=(0, 8), pady=(14, 4)
        )
        self.device_var = ctk.StringVar(value="GPU")
        ctk.CTkSegmentedButton(
            frame, values=["GPU", "CPU"],
            variable=self.device_var,
        ).grid(row=0, column=5, sticky="w", padx=(0, 16), pady=(14, 4))

        frame.grid_columnconfigure(6, weight=1)  # absorb extra space

        # Info row
        self.settings_info = ctk.CTkLabel(
            frame, text="",
            font=ctk.CTkFont(size=11), text_color=("gray50", "gray60"),
        )
        self.settings_info.grid(
            row=1, column=0, columnspan=7, sticky="w", padx=16, pady=(2, 12)
        )
        self._update_settings_info()
        self.model_var.trace_add("write", lambda *_: self._update_settings_info())
        self.device_var.trace_add("write", lambda *_: self._update_settings_info())

    def _update_settings_info(self):
        vram = {
            "tiny": "~1 GB", "base": "~1 GB", "small": "~2 GB",
            "medium": "~5 GB", "large-v3": "~10 GB",
        }
        model = self.model_var.get()
        device = self.device_var.get()
        hint = f"VRAM usage: {vram.get(model, '?')}" if device == "GPU" else "Running on CPU (slower)"
        self.settings_info.configure(text=hint)

    # ── Transcribe button ───────────────────────────────────────────────────
    def _build_action(self, row):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.grid(row=row, column=0, sticky="ew", padx=28, pady=(14, 4))
        frame.grid_columnconfigure(0, weight=1)

        self.transcribe_btn = ctk.CTkButton(
            frame, text="\u25B6  Transcribe", height=44,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._start_transcription,
        )
        self.transcribe_btn.grid(row=0, column=0, sticky="ew")

    # ── Progress ────────────────────────────────────────────────────────────
    def _build_progress(self, row):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.grid(row=row, column=0, sticky="ew", padx=28, pady=(8, 0))
        frame.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(
            frame, text="Ready", anchor="w",
            font=ctk.CTkFont(size=12), text_color=("gray50", "gray60"),
        )
        self.status_label.grid(row=0, column=0, sticky="ew")

        self.progress_bar = ctk.CTkProgressBar(frame, height=6)
        self.progress_bar.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self.progress_bar.set(0)

    # ── Output area ─────────────────────────────────────────────────────────
    def _build_output(self, row):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.grid(row=row, column=0, sticky="nsew", padx=28, pady=(12, 4))
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1)

        self.output_text = ctk.CTkTextbox(
            frame, wrap="word",
            font=ctk.CTkFont(family="Consolas", size=13),
            state="disabled",
        )
        self.output_text.grid(row=0, column=0, sticky="nsew")

    # ── Bottom buttons ──────────────────────────────────────────────────────
    def _build_bottom_buttons(self, row):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.grid(row=row, column=0, sticky="ew", padx=28, pady=(8, 20))

        self.copy_btn = ctk.CTkButton(
            frame, text="Copy to Clipboard", width=160, height=36,
            state="disabled", command=self._copy_output,
        )
        self.copy_btn.pack(side="left", padx=(0, 8))

        self.save_btn = ctk.CTkButton(
            frame, text="Save to File", width=160, height=36,
            state="disabled", command=self._save_output,
        )
        self.save_btn.pack(side="left")

    # ── Actions ─────────────────────────────────────────────────────────────
    def _paste_url(self):
        try:
            clipboard = self.clipboard_get()
            self.url_entry.delete(0, "end")
            self.url_entry.insert(0, clipboard.strip())
        except tk.TclError:
            pass

    def _on_output_mode_change(self, _value=None):
        """Re-format existing transcription when the user toggles output mode."""
        if self._transcription_data and self._video_info:
            self._display_formatted()

    def _set_status(self, text):
        self.status_label.configure(text=text)

    def _set_progress(self, value):
        self.progress_bar.set(max(0.0, min(1.0, value)))

    def _set_output(self, text):
        self.output_text.configure(state="normal")
        self.output_text.delete("1.0", "end")
        self.output_text.insert("1.0", text)
        self.output_text.configure(state="disabled")

    def _enable_buttons(self, enabled=True):
        state = "normal" if enabled else "disabled"
        self.copy_btn.configure(state=state)
        self.save_btn.configure(state=state)

    def _display_formatted(self):
        mode = self.output_mode_var.get()
        if mode == "Human":
            text = format_human(self._video_info, self._transcription_data)
        else:
            text = format_agent(self._video_info, self._transcription_data)
        self._set_output(text)

    # ── Transcription pipeline ──────────────────────────────────────────────
    def _start_transcription(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("No URL", "Please enter a YouTube URL.")
            return

        if self._running:
            return

        self._running = True
        self.transcribe_btn.configure(state="disabled", text="Transcribing...")
        self._enable_buttons(False)
        self._set_output("")
        self._set_progress(0)

        thread = threading.Thread(target=self._run_pipeline, args=(url,), daemon=True)
        thread.start()

    def _run_pipeline(self, url):
        """Run the full download → transcribe → format pipeline in a background thread."""
        audio_path = None
        try:
            # ── Step 1: Download ────────────────────────────────────────────
            self.after(0, self._set_status, "Downloading audio...")
            downloader = VideoDownloader()

            def dl_progress(p):
                self.after(0, self._set_progress, p * 0.25)

            video_info = downloader.download_audio(url, progress_callback=dl_progress)
            audio_path = video_info["audio_path"]

            # ── Step 2: Load model & transcribe ─────────────────────────────
            model_size = self.model_var.get()
            device = "cuda" if self.device_var.get() == "GPU" else "cpu"

            self.after(0, self._set_status, f"Loading {model_size} model...")
            self.after(0, self._set_progress, 0.28)

            try:
                transcriber = Transcriber(model_size=model_size, device=device)
            except Exception as e:
                if device == "cuda":
                    self.after(0, self._set_status, "GPU failed, falling back to CPU...")
                    transcriber = Transcriber(model_size=model_size, device="cpu")
                else:
                    raise e

            self.after(0, self._set_status, "Transcribing...")
            self.after(0, self._set_progress, 0.30)

            def tr_progress(p):
                self.after(0, self._set_progress, 0.30 + p * 0.65)

            transcription = transcriber.transcribe(
                audio_path,
                duration=video_info.get("duration"),
                progress_callback=tr_progress,
            )

            # ── Step 3: Store results and format ────────────────────────────
            self._video_info = video_info
            self._transcription_data = transcription

            lang = transcription["language"]
            from app.formatter import _language_name
            lang_display = _language_name(lang)

            self.after(0, self._set_progress, 1.0)
            self.after(0, self._set_status, f"Done — detected {lang_display}")
            self.after(0, self._display_formatted)
            self.after(0, self._enable_buttons, True)

        except Exception as exc:
            self.after(0, self._set_status, f"Error: {exc}")
            self.after(0, self._set_progress, 0)
        finally:
            if audio_path:
                VideoDownloader.cleanup(audio_path)
            self._running = False
            self.after(0, lambda: self.transcribe_btn.configure(
                state="normal", text="\u25B6  Transcribe"
            ))

    # ── Copy / Save ─────────────────────────────────────────────────────────
    def _copy_output(self):
        text = self.output_text.get("1.0", "end").strip()
        if text:
            self.clipboard_clear()
            self.clipboard_append(text)
            self._set_status("Copied to clipboard")

    def _save_output(self):
        text = self.output_text.get("1.0", "end").strip()
        if not text:
            return

        mode = self.output_mode_var.get()
        ext = ".md" if mode == "Human" else ".txt"
        title = (self._video_info or {}).get("title", "transcript")
        # Sanitize the title for use as a filename
        safe_title = "".join(c if c.isalnum() or c in " _-" else "_" for c in title)[:80]
        default_name = f"{safe_title}{ext}"

        path = filedialog.asksaveasfilename(
            initialdir=os.path.join(os.path.dirname(__file__), "..", "output"),
            initialfile=default_name,
            defaultextension=ext,
            filetypes=[("Markdown", "*.md"), ("Text", "*.txt"), ("All files", "*.*")],
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            self._set_status(f"Saved to {os.path.basename(path)}")
