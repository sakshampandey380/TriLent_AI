from pathlib import Path

from app.config import settings
from app.utils.image_processing import (
    calculate_image_features,
    detect_visible_health_flags,
    preprocess_image_tensor,
)


class ImageService:
    @staticmethod
    def resolve_path(relative_path: str) -> Path:
        return settings.static_dir / relative_path

    def get_house_image_insights(self, relative_path: str) -> dict[str, float]:
        features = calculate_image_features(self.resolve_path(relative_path))
        curb_appeal_score = min(
            1.0,
            max(
                0.0,
                (
                    (features["brightness"] * 0.18)
                    + (features["contrast"] * 0.18)
                    + (min(features["sharpness"], 1.5) / 1.5 * 0.2)
                    + (features["edge_density"] * 2.5 * 0.16)
                    + (features["symmetry"] * 0.14)
                    + (features["saturation"] * 0.14)
                ),
            ),
        )
        return {
            "brightness": features["brightness"],
            "contrast": features["contrast"],
            "sharpness": features["sharpness"],
            "edge_density": features["edge_density"],
            "curb_appeal_score": round(curb_appeal_score, 4),
        }

    def get_health_image_insights(self, relative_path: str) -> dict[str, object]:
        return detect_visible_health_flags(self.resolve_path(relative_path))

    def get_model_tensor(self, relative_path: str, size: int = 64):
        return preprocess_image_tensor(self.resolve_path(relative_path), size=size)
