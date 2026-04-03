from pathlib import Path

import cv2
import numpy as np
import torch


def load_image(image_path: str | Path) -> np.ndarray:
    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError(f"Unable to read image from {image_path}.")
    return image


def preprocess_image_tensor(image_path: str | Path, size: int = 64) -> torch.Tensor:
    image = load_image(image_path)
    resized = cv2.resize(image, (size, size), interpolation=cv2.INTER_AREA)
    rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
    tensor = torch.from_numpy(rgb.transpose(2, 0, 1)).float() / 255.0
    return tensor.unsqueeze(0)


def calculate_image_features(image_path: str | Path) -> dict[str, float]:
    image = load_image(image_path)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape

    brightness = float(np.mean(gray) / 255.0)
    contrast = float(np.std(gray) / 128.0)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var() / 1000.0)
    edges = cv2.Canny(gray, 75, 180)
    edge_density = float(np.count_nonzero(edges) / (h * w))

    left = gray[:, : w // 2]
    right = np.fliplr(gray[:, w - (w // 2) :])
    symmetry = 1.0 - float(np.mean(np.abs(left.astype(np.float32) - right.astype(np.float32))) / 255.0)

    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    saturation = float(np.mean(hsv[:, :, 1]) / 255.0)

    return {
        "brightness": round(brightness, 4),
        "contrast": round(contrast, 4),
        "sharpness": round(sharpness, 4),
        "edge_density": round(edge_density, 4),
        "symmetry": round(max(0.0, min(symmetry, 1.0)), 4),
        "saturation": round(saturation, 4),
    }


def detect_visible_health_flags(image_path: str | Path) -> dict[str, object]:
    image = load_image(image_path)
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB).astype(np.float32)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    red_bias = float(np.mean(rgb[:, :, 0] - (rgb[:, :, 1] * 0.6 + rgb[:, :, 2] * 0.4)) / 255.0)
    darkness = 1.0 - float(np.mean(gray) / 255.0)
    height, width = gray.shape
    left = gray[:, : width // 2]
    right = gray[:, width - (width // 2) :]
    posture_asymmetry = float(np.mean(np.abs(left.astype(np.float32) - np.fliplr(right).astype(np.float32))) / 255.0)

    flags: list[str] = []
    if red_bias > 0.08:
        flags.append("Possible visible redness or irritation detected.")
    if darkness > 0.55:
        flags.append("Image shows darker facial regions that may indicate fatigue or low lighting.")
    if posture_asymmetry > 0.18:
        flags.append("Visible asymmetry detected; posture or framing may be uneven.")
    if not flags:
        flags.append("No obvious visible concern detected from the uploaded image.")

    return {
        "flags": flags,
        "redness_score": round(max(red_bias, 0.0), 4),
        "darkness_score": round(max(darkness, 0.0), 4),
        "posture_score": round(max(posture_asymmetry, 0.0), 4),
    }
