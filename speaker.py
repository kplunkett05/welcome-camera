import os
import subprocess


class Speaker:
    def __init__(self, rate: int = 160, volume: float = 0.9):
        self.piper_path = os.path.expanduser("~/piper/piper")
        self.model_path = os.path.expanduser("~/piper/en_US-lessac-medium.onnx")
        self.tmp_wav = "/tmp/welcome_camera_tts.wav"

        # Fall back to espeak-ng if piper isn't installed
        self.use_piper = os.path.isfile(self.piper_path) and os.path.isfile(self.model_path)

        if self.use_piper:
            print("[speaker] Using Piper TTS")
        else:
            print("[speaker] Piper not found, falling back to espeak-ng")
            self.rate = rate
            self.amplitude = int(volume * 200)

    def speak(self, text: str) -> None:
        try:
            if self.use_piper:
                subprocess.run(
                    [self.piper_path, "--model", self.model_path, "--output_file", self.tmp_wav],
                    input=text.encode("utf-8"),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                subprocess.run(
                    ["pw-play", self.tmp_wav],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            else:
                subprocess.run(
                    ["espeak-ng", "-s", str(self.rate), "-a", str(self.amplitude), text],
                    check=True,
                )
        except Exception as e:
            print(f"[speaker] TTS error: {e}")


if __name__ == "__main__":
    s = Speaker()
    s.speak("Good evening, Kevin! It's 7:45 pm. It's 62 degrees and partly cloudy right now.")
    print("Done.")
