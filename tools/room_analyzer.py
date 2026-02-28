import os
import requests
import io
from functools import lru_cache
from typing import Dict, Any
from PIL import Image, ImageStat

class RoomAnalyzer:
    def __init__(self):
        print("Using Hugging Face Inference API for dynamic room analysis (Memory Optimized)...")
        self.api_url = "https://api-inference.huggingface.co/models/google/vit-base-patch16-224"
        self.api_token = os.environ.get('HF_TOKEN')
        
    def _query_api(self, image_bytes):
        if not self.api_token:
            return None
        
        headers = {"Authorization": f"Bearer {self.api_token}"}
        try:
            response = requests.post(self.api_url, headers=headers, data=image_bytes, timeout=10)
            return response.json()
        except Exception as e:
            print(f"API Error: {e}")
            return None

    @lru_cache(maxsize=128)
    def analyze_image(self, image_path: str) -> Dict[str, Any]:
        if not image_path.startswith('http'):
             if not os.path.exists(image_path):
                raise FileNotFoundError(f"Image not found at path: {image_path}")
        
        try:
            if image_path.startswith('http'):
                response = requests.get(image_path)
                img_data = response.content
                img = Image.open(io.BytesIO(img_data))
            else:
                with open(image_path, 'rb') as f:
                    img_data = f.read()
                img = Image.open(io.BytesIO(img_data))
                
            with img:
                width, height = img.size
                stat = ImageStat.Stat(img)
                brightness = stat.mean[0] if len(stat.mean) > 0 else 128
                
                width_ft = max(round(width / 100.0, 1), 6.5)
                length_ft = max(round(height / 100.0, 1), 6.5)
                area_sq_ft = round(width_ft * length_ft, 1)
                
                if brightness > 150:
                    quality = "bright"
                    recommendation = "Good natural lighting detected. Consider adding warm accent lamps for evening ambiance."
                elif brightness > 100:
                    quality = "moderate"
                    recommendation = "Moderate lighting. You might need some floor lamps to brighten the corners."
                else:
                    quality = "dim"
                    recommendation = "Dim lighting detected. Focus on recessed lighting and bright reflective surfaces."

                detected_objects = []
                detected_scene = "room"
                
                # Use HF API for object detection (classification)
                api_results = self._query_api(img_data)
                if api_results and isinstance(api_results, list):
                    top_predictions = [res['label'].split(',')[0] for res in api_results[:3]]
                    detected_objects = top_predictions
                    if len(top_predictions) > 0:
                        detected_scene = f"A space containing {', '.join(top_predictions[:2])}"
                else:
                    print("Falling back to generic room description (Check HF_TOKEN)")

                small_img = img.copy().convert('RGB')
                small_img.thumbnail((150, 150))
                q_img = small_img.quantize(colors=4, method=2)
                palette = q_img.getpalette()
                
                detected_colors = []
                if palette:
                    for i in range(4):
                        r, g, b = palette[i*3:i*3+3]
                        detected_colors.append(f"#{r:02x}{g:02x}{b:02x}".upper())
                else:
                    detected_colors = ["#E8E8E8", "#A4A4A4", "#cccccc", "#ffffff"]

            return {
                "dimensions": {
                    "width_ft": width_ft,
                    "length_ft": length_ft,
                    "height_ft": 9.0,
                    "area_sq_ft": area_sq_ft
                },
                "lighting": {
                    "quality": quality,
                    "brightness_score": round(brightness),
                    "recommendation": recommendation
                },
                "features": {
                    "complexity": "dynamic",
                    "orientation": "horizontal" if width > height else "vertical",
                    "primary_colors_detected": detected_colors,
                    "detected_objects": detected_objects,
                    "scene_description": detected_scene
                }
            }
        except Exception as e:
            print(f"RoomAnalyzer Error: {e}")
            return {
                "dimensions": {"width_ft": 15.0, "length_ft": 20.0, "height_ft": 9.0, "area_sq_ft": 300.0},
                "lighting": {"quality": "moderate", "brightness_score": 128, "recommendation": "Mocked lighting logic."},
                "features": {"complexity": "mocked", "orientation": "horizontal"}
            }
