import os
import tempfile
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("SR_GENERATED_DIR", tempfile.mkdtemp(prefix="sr_gen_"))   # tests never overwrite data/tracks/generated.json
