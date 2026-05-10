# ai/service/inference.py

import os
import glob
from .model import model


def get_recycling_info(label):
    # Higher priority: Hazardous or specific non-recyclables
    hazardous_non_recyclable = {
        'battery': {'recyclable': False, 'tips': 'WARNING: Batteries are hazardous waste! Do NOT put in standard bins. Take to a specialized recycling center or drop-off point.'},
        'electronic': {'recyclable': False, 'tips': 'E-waste should be taken to a specialized recycling center. Do not put in standard bins.'},
        'hazardous': {'recyclable': False, 'tips': 'This contains hazardous material. Contact local waste management for safe disposal instructions.'},
        'organic': {'recyclable': False, 'tips': 'This is compostable! Place in an organic waste bin or home compost. Do not mix with standard recycling.'},
        'food': {'recyclable': False, 'tips': 'Food waste should be composted, not put in the recycling bin.'},
        'trash': {'recyclable': False, 'tips': 'This item belongs in the general waste (trash) bin.'},
    }

    recyclable_data = {
        'bottle': {'recyclable': True, 'tips': 'Rinse thoroughly and crush the bottle to save space. Remove the cap if required by local rules.'},
        'plastic': {'recyclable': True, 'tips': 'Check the resin code. Rinse off any food residue. Flatten containers.'},
        'paper': {'recyclable': True, 'tips': 'Keep it dry and clean. Do not recycle if it is greasy (like pizza boxes).'},
        'cardboard': {'recyclable': True, 'tips': 'Flatten boxes and remove any plastic tape or packing material.'},
        'can': {'recyclable': True, 'tips': 'Rinse out any liquids. Do not need to remove the label.'},
        'glass': {'recyclable': True, 'tips': 'Rinse and remove metal lids. Do not recycle broken glass or mirrors.'},
        'metal': {'recyclable': True, 'tips': 'Rinse off food residue. Most metal food/beverage containers are highly recyclable.'},
    }

    label_lower = label.lower()
    
    # Check non-recyclable/hazardous first for safety
    for key, data in hazardous_non_recyclable.items():
        if key in label_lower:
            return data['recyclable'], data['tips']

    # Check recyclable categories
    for key, data in recyclable_data.items():
        if key in label_lower:
            return data['recyclable'], data['tips']
            
    # Default fallback: If we don't know, don't assume Yes/No
    return None, 'We are not sure about this specific item. Please check local recycling guidelines to be safe.'

def predict_image(image_path):
   

    if not image_path or not os.path.exists(image_path):
        raise ValueError(f"Invalid image path: {image_path}")

    if os.path.getsize(image_path) == 0:
        raise ValueError("Empty image file")

    # -------------------------
    # Run YOLO
    # -------------------------
    results = model.predict(
        source=image_path,
        save=True,
        project="runs/detect",
        name="outputs",
        exist_ok=True
    )

    result = results[0]
    boxes = result.boxes

    detections = []
    if boxes is not None:
        for box in boxes:
            coords = box.xyxy[0].tolist()
            conf = float(box.conf[0])
            cls = int(box.cls[0])
            name = model.names[cls]
            
            is_rec, tip = get_recycling_info(name)
            detections.append({
                "label": name,
                "confidence": conf,
                "box": coords,
                "is_recyclable": is_rec,
                "tips": tip
            })

    waste_type = "No object detected"
    confidence = 0.0

    if len(detections) > 0:
        # Sort by confidence to get the best one
        detections.sort(key=lambda x: x["confidence"], reverse=True)
        waste_type = detections[0]["label"]
        confidence = detections[0]["confidence"]

    # -------------------------
    # Get output image file (IMPORTANT)
    # -------------------------
    save_dir = result.save_dir

    images = glob.glob(os.path.join(save_dir, "*.jpg")) + \
              glob.glob(os.path.join(save_dir, "*.png"))

    if not images:
        raise RuntimeError(f"No output image found in {save_dir}")

    output_image_path = images[0]

    # -------------------------
    # Return ONLY AI results
    # -------------------------
    return {
        "detections": detections,
        "waste_type": waste_type,
        "confidence": confidence,
        "output_image_path": output_image_path
    }