import os
import json
import torch
import numpy as np
from PIL import Image
import torchvision.transforms as transforms
from torchvision.models import efficientnet_b0
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional

class ProduceMetricLearner:
    """
    Open-Set Metric Learning Engine for POOTHAN.
    Projects produce images into a 1280-dimensional hypersphere embedding space.
    Allows dynamic registration and recognition of new food items (e.g., Avocado, Kiwi, Dragonfruit)
    via Cosine Distance without retraining the neural network.
    """

    def __init__(self, device=None):
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        base_dir = Path(__file__).resolve().parent.parent.parent
        self.model_path = base_dir / "models" / "food_detector_v2.pth"
        self.registry_path = base_dir / "models" / "produce_registry.json"

        self._model = None
        self.norm = transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        self.transform = transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            self.norm
        ])

        # Load or initialize prototype registry
        self.registry: Dict[str, Any] = {}
        self.load_registry()

    @property
    def model(self):
        """Lazy loader for backbone model to keep memory footprint low."""
        if self._model is None:
            self._model = efficientnet_b0(weights=None)
            if self.model_path.exists():
                ckpt = torch.load(self.model_path, map_location=self.device)
                categories = ckpt.get("classes", [])
                num_ftrs = self._model.classifier[1].in_features
                self._model.classifier[1] = torch.nn.Linear(num_ftrs, len(categories))
                state = ckpt.get("model_state", ckpt)
                self._model.load_state_dict(state)
            self._model.to(self.device)
            self._model.eval()
        return self._model

    def load_registry(self):
        if self.registry_path.exists():
            try:
                with open(self.registry_path, "r") as f:
                    self.registry = json.load(f)
            except Exception as e:
                print(f"[MetricLearner] Warning: Could not read registry: {e}")
                self.registry = {}

    def save_registry(self):
        try:
            with open(self.registry_path, "w") as f:
                json.dump(self.registry, f, indent=2)
        except Exception as e:
            raise RuntimeError(f"Failed to persist produce registry: {e}")

    def extract_embedding(self, pil_image: Image.Image) -> np.ndarray:
        """
        Extracts an L2-normalized 1280-dimensional feature embedding vector.
        """
        rgb_img = pil_image.convert("RGB")
        tensor = self.transform(rgb_img).unsqueeze(0).to(self.device)

        with torch.no_grad():
            features = self.model.features(tensor)
            pooled = self.model.avgpool(features)
            flattened = torch.flatten(pooled, 1)
            normalized = flattened / flattened.norm(dim=1, keepdim=True)

        return normalized[0].cpu().numpy()

    def match(self, pil_image: Image.Image) -> Dict[str, Any]:
        """
        Compares the input image against all enrolled prototypes using Cosine Similarity.
        """
        if not self.registry:
            self.load_registry()
            if not self.registry:
                return {"matched_food": None, "similarity": 0.0, "is_custom": False, "candidates": []}

        target_emb = self.extract_embedding(pil_image)
        similarities = []

        for name, data in self.registry.items():
            centroid = np.array(data["centroid"])
            # Cosine similarity between unit vectors is their dot product
            sim = float(np.dot(target_emb, centroid))
            similarities.append({
                "food_type": name,
                "similarity": round(sim, 4),
                "is_custom": data.get("is_custom", False)
            })

        similarities.sort(key=lambda x: x["similarity"], reverse=True)
        top_match = similarities[0]

        return {
            "matched_food": top_match["food_type"],
            "similarity": top_match["similarity"],
            "is_custom": top_match["is_custom"],
            "candidates": similarities[:4]
        }

    def register_custom_produce(self, name: str, pil_images: List[Image.Image]) -> Dict[str, Any]:
        """
        Enrolls a new produce category on the fly without retraining weights.
        Averages embeddings across reference samples to form the new class centroid.
        """
        if not pil_images:
            raise ValueError("At least one reference image is required to register a new produce category.")

        embeddings = [self.extract_embedding(img) for img in pil_images]
        mean_centroid = np.mean(embeddings, axis=0)
        norm_centroid = mean_centroid / np.linalg.norm(mean_centroid)

        from app.utils.path_security import sanitize_category_name
        clean_name = sanitize_category_name(name).title()
        self.registry[clean_name] = {
            "is_custom": True,
            "sample_count": len(pil_images),
            "centroid": norm_centroid.tolist()
        }
        self.save_registry()

        return {
            "status": "success",
            "registered_food": clean_name,
            "sample_count": len(pil_images),
            "total_registered_categories": len(self.registry)
        }

    def list_categories(self) -> List[Dict[str, Any]]:
        self.load_registry()
        return [
            {
                "food_type": name,
                "is_custom": data.get("is_custom", False),
                "sample_count": data.get("sample_count", 1)
            }
            for name, data in self.registry.items()
        ]

metric_learner = ProduceMetricLearner()
