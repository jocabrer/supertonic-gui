import threading
import time
from pathlib import Path

import customtkinter as ctk
import sounddevice as sd
import soundfile as sf
from supertonic import TTS

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

VOICES = ["M1", "M2", "M3", "M4", "M5", "F1", "F2", "F3", "F4", "F5"]
LANGUAGES = [
    "en", "ko", "ja", "es", "fr", "de", "it", "pt", "ru",
    "ar", "bg", "cs", "da", "el", "et", "fi", "hi", "hr",
    "hu", "id", "lt", "lv", "nl", "pl", "ro", "sk", "sl",
    "sv", "tr", "uk", "vi", "na",
]


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SuperTonic TTS")
        self.geometry("720x680")
        self.minsize(600, 600)

        self.tts = None
        self.last_wav = None
        self.last_sr = None
        self.is_loading = True
        self.is_generating = False

        self._build_ui()
        self._init_tts_async()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkLabel(
            self, text="SuperTonic TTS", font=ctk.CTkFont(size=22, weight="bold")
        )
        header.grid(row=0, column=0, pady=(15, 5), sticky="n")

        main = ctk.CTkFrame(self)
        main.grid(row=1, column=0, padx=15, pady=(0, 10), sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(0, weight=1)

        self.textbox = ctk.CTkTextbox(main, wrap="word", font=ctk.CTkFont(size=14))
        self.textbox.grid(row=0, column=0, pady=(10, 10), padx=10, sticky="nsew")
        self.textbox.insert("1.0", "Write or paste your text here...")

        controls = ctk.CTkFrame(main, fg_color="transparent")
        controls.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="ew")
        controls.grid_columnconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkLabel(controls, text="Voice:").grid(row=0, column=0, sticky="w")
        self.voice_var = ctk.StringVar(value="M1")
        self.voice_menu = ctk.CTkOptionMenu(
            controls, variable=self.voice_var, values=VOICES, width=100
        )
        self.voice_menu.grid(row=1, column=0, padx=(0, 5), sticky="ew")

        ctk.CTkLabel(controls, text="Language:").grid(row=0, column=1, sticky="w")
        self.lang_var = ctk.StringVar(value="en")
        self.lang_menu = ctk.CTkOptionMenu(
            controls, variable=self.lang_var, values=LANGUAGES, width=100
        )
        self.lang_menu.grid(row=1, column=1, padx=5, sticky="ew")

        ctk.CTkLabel(controls, text="Speed:").grid(row=0, column=2, sticky="w")
        speed_frame = ctk.CTkFrame(controls, fg_color="transparent")
        speed_frame.grid(row=1, column=2, padx=5, sticky="ew")
        speed_frame.grid_columnconfigure(0, weight=1)
        self.speed_slider = ctk.CTkSlider(
            speed_frame, from_=0.5, to=2.0, number_of_steps=30,
            command=self._on_speed_change
        )
        self.speed_slider.set(1.05)
        self.speed_slider.grid(row=0, column=0, sticky="ew")
        self.speed_label = ctk.CTkLabel(speed_frame, text="1.05", width=40)
        self.speed_label.grid(row=0, column=1, padx=(5, 0))

        ctk.CTkLabel(controls, text="Quality:").grid(row=0, column=3, sticky="w")
        steps_frame = ctk.CTkFrame(controls, fg_color="transparent")
        steps_frame.grid(row=1, column=3, padx=(5, 0), sticky="ew")
        steps_frame.grid_columnconfigure(0, weight=1)
        self.steps_slider = ctk.CTkSlider(
            steps_frame, from_=4, to=50, number_of_steps=46,
            command=self._on_steps_change
        )
        self.steps_slider.set(8)
        self.steps_slider.grid(row=0, column=0, sticky="ew")
        self.steps_label = ctk.CTkLabel(steps_frame, text="8", width=40)
        self.steps_label.grid(row=0, column=1, padx=(5, 0))

        self.generate_btn = ctk.CTkButton(
            main, text="Generate Speech", height=40,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._on_generate
        )
        self.generate_btn.grid(row=2, column=0, padx=10, pady=(0, 10), sticky="ew")

        audio_frame = ctk.CTkFrame(main, fg_color="transparent")
        audio_frame.grid(row=3, column=0, padx=10, pady=(0, 10), sticky="ew")
        audio_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self.info_label = ctk.CTkLabel(audio_frame, text="", font=ctk.CTkFont(size=13))
        self.info_label.grid(row=0, column=0, columnspan=3, pady=(0, 5), sticky="w")

        self.play_btn = ctk.CTkButton(
            audio_frame, text="Play", state="disabled",
            command=self._on_play
        )
        self.play_btn.grid(row=1, column=0, padx=(0, 3), sticky="ew")

        self.save_btn = ctk.CTkButton(
            audio_frame, text="Save WAV", state="disabled",
            command=self._on_save
        )
        self.save_btn.grid(row=1, column=1, padx=3, sticky="ew")

        self.loading_bar = ctk.CTkProgressBar(audio_frame, mode="indeterminate")
        self.loading_bar.grid(row=1, column=2, padx=(3, 0), sticky="ew")
        self.loading_bar.grid_remove()

        self.status_var = ctk.StringVar(value="Initializing model...")
        self.status_bar = ctk.CTkLabel(
            self, textvariable=self.status_var, anchor="w",
            font=ctk.CTkFont(size=12)
        )
        self.status_bar.grid(row=2, column=0, padx=15, pady=(0, 10), sticky="ew")

    def _on_speed_change(self, val):
        self.speed_label.configure(text=f"{val:.2f}")

    def _on_steps_change(self, val):
        self.steps_label.configure(text=str(int(val)))

    def _init_tts_async(self):
        self.loading_bar.grid()
        self.loading_bar.start()

        def task():
            try:
                self.tts = TTS(auto_download=True)
                self.after(0, self._on_tts_ready)
            except Exception as e:
                self.after(0, lambda: self._on_tts_error(str(e)))

        threading.Thread(target=task, daemon=True).start()

    def _on_tts_ready(self):
        self.loading_bar.stop()
        self.loading_bar.grid_remove()
        self.is_loading = False
        self.status_var.set("Ready")
        self.generate_btn.configure(state="normal")

    def _on_tts_error(self, msg):
        self.loading_bar.stop()
        self.loading_bar.grid_remove()
        self.is_loading = False
        self.status_var.set(f"Error: {msg}")
        self.generate_btn.configure(state="disabled")

    def _on_generate(self):
        text = self.textbox.get("1.0", "end").strip()
        if not text:
            self.status_var.set("Please enter some text")
            return
        if self.is_generating:
            return

        self.is_generating = True
        self.generate_btn.configure(state="disabled", text="Generating...")
        self.play_btn.configure(state="disabled")
        self.save_btn.configure(state="disabled")
        self.info_label.configure(text="")
        self.status_var.set("Generating speech...")

        voice = self.voice_var.get()
        lang = self.lang_var.get()
        speed = self.speed_slider.get()
        steps = int(self.steps_slider.get())

        def task():
            try:
                style = self.tts.get_voice_style(voice)
                wav, duration = self.tts.synthesize(
                    text, voice_style=style, lang=lang,
                    speed=speed, total_steps=steps
                )
                self.after(0, lambda: self._on_generation_done(wav, duration))
            except Exception as e:
                self.after(0, lambda: self._on_generation_error(str(e)))

        threading.Thread(target=task, daemon=True).start()

    def _on_generation_done(self, wav, duration):
        self.last_wav = wav
        self.last_sr = self.tts.sample_rate
        self.is_generating = False
        self.generate_btn.configure(state="normal", text="Generate Speech")
        self.play_btn.configure(state="normal")
        self.save_btn.configure(state="normal")
        dur_secs = float(duration[0])
        self.info_label.configure(
            text=f"Generated {dur_secs:.1f}s  |  Voice: {self.voice_var.get()}"
        )
        self.status_var.set("Done")

    def _on_generation_error(self, msg):
        self.is_generating = False
        self.generate_btn.configure(state="normal", text="Generate Speech")
        self.status_var.set(f"Error: {msg}")

    def _on_play(self):
        if self.last_wav is None:
            return
        try:
            sd.play(self.last_wav.squeeze(), self.last_sr)
            self.status_var.set("Playing...")
            threading.Thread(
                target=lambda: (
                    sd.wait(),
                    self.after(0, lambda: self.status_var.set("Done"))
                ),
                daemon=True
            ).start()
        except Exception as e:
            self.status_var.set(f"Playback error: {e}")

    def _on_save(self):
        if self.last_wav is None:
            return
        filepath = Path.home() / "Desktop" / "supertonic_output.wav"
        sf.write(str(filepath), self.last_wav.squeeze(), self.last_sr)
        self.status_var.set(f"Saved to {filepath}")


if __name__ == "__main__":
    app = App()
    app.mainloop()
