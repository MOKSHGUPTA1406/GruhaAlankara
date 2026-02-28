import os
from functools import lru_cache
from typing import Dict, Any
from PIL import Image, ImageStat
import torch
from transformers import pipeline

class RoomAnalyzer:
    def __init__(self):
        print("Loading Vision Transformer model for dynamic room analysis...")
        try:
            self.classifier = pipeline(task="image-classification", model="google/vit-base-patch16-224")
            self.model_loaded = True
        except Exception as e:
            print(f"Failed to load transformer model: {e}")
            self.model_loaded = False
        
    @lru_cache(maxsize=128)
    def analyze_image(self, image_path: str) -> Dict[str, Any]:
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found at path: {image_path}")
            
        try:
            with Image.open(image_path) as img:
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
                
                if self.model_loaded:
                    results = self.classifier(img)
                    top_predictions = [res['label'].split(',')[0] for res in results[:3]]
                    detected_objects = top_predictions
                    
                    if len(top_predictions) > 0:
                        detected_scene = f"A space containing {', '.join(top_predictions[:2])}"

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
            return {
                "dimensions": {"width_ft": 15.0, "length_ft": 20.0, "height_ft": 9.0, "area_sq_ft": 300.0},
                "lighting": {"quality": "moderate", "brightness_score": 128, "recommendation": "Mocked lighting logic."},
                "features": {"complexity": "mocked", "orientation": "horizontal"}
            }
