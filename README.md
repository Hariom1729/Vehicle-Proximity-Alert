# Vehicle Proximity Alert

Detect vehicles, bicycles and people in a video using the included YOLOv4-tiny model. The colored regions show image-based proximity. Object labels show estimated distance in metres, based on assumed object widths and a 60-degree horizontal camera field of view. These estimates can be very inaccurate, particularly for angled, obscured or unusually sized objects. Set `CAMERA_HORIZONTAL_FOV_DEGREES` in `proximity_alert.py` to your calibrated camera value for a better estimate. Do not use these estimates for driving or collision avoidance.

## Windows: one-click setup

Download and extract the project on a 64-bit Windows computer, put the sample `video.mp4` from the repository release in the project folder, and double-click `Run-Windows.bat`. The first run downloads Python 3.13 from python.org, installs it inside the project folder, creates a Windows virtual environment, and installs the dependencies. It then plays `video.mp4`; press `q` in the video window to stop. Internet access is needed for setup, and Windows may ask permission to install Python. Later runs reuse the local installation and check the dependencies.

Share `Run-Windows.bat`, `proximity_alert.py`, `requirements.txt`, `video.mp4`, `coco.names`, `yolov4-tiny.cfg`, and `yolov4-tiny.weights`. You can omit `.venv`, `.venv-windows`, `.python-windows`, and `output_video.avi`. Extract the folder before running the batch file, and keep these files together. To use another video, replace `video.mp4` with your own video under the same name.

## macOS / Linux setup

From the project folder, create and activate a virtual environment and install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Open `Vehicle-Proximity-Alert.ipynb` in Jupyter or VS Code and select `.venv` as the Python kernel. Set `VIDEO_SOURCE` to a video filename or absolute path, or `0` for a webcam. Run all cells. The notebook is configured to use `video.mp4` in the project folder. Download the sample video from the repository release or provide your own. Press `q` in the video window to stop.

Alternatively, run from a terminal:

```bash
python proximity_alert.py  # uses video.mp4
python proximity_alert.py your_video.mp4 --output output_video.avi
python proximity_alert.py 0  # webcam
```

Use `--no-display` to process without a window. Output is optional. The model files are resolved relative to the project folder. The terminal bell sounds for high proximity when supported by your terminal.

## License

MIT; see LICENSE.
