"""
Gemini AI Multimodal Service for POOTHAN.

Authenticates exclusively via backend-confined credentials (Gemi_.txt or env)
and sends the API key strictly via the `x-goog-api-key` HTTP header (never in URLs).
Includes automatic fallback across supported Gemini models and graceful degradation
to POOTHAN's local PyTorch + Neuro-Symbolic pipeline if the API is unreachable.
"""
from __future__ import annotations

import base64
import io
import json
import logging
import re
from typing import Any, Dict, List, Optional

import httpx
from PIL import Image

from app.config import settings
from app.services.gemini_credentials import GeminiCredentials, load_gemini_credentials
from app.utils.logging import redact_secrets

logger = logging.getLogger("poothan_backend.gemini_service")

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_FALLBACK_MODELS = [
    "gemini-3.5-flash",
    "gemini-3.8-flash",
    "gemini-flash-latest",
    "gemini-3.5-flash-lite",
]


def _normalize_model_id(model_name: str) -> str:
    m = (model_name or "").strip()
    if m.startswith("models/"):
        m = m[len("models/"):]
    return m


def _extract_json_block(text: str) -> Optional[Dict[str, Any]]:
    if not text:
        return None
    cleaned = text.strip()
    # Strip markdown fences if present
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_match = re.search(r"(\{.*\})", cleaned, re.DOTALL)
        if brace_match:
            cleaned = brace_match.group(1)
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def _prepare_vision_jpeg(image_bytes: bytes, max_dim: int = 1024) -> str:
    """Resize/re-encode image safely in memory to compact JPEG base64 for Gemini Vision."""
    with Image.open(io.BytesIO(image_bytes)) as img:
        rgb = img.convert("RGB")
        w, h = rgb.size
        if max(w, h) > max_dim:
            scale = max_dim / float(max(w, h))
            rgb = rgb.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=85)
        return base64.b64encode(buf.getvalue()).decode("ascii")


class GeminiService:
    def __init__(self) -> None:
        self._creds: Optional[GeminiCredentials] = None
        self.last_used_model: Optional[str] = None
        self.last_error: Optional[str] = None

    def get_credentials(self, refresh: bool = False) -> GeminiCredentials:
        if self._creds is None or refresh:
            self._creds = load_gemini_credentials()
        return self._creds

    def is_available(self) -> bool:
        if not settings.gemini_enabled:
            return False
        return self.get_credentials().is_configured

    def get_model_chain(self) -> List[str]:
        candidates = [_normalize_model_id(settings.gemini_primary_model)] + DEFAULT_FALLBACK_MODELS
        seen = set()
        chain: List[str] = []
        for m in candidates:
            if m and m not in seen:
                seen.add(m)
                chain.append(m)
        return chain

    def safe_status(self) -> Dict[str, Any]:
        creds = self.get_credentials()
        meta = creds.safe_metadata()
        meta.update({
            "enabled": settings.gemini_enabled,
            "primary_model": _normalize_model_id(settings.gemini_primary_model),
            "fallback_models": self.get_model_chain(),
            "last_used_model": self.last_used_model,
            "last_error": redact_secrets(self.last_error) if self.last_error else None,
        })
        return meta

    def _generate_content(
        self,
        parts: List[Dict[str, Any]],
        system_instruction: Optional[str] = None,
        json_mode: bool = True,
        temperature: float = 0.2,
    ) -> Optional[Dict[str, Any]]:
        """
        Execute Gemini generateContent with strict header-based auth and model fallback.
        Returns dict with {'text': str, 'model': str} or None on failure.
        """
        if not self.is_available():
            return None

        creds = self.get_credentials()
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": creds.api_key,
        }
        payload: Dict[str, Any] = {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "temperature": temperature,
                **({"responseMimeType": "application/json"} if json_mode else {}),
            },
        }
        if system_instruction:
            payload["systemInstruction"] = {"parts": [{"text": system_instruction}]}

        timeout = max(5.0, float(settings.gemini_timeout_seconds or 25.0))
        for model_id in self.get_model_chain():
            url = f"{GEMINI_API_BASE}/models/{model_id}:generateContent"
            try:
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, headers=headers, json=payload)

                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates") or []
                    if candidates:
                        resp_parts = candidates[0].get("content", {}).get("parts", [])
                        text = "".join(p.get("text", "") for p in resp_parts if isinstance(p, dict))
                        if text:
                            self.last_used_model = model_id
                            self.last_error = None
                            return {"text": text, "model": model_id}

                # Retry next fallback on transient overload / rate limit / unavailable model
                if resp.status_code in {404, 429, 500, 502, 503, 504}:
                    self.last_error = f"HTTP {resp.status_code} on {model_id}"
                    logger.warning("Gemini model %s returned %s; trying fallback.", model_id, resp.status_code)
                    continue

                # Non-retryable client error (e.g., 400/401/403)
                self.last_error = redact_secrets(f"HTTP {resp.status_code} on {model_id}")
                logger.warning("Gemini call rejected (%s) on %s.", resp.status_code, model_id)
                return None

            except Exception as exc:
                self.last_error = redact_secrets(f"{type(exc).__name__}: {exc}")
                logger.warning("Gemini request error on %s: %s", model_id, self.last_error)
                continue

        return None

    def analyze_produce_image(
        self,
        image_bytes: bytes,
        local_food_type: str,
        local_food_confidence: float,
        local_freshness_label: str,
        local_freshness_confidence: float,
        supported_classes: Optional[List[str]] = None,
        telemetry: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Perform multimodal agricultural produce verification and freshness reasoning
        using Gemini Vision alongside POOTHAN's local PyTorch + rule-engine outputs.
        """
        if not self.is_available():
            return None

        try:
            b64_jpeg = _prepare_vision_jpeg(image_bytes)
        except Exception as exc:
            logger.warning("Failed to encode image for Gemini Vision: %s", redact_secrets(str(exc)))
            return None

        creds = self.get_credentials()
        class_list_str = ", ".join(supported_classes or [])
        telemetry_str = json.dumps(telemetry or {}, ensure_ascii=False)

        system_prompt = (
            f"You are the {creds.name} Post-Harvest Food Science & Computer Vision Expert "
            f"(Project {creds.project_number}). "
            "Analyze agricultural produce images objectively. Never confuse natural banana sugar spots, "
            "mango lenticels, or almond/raisin natural textures with rot. Never confuse potato sprouts, "
            "black scurf (Rhizoctonia solani), or chlorophyll greening with harmless ripening spots—flag solanine risk. "
            "If an image is non-food, blank, synthetic solid color, or a human portrait, set is_food=false. "
            "Return strictly valid JSON."
        )

        user_prompt = (
            "Inspect this produce image and cross-check POOTHAN's local neural network outputs.\n"
            f"Local Food Detector: {local_food_type} (confidence {local_food_confidence:.2f})\n"
            f"Local Freshness / Condition: {local_freshness_label} (confidence {local_freshness_confidence:.2f})\n"
            f"Supported 20 Produce Classes: {class_list_str}\n"
            f"Environmental Telemetry: {telemetry_str}\n\n"
            "Respond with a single JSON object containing exact keys:\n"
            "{\n"
            '  "is_food": true/false,\n'
            '  "food_type": "string",\n'
            '  "freshness_stage": "fresh|semi-fresh|deteriorating|spoiled|unknown",\n'
            '  "freshness_score": 0.0-1.0,\n'
            '  "estimated_min_days": integer,\n'
            '  "estimated_max_days": integer,\n'
            '  "color_condition": "short phrase",\n'
            '  "texture_condition": "short phrase",\n'
            '  "surface_condition": "short phrase",\n'
            '  "overall_visual_note": "1 sentence",\n'
            '  "summary_explanation": "1-2 concise sentences",\n'
            '  "detailed_explanation": "2-3 scientific sentences",\n'
            '  "why_this_result": ["point 1", "point 2", "point 3"],\n'
            '  "recommendation": "practical food safety and storage advice",\n'
            '  "confidence": 0.0-1.0\n'
            "}"
        )

        parts = [
            {"text": user_prompt},
            {"inline_data": {"mime_type": "image/jpeg", "data": b64_jpeg}},
        ]

        res = self._generate_content(parts, system_instruction=system_prompt, json_mode=True, temperature=0.15)
        if not res:
            return None

        parsed = _extract_json_block(res["text"])
        if not parsed:
            return None

        parsed["_gemini_model"] = res["model"]
        return parsed

    def analyze_telemetry(
        self,
        data_meta: Dict[str, Any],
        extracted_metrics: Dict[str, Any],
        arrhenius_summary: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """
        Analyze environmental storage sensor logs (CSV/XLSX/MAT) with Gemini AI
        paired with POOTHAN's Arrhenius kinetic model.
        """
        if not self.is_available():
            return None

        system_prompt = (
            "You are POOTHAN's Post-Harvest Cold-Chain & Food Kinetics Scientist. "
            "Analyze environmental storage telemetry (temperature, humidity, storage duration) "
            "and Arrhenius kinetics. Return strictly valid JSON."
        )
        prompt = (
            f"File Metadata: {json.dumps(data_meta, default=str)}\n"
            f"Extracted Sensor Readings: {json.dumps(extracted_metrics, default=str)}\n"
            f"Arrhenius Kinetics: {json.dumps(arrhenius_summary, default=str)}\n\n"
            "Return JSON with keys:\n"
            "{\n"
            '  "freshness_stage": "fresh|semi-fresh|deteriorating|spoiled|unknown",\n'
            '  "freshness_score": 0.0-1.0,\n'
            '  "summary_explanation": "1-2 sentences",\n'
            '  "detailed_explanation": "2-3 sentences",\n'
            '  "why_this_result": ["reason 1", "reason 2"],\n'
            '  "recommendation": "storage and cold-chain advice",\n'
            '  "confidence": 0.0-1.0\n'
            "}"
        )

        res = self._generate_content([{"text": prompt}], system_instruction=system_prompt, json_mode=True, temperature=0.2)
        if not res:
            return None

        parsed = _extract_json_block(res["text"])
        if parsed:
            parsed["_gemini_model"] = res["model"]
        return parsed

    def answer_food_question(
        self,
        analysis_summary: Dict[str, Any],
        question: str,
    ) -> Optional[Dict[str, Any]]:
        """
        Provide grounded post-harvest, storage, or food-safety consultation for a completed scan.
        """
        if not self.is_available():
            return None

        system_prompt = (
            "You are POOTHAN AI Assistant, an agricultural freshness and food-safety expert. "
            "Answer only based on food science and the provided inspection summary. Be concise and safety-first."
        )
        prompt = (
            f"Inspection Context: {json.dumps(analysis_summary, ensure_ascii=False)}\n\n"
            f"User Question: {question.strip()[:500]}"
        )
        res = self._generate_content([{"text": prompt}], system_instruction=system_prompt, json_mode=False, temperature=0.3)
        if not res:
            return None
        return {"answer": res["text"].strip(), "model": res["model"]}


gemini_service = GeminiService()
