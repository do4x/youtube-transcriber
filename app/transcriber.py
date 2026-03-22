from faster_whisper import WhisperModel


class Transcriber:
    """Transcribes audio using faster-whisper with automatic language detection."""

    # Cache loaded models so switching between transcriptions is instant
    _model_cache = {}

    def __init__(self, model_size="medium", device="cuda", compute_type=None):
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type or ("float16" if device == "cuda" else "int8")

        cache_key = (model_size, device, self.compute_type)
        if cache_key not in Transcriber._model_cache:
            Transcriber._model_cache[cache_key] = WhisperModel(
                model_size, device=device, compute_type=self.compute_type
            )
        self.model = Transcriber._model_cache[cache_key]

    def transcribe(self, audio_path, duration=None, progress_callback=None):
        """Transcribe an audio file.

        Returns a dict with language, language_probability, and segments.
        Each segment has start, end, and text fields.
        """
        segments_gen, info = self.model.transcribe(audio_path, beam_size=5)

        segments = []
        for segment in segments_gen:
            segments.append(
                {
                    "start": segment.start,
                    "end": segment.end,
                    "text": segment.text.strip(),
                }
            )
            if progress_callback and duration and duration > 0:
                progress = min(segment.end / duration, 1.0)
                progress_callback(progress)

        if progress_callback:
            progress_callback(1.0)

        return {
            "language": info.language,
            "language_probability": info.language_probability,
            "segments": segments,
        }
