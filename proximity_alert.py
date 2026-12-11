"""YOLOv4-tiny proximity alerts for a video file or webcam."""
from pathlib import Path
import argparse
import math
import sys
import time

import cv2
import numpy as np

PROJECT_DIR = Path(__file__).resolve().parent
# Approximate object widths in metres; actual sizes and viewing angles vary.
OBJECT_WIDTH_METERS = {
    'person': 0.5, 'bicycle': 0.6, 'motorbike': 0.8,
    'car': 1.8, 'bus': 2.5, 'truck': 2.5,
}
TARGETS = set(OBJECT_WIDTH_METERS)
# Assumed horizontal field of view. Replace with your camera's calibrated value.
CAMERA_HORIZONTAL_FOV_DEGREES = 60.0


def load_model():
    """Load the bundled YOLO model and its class names on the CPU."""
    weights = PROJECT_DIR / 'yolov4-tiny.weights'
    config = PROJECT_DIR / 'yolov4-tiny.cfg'
    names = PROJECT_DIR / 'coco.names'
    for path in (weights, config, names):
        if not path.is_file():
            raise FileNotFoundError(f'Model file not found: {path}')
    net = cv2.dnn.readNetFromDarknet(str(config), str(weights))
    net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
    net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
    return net, names.read_text().splitlines()


def estimate_distance_meters(label, box_width_pixels, frame_width_pixels):
    """Estimate depth using assumed object width and horizontal camera field of view.

    This is an uncalibrated approximation, especially for side-on or partially
    hidden objects. It is not a reliable measurement of stopping distance.
    """
    if box_width_pixels <= 0:
        return None
    focal_length_pixels = frame_width_pixels / (
        2 * math.tan(math.radians(CAMERA_HORIZONTAL_FOV_DEGREES) / 2)
    )
    return OBJECT_WIDTH_METERS[label] * focal_length_pixels / box_width_pixels


def process_frame(frame, net, classes):
    """Detect road users, draw proximity zones, and return the highest alert."""
    # Detect on the original image, before drawing the colored overlays.
    blob = cv2.dnn.blobFromImage(
        frame, 1 / 255.0, (416, 416), swapRB=True, crop=False
    )
    net.setInput(blob)
    outputs = net.forward(net.getUnconnectedOutLayersNames())

    # The lower trapezoid represents the closer part of the road.
    height, width = frame.shape[:2]
    top_left = (int(width * .4), int(height * .5))
    top_right = (int(width * .6), int(height * .5))
    bottom_left = (0, int(height * .98))
    bottom_right = (width - 1, int(height * .98))
    middle_left = tuple((a + b) // 2 for a, b in zip(top_left, bottom_left))
    middle_right = tuple((a + b) // 2 for a, b in zip(top_right, bottom_right))
    low = np.array([middle_left, middle_right, top_right, top_left], dtype=np.int32)
    high = np.array([bottom_left, bottom_right, middle_right, middle_left], dtype=np.int32)
    overlay = frame.copy()
    cv2.fillPoly(overlay, [low], (0, 120, 0))
    cv2.fillPoly(overlay, [high], (0, 0, 120))
    cv2.addWeighted(overlay, .25, frame, .75, 0, frame)
    cv2.polylines(frame, [low, high], True, (255, 255, 0), 2)
    boxes, confidences, class_ids = [], [], []
    # Convert YOLO detections into bounding boxes for relevant road users.
    for output in outputs:
        for detection in output:
            class_id = int(np.argmax(detection[5:]))
            confidence = float(detection[4] * detection[5 + class_id])
            if confidence <= .5 or classes[class_id] not in TARGETS:
                continue
            cx, cy, w, h = (detection[:4] * [width, height, width, height]).astype(int)
            boxes.append([int(cx - w / 2), int(cy - h / 2), int(w), int(h)])
            confidences.append(confidence)
            class_ids.append(class_id)
    level = None
    # Remove overlapping boxes that describe the same object.
    indices = cv2.dnn.NMSBoxes(boxes, confidences, .5, .4)
    for i in np.asarray(indices).flatten():
        x, y, w, h = boxes[int(i)]
        point = (int(x + w / 2), int(y + h))
        if cv2.pointPolygonTest(high, point, False) >= 0:
            object_level = 'High'
        elif cv2.pointPolygonTest(low, point, False) >= 0:
            object_level = 'Low'
        else:
            object_level = None
        if object_level == 'High' or (object_level == 'Low' and level is None):
            level = object_level
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
        label = classes[class_ids[int(i)]]
        # A box clipped by the frame does not show the object's full width.
        if x <= 0 or x + w >= width:
            caption = f'{label}: distance unavailable'
        else:
            distance = estimate_distance_meters(label, w, width)
            caption = f'{label}: ~{distance:.1f} m (est.)' if distance else label
        cv2.putText(frame, caption, (max(0, x), max(15, y - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 255, 0), 2)
    if level:
        cv2.putText(frame, f'{level} Proximity', (10, 40), cv2.FONT_HERSHEY_SIMPLEX,
                    1, (0, 0, 255) if level == 'High' else (0, 255, 0), 2)
    return frame, level


def run(source, output=None, display=True, sound=True):
    """Process a video file or webcam and optionally save the result."""
    if isinstance(source, str):
        source = Path(source).expanduser()
        if not source.is_absolute():
            source = PROJECT_DIR / source
        if not source.is_file():
            raise FileNotFoundError(f'Video not found: {source}. Set VIDEO_SOURCE to a valid file or 0 for a webcam.')
        source = str(source)
    net, classes = load_model()
    video = cv2.VideoCapture(source)
    writer = None
    last_beep = 0.0
    frames = 0
    try:
        if not video.isOpened():
            raise RuntimeError(f'Could not open video source: {source}')
        fps = video.get(cv2.CAP_PROP_FPS)
        if not np.isfinite(fps) or fps <= 0:
            fps = 30.0
        while True:
            ok, frame = video.read()
            if not ok:
                break
            frame, level = process_frame(frame, net, classes)
            frames += 1
            if frames % 500 == 0:
                print(f'Processed {frames} frames...', flush=True)
            if output:
                if writer is None:
                    output_path = Path(output).expanduser()
                    if not output_path.is_absolute():
                        output_path = PROJECT_DIR / output_path
                    writer = cv2.VideoWriter(str(output_path), cv2.VideoWriter_fourcc(*'MJPG'), fps,
                                             (frame.shape[1], frame.shape[0]))
                    if not writer.isOpened():
                        raise RuntimeError(f'Could not create output video: {output_path}')
                writer.write(frame)
            if level == 'High' and sound and time.monotonic() - last_beep >= 1:
                print('\a', end='', flush=True)
                last_beep = time.monotonic()
            if display:
                cv2.imshow('Vehicle Proximity Alert', frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
        if not frames:
            raise RuntimeError(f'No frames could be read from: {source}')
    finally:
        video.release()
        if writer is not None:
            writer.release()
        if display:
            cv2.destroyAllWindows()
    print(f'Processed {frames} frames.' + (f' Saved video to {output}.' if output else ''))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        'source', nargs='?', default='video.mp4',
        help='Video file path or webcam index (default: video.mp4)',
    )
    parser.add_argument('--output', default=None, help='Optional output AVI path')
    parser.add_argument('--no-display', action='store_true', help='Process without opening a window')
    args = parser.parse_args()
    try:
        run(int(args.source) if args.source.isdecimal() else args.source, args.output, not args.no_display)
    except (FileNotFoundError, RuntimeError, cv2.error) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        sys.exit(1)
