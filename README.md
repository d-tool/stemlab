# STEMLAB 0.1
Unmix your music.
Turn an MP3 into its individual layers. StemLab separates a track into stems such as vocals, drums, bass, piano and guitar—giving you the freedom to remix, practice or explore your music in a whole new way.

Local prototype for Ubuntu, recommended Python 3.11. Install FFmpeg and Python venv support using your distribution package manager. In the project folder:

```bash
python3.11 -m venv .venv    // oder python3.10..??
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 5050
```
Open http://127.0.0.1:5050. If port 5050 is occupied use 5051 instead. First separation downloads Demucs model weights; CPU processing can take several minutes or longer. Six-stem model includes experimental piano/guitar separation. Original is muted by default. Solo or unmute it to hear it. Click waveform to seek. Projects are stored in projects/. Keep server running while processing; interrupted jobs need re-upload. Local single-user prototype, not safe to expose publicly. Use tracks you have rights to sample. No individual drum hit extraction yet. End-to-end model inference has not been tested in the build environment.

Demucs model weights are cached in `.cache/torch/hub/checkpoints/` inside the project directory and reused for later separations. They are not committed to Git. Deleting the cache requires downloading the weights again.
Use **Model cache** in the interface to inspect the cached files and their size, or clear them after confirmation. Clearing is unavailable while separation is running and does not remove projects or audio files.

Select a saved project and use **Delete project** to permanently remove its source, stems and other project files after confirmation. Projects cannot be deleted while they are being uploaded or processed.

## License

This project is licensed under the MIT License (see [LICENSE](LICENSE)).

It builds on [FastAPI](https://github.com/tiangolo/fastapi) (MIT), [Uvicorn](https://github.com/encode/uvicorn) (BSD-3-Clause), [Demucs](https://github.com/facebookresearch/demucs) (MIT) and [PyTorch](https://github.com/pytorch/pytorch) (BSD-3-Clause). It also shells out to a separately installed [FFmpeg](https://ffmpeg.org) binary (not bundled) for audio conversion.

## Author

Written by GPT-6.2
