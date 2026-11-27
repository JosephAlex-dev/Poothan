import os
import io
import torch
import torchvision.transforms as transforms
from torchvision import models
from PIL import Image

class FreshnessPredictor:
    def __init__(self, model_path, device=None):
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Checkpoint not found: {model_path}")

        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        # Print hardware verification
        print(f"FreshnessPredictor device selected: {self.device}")
        if self.device.type == 'cuda':
            print(f"GPU: {torch.cuda.get_device_name(0)}")

        # Safely load weights & extract metadata
        try:
            checkpoint = torch.load(model_path, map_location=self.device, weights_only=False)
            if isinstance(checkpoint, dict) and 'classes' in checkpoint:
                self.classes = checkpoint['classes']
                state_dict = checkpoint.get('model_state', checkpoint.get('model_state_dict', checkpoint))
            elif isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
                self.classes = ["Fresh", "Semi-fresh", "Rotten"]
                state_dict = checkpoint['model_state_dict']
            else:
                self.classes = ["Fresh", "Semi-fresh", "Rotten"]
                state_dict = checkpoint
        except Exception as e:
            raise RuntimeError(f"Failed to load checkpoint securely. Error: {e}")

        self.class_map = {i: cls for i, cls in enumerate(self.classes)}

        # Reconstruct MobileNetV3-Large architecture matching number of classes
        self.model = models.mobilenet_v3_large(weights=None)
        in_features = self.model.classifier[3].in_features
        self.model.classifier[3] = torch.nn.Linear(in_features, len(self.classes))
        self.model.load_state_dict(state_dict)

        self.model.to(self.device)
        self.model.eval()

        # Visual Explainability (Grad-CAM)
        from app.ml.gradcam import GradCAMExplainer
        self.gradcam_explainer = GradCAMExplainer(self.model, self.model.features[-1], self.device)

        # Deterministic preprocessing & TTA pipelines
        self.norm = transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])

        self.tf_std = transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            self.norm
        ])

        self.tf_macro = transforms.Compose([
            transforms.Resize(288),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            self.norm
        ])

        self.tf_wide = transforms.Compose([
            transforms.Resize(224),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            self.norm
        ])

    def predict(self, image_input, bbox=None):
        if isinstance(image_input, str) and not os.path.exists(image_input):
            raise FileNotFoundError(f"Image not found: {image_input}")

        try:
            if hasattr(image_input, 'seek'):
                image_input.seek(0)

            # First open and verify integrity
            with Image.open(image_input) as img:
                img.verify()

            if hasattr(image_input, 'seek'):
                image_input.seek(0)

            # Reopen to actually load pixel data and convert to RGB
            with Image.open(image_input) as img:
                image = img.convert("RGB")
        except Exception as e:
            raise ValueError(f"Invalid, unsupported, or corrupted image format: {e}")

        # Fast-Path Single View First
        std_tensor = self.tf_std(image).unsqueeze(0).to(self.device)
        with torch.no_grad():
            fast_out = self.model(std_tensor)
            fast_probs = torch.nn.functional.softmax(fast_out, dim=1)[0]
            confidence, pred_idx = torch.max(fast_probs, dim=0)

        # If confidence is > 88%, proceed with fast result; otherwise run multi-scale TTA
        if confidence.item() >= 0.88:
            ensemble_probs = fast_probs
        else:
            views = [
                std_tensor[0],
                self.tf_std(image.transpose(Image.FLIP_LEFT_RIGHT)).to(self.device),
                self.tf_macro(image).to(self.device),
                self.tf_wide(image).to(self.device)
            ]
            batch = torch.stack(views)
            with torch.no_grad():
                outputs = self.model(batch)
                probs = torch.nn.functional.softmax(outputs, dim=1)
                weights = torch.tensor([1.2, 1.0, 1.3, 0.9], device=self.device).unsqueeze(1)
                ensemble_probs = (probs * weights).sum(dim=0) / weights.sum()
                confidence, pred_idx = torch.max(ensemble_probs, dim=0)

        pred_class = self.class_map[pred_idx.item()]
        probs_dict = {self.classes[i]: ensemble_probs[i].item() for i in range(len(self.classes))}

        # Generate Advanced Grad-CAM++ with LayerCAM & Saliency Masking
        heatmap_url, gradcam_meta = "", {}
        try:
            std_tensor = self.tf_std(image).unsqueeze(0)
            heatmap_url, gradcam_meta = self.gradcam_explainer.generate_heatmap_overlay(
                input_tensor=std_tensor,
                original_pil_image=image,
                prediction_class=pred_class,
                class_names=self.classes,
                bbox=bbox
            )
        except Exception as e:
            heatmap_url, gradcam_meta = "", {"error": str(e)}

        return {
            "prediction": pred_class,
            "confidence": confidence.item(),
            "probabilities": probs_dict,
            "heatmap_url": heatmap_url,
            "gradcam_meta": gradcam_meta,
            "device_used": str(self.device),
            "gpu_name": torch.cuda.get_device_name(0) if self.device.type == 'cuda' else None
        }
