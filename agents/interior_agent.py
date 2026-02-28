from typing import Dict, Any
import json
import random

class InteriorDesignAgent:
    def __init__(self, room_analyzer):
        self.room_analyzer = room_analyzer
        
    def _generate_color_palette(self, style: str) -> list:
        styles = {
            "Modern Minimalist": ["#FFFFFF", "#000000", "#808080", "#F5F5F5"],
            "Scandinavian": ["#FFFFFF", "#E5E4E2", "#C2B280", "#E8ECEF"],
            "Industrial": ["#36454F", "#C0C0C0", "#B87333", "#2C3E50"],
            "Bohemian": ["#D27D2D", "#F4A460", "#2E8B57", "#800020"]
        }
        return styles.get(style, ["#FFFFFF", "#CCCCCC", "#999999", "#333333"])

    def _generate_furniture_recommendations(self, style: str, budget: float, room_type: str, area_sq_ft: float, detected_objects: list) -> list:
        items = []
        
        if room_type == "Living Room":
            pieces = [
                {"name": f"{style} Main Sofa", "category": "Seating", "price": budget * 0.40, "priority": "High"},
                {"name": "Center Coffee Table", "category": "Surface", "price": budget * 0.15, "priority": "High"}
            ]
            if area_sq_ft > 200:
                pieces.append({"name": "Accent Armchair", "category": "Seating", "price": budget * 0.15, "priority": "High"})
            pieces.append({"name": "Area Rug", "category": "Decor", "price": budget * 0.10, "priority": "Medium"})
            if budget > 2000:
                pieces.append({"name": "Floor Lamp", "category": "Lighting", "price": budget * 0.05, "priority": "Low"})
            items.extend(pieces)
        elif room_type == "Bedroom":
            pieces = [
                {"name": f"{style} Bed Frame", "category": "Furniture", "price": budget * 0.45, "priority": "High"},
                {"name": "Nightstand Set", "category": "Furniture", "price": budget * 0.15, "priority": "Medium"}
            ]
            if area_sq_ft > 150:
                pieces.append({"name": "Bedroom Dresser", "category": "Storage", "price": budget * 0.20, "priority": "High"})
            items.extend(pieces)
        else:
             pieces = [
                {"name": f"{style} Essential Furniture", "category": "Furniture", "price": budget * 0.45, "priority": "High"},
                {"name": "Matching Rug", "category": "Decor", "price": budget * 0.15, "priority": "Medium"}
            ]
             items.extend(pieces)
             
        if detected_objects and len(detected_objects) > 0:
            primary_object = detected_objects[0].title()
            custom_item = {
                "name": f"Custom {style} Organizer for {primary_object}", 
                "category": "Storage", 
                "price": budget * 0.05, 
                "priority": "Medium"
            }
            items.append(custom_item)
            
        return items

    def _generate_story(self, style: str, budget: float, items_count: int, area: float, lighting: str, scene_description: str) -> str:
        return f"A beautifully curated {area} sq ft space featuring {style} design principles. " \
               f"Our ViT AI detected this is naturally: {scene_description}. " \
               f"With {lighting} lighting, we've combined {items_count} carefully selected pieces to create a " \
               f"harmonious environment within your ${budget:,.2f} budget."

    def generate_design(self, image_path: str, style_theme: str, budget: float, room_type: str = "Living Room") -> Dict[str, Any]:
        try:
            room_data = self.room_analyzer.analyze_image(image_path)
            
            area = room_data['dimensions']['area_sq_ft']
            lighting_quality = room_data['lighting']['quality']
            scene_desc = room_data['features'].get('scene_description', 'a room')
            detected_objs = room_data['features'].get('detected_objects', [])
            
            extracted_colors = room_data['features'].get('primary_colors_detected', [])
            if extracted_colors and len(extracted_colors) == 4:
                palette = extracted_colors
            else:
                palette = self._generate_color_palette(style_theme)
                
            furniture = self._generate_furniture_recommendations(style_theme, budget, room_type, area, detected_objs)
            story = self._generate_story(style_theme, budget, len(furniture), area, lighting_quality, scene_desc)
            
            design_output = {
                "status": "success",
                "room_analysis": room_data,
                "design": {
                    "style_theme": style_theme,
                    "budget_allocated": sum(item['price'] for item in furniture),
                    "story": story,
                    "color_palette": palette,
                    "furniture_recommendations": furniture,
                    "materials": ["Glass", "Steel", "Light wood", "Matte ceramic"] if style_theme in ["Modern Minimalist", "Scandinavian"] else ["Reclaimed wood", "Iron", "Leather"]
                }
            }
            
            return design_output
            
        except Exception as e:
            print(f"Agent Execution Error: {str(e)}")
            return {
                "status": "error",
                "message": "AI Design Engine encountered an issue. Using fallback templates.",
                "design": {
                    "style_theme": style_theme,
                    "story": "We couldn't generate a custom story, but we still recommend this style.",
                    "furniture_recommendations": []
                }
            }
