from datetime import datetime


LANGUAGE_NAMES = {
    "af": "Afrikaans", "ar": "Arabic", "bg": "Bulgarian", "bn": "Bengali",
    "ca": "Catalan", "cs": "Czech", "da": "Danish", "de": "German",
    "el": "Greek", "en": "English", "es": "Spanish", "et": "Estonian",
    "fa": "Persian", "fi": "Finnish", "fr": "French", "he": "Hebrew",
    "hi": "Hindi", "hr": "Croatian", "hu": "Hungarian", "id": "Indonesian",
    "it": "Italian", "ja": "Japanese", "ko": "Korean", "lt": "Lithuanian",
    "lv": "Latvian", "ms": "Malay", "nl": "Dutch", "no": "Norwegian",
    "pl": "Polish", "pt": "Portuguese", "ro": "Romanian", "ru": "Russian",
    "sk": "Slovak", "sl": "Slovenian", "sr": "Serbian", "sv": "Swedish",
    "th": "Thai", "tr": "Turkish", "uk": "Ukrainian", "ur": "Urdu",
    "vi": "Vietnamese", "zh": "Chinese",
}


def _format_timestamp(seconds):
    """Convert seconds to HH:MM:SS or MM:SS format."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def _format_duration(total_seconds):
    """Format a total duration for display."""
    return _format_timestamp(total_seconds)


def _language_name(code):
    """Get the human-readable name for a language code."""
    return LANGUAGE_NAMES.get(code, code.upper())


def _group_into_paragraphs(segments, pause_threshold=2.0, max_segments=6):
    """Group segments into paragraphs based on pauses and segment count.

    A new paragraph starts when:
    - The gap between two segments exceeds pause_threshold seconds, OR
    - The current paragraph already has max_segments segments.
    """
    if not segments:
        return []

    paragraphs = []
    current = [segments[0]]

    for i in range(1, len(segments)):
        prev_end = segments[i - 1]["end"]
        curr_start = segments[i]["start"]
        gap = curr_start - prev_end

        if gap >= pause_threshold or len(current) >= max_segments:
            paragraphs.append(current)
            current = [segments[i]]
        else:
            current.append(segments[i])

    if current:
        paragraphs.append(current)

    return paragraphs


def format_human(video_info, transcription):
    """Format the transcription for human reading.

    Produces a structured markdown document with timestamps and paragraphs.
    """
    lang_code = transcription["language"]
    lang_name = _language_name(lang_code)
    confidence = transcription["language_probability"] * 100
    duration = _format_duration(video_info.get("duration", 0))
    today = datetime.now().strftime("%Y-%m-%d")

    lines = [
        f"# {video_info.get('title', 'Untitled')}",
        "",
        f"**Channel:** {video_info.get('channel', 'Unknown')}  ",
        f"**Language:** {lang_name} ({confidence:.1f}% confidence)  ",
        f"**Duration:** {duration}  ",
        f"**Source:** {video_info.get('url', '')}  ",
        f"**Transcribed:** {today}",
        "",
        "---",
        "",
    ]

    paragraphs = _group_into_paragraphs(transcription["segments"])

    for para in paragraphs:
        start = _format_timestamp(para[0]["start"])
        end = _format_timestamp(para[-1]["end"])
        lines.append(f"**[{start} - {end}]**")
        text = " ".join(seg["text"] for seg in para)
        lines.append(text)
        lines.append("")

    return "\n".join(lines)


def format_agent(video_info, transcription):
    """Format the transcription for AI/agent consumption.

    Produces a clean document with YAML frontmatter and continuous text,
    optimized for LLM context windows.
    """
    lang_code = transcription["language"]
    confidence = transcription["language_probability"]
    duration = video_info.get("duration", 0)
    today = datetime.now().strftime("%Y-%m-%d")
    segments = transcription["segments"]

    # YAML frontmatter
    title = video_info.get("title", "Untitled").replace('"', '\\"')
    channel = video_info.get("channel", "Unknown").replace('"', '\\"')

    lines = [
        "---",
        f'title: "{title}"',
        f'channel: "{channel}"',
        f"language: {lang_code}",
        f"language_confidence: {confidence:.3f}",
        f"duration_seconds: {duration}",
        f'source: "{video_info.get("url", "")}"',
        f"transcribed: {today}",
        f"segment_count: {len(segments)}",
        "---",
        "",
    ]

    # Group into paragraphs with a higher threshold (less breaks = fewer tokens)
    paragraphs = _group_into_paragraphs(segments, pause_threshold=4.0, max_segments=12)

    for para in paragraphs:
        text = " ".join(seg["text"] for seg in para)
        lines.append(text)
        lines.append("")

    return "\n".join(lines)
