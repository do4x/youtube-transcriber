"""PyTranscriber — YouTube video transcription desktop app."""

import os
import sys

# Register NVIDIA DLL directories before any CUDA library is imported.
# pip installs them under site-packages/nvidia/*/bin/ which Windows
# doesn't search by default.
if sys.platform == "win32":
    import importlib.util
    _spec = importlib.util.find_spec("nvidia")
    if _spec and _spec.submodule_search_locations:
        _nvidia_dir = _spec.submodule_search_locations[0]
        _parent = os.path.dirname(_nvidia_dir)
        for _pkg in os.listdir(os.path.join(_parent, "nvidia")):
            _bin = os.path.join(_parent, "nvidia", _pkg, "bin")
            if os.path.isdir(_bin):
                os.add_dll_directory(_bin)
                # Also prepend to PATH so DLLs are found by any loading mechanism
                os.environ["PATH"] = _bin + os.pathsep + os.environ.get("PATH", "")

from app.ui import PyTranscriberApp


def main():
    app = PyTranscriberApp()
    app.mainloop()


if __name__ == "__main__":
    main()
