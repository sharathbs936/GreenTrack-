"""Optional Plant.id health-assessment integration; never fabricates results."""

import base64
import os
from pathlib import Path

import httpx

DEFAULT_ENDPOINT = "https://api.plant.id/v3/health_assessment"

def analyze_observed_symptoms(symptoms: list[str]) -> dict | None:
    """Provide transparent, non-diagnostic guidance from a user's field checklist."""
    selected = set(symptoms)
    if not selected:
        return None
    if selected == {"no_symptoms"}:
        return {
            "possible_health_condition": "No visible symptoms reported",
            "care_recommendation": "Continue routine monitoring and record changes over time.",
            "analysis_confidence": None,
            "analysis_provider": "GreenTrack symptom checklist",
            "analysis_status": "No visible symptoms reported",
            "notification_message": None,
        }

    findings = []
    care = []
    if "wilting" in selected and "dry_soil" in selected:
        findings.append("Possible water stress")
        care.append("Check soil moisture below the surface and water slowly if the root zone is dry.")
    if "waterlogged_soil" in selected:
        findings.append("Possible drainage or excess-water stress")
        care.append("Check drainage and pause extra watering until the root zone is no longer saturated.")
    if "yellowing" in selected:
        findings.append("Leaf yellowing reported; cause uncertain")
        care.append("Check watering, drainage and recent weather; compare new and older leaves.")
    if "leaf_spots" in selected:
        findings.append("Leaf spots reported; cause uncertain")
        care.append("Photograph the affected leaves and ask a local plant-health expert before applying treatment.")
    if "pest_damage" in selected:
        findings.append("Possible pest damage")
        care.append("Inspect nearby plants and document the affected area before choosing a locally approved response.")
    if "stem_damage" in selected:
        findings.append("Stem damage reported")
        care.append("Protect the damaged area from further injury and request an expert assessment if the stem is split.")
    if "wilting" in selected and "dry_soil" not in selected and "waterlogged_soil" not in selected:
        findings.append("Wilting reported; water conditions need checking")
        care.append("Check soil moisture and drainage before changing the watering schedule.")
    if "dry_soil" in selected and "wilting" not in selected:
        findings.append("Dry soil reported")
        care.append("Check root-zone moisture and the site's watering schedule.")

    finding_text = "; ".join(dict.fromkeys(findings))
    care_text = " ".join(dict.fromkeys(care))
    return {
        "possible_health_condition": finding_text,
        "care_recommendation": care_text,
        "analysis_confidence": None,
        "analysis_provider": "GreenTrack symptom checklist",
        "analysis_status": "Field checklist — monitor and verify",
        "notification_message": (
            f"Your tree observation flagged: {finding_text}. "
            "This is a symptom-based screening, not a diagnosis. Seek local expert advice for treatment."
        ),
    }


def analyze_plant_image(image_path: Path) -> dict | None:
    """Return verified provider findings, or None when no provider is configured/available."""
    api_key = os.getenv("PLANT_IDENTIFICATION_API_KEY", "").strip()
    if not api_key:
        return None

    content_types = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
    content_type = content_types.get(image_path.suffix.lower())
    if not content_type or not image_path.is_file():
        return None

    encoded_image = base64.b64encode(image_path.read_bytes()).decode("ascii")
    payload = {
        "images": [f"data:{content_type};base64,{encoded_image}"],
        "health": "all",
        "similar_images": False,
    }
    endpoint = os.getenv("PLANT_IDENTIFICATION_API_URL", DEFAULT_ENDPOINT).strip() or DEFAULT_ENDPOINT
    try:
        response = httpx.post(
            endpoint,
            headers={"Api-Key": api_key, "Content-Type": "application/json"},
            json=payload,
            timeout=25.0,
        )
        response.raise_for_status()
        body = response.json()
    except (httpx.HTTPError, ValueError):
        # Do not log provider response bodies, API keys, or upload data.
        return None

    result = body.get("result", body) if isinstance(body, dict) else {}
    if not isinstance(result, dict):
        return None

    classification = result.get("classification") or {}
    species_suggestions = classification.get("suggestions") or []
    species = species_suggestions[0] if species_suggestions and isinstance(species_suggestions[0], dict) else {}
    identified_name = species.get("name")
    scientific_name = species.get("scientific_name") or identified_name
    common_names = species.get("details", {}).get("common_names") or []
    common_name = common_names[0] if common_names else identified_name
    species_probability = species.get("probability")

    health_result = result.get("is_healthy") or {}
    healthy = health_result.get("binary") if isinstance(health_result, dict) else None
    disease_result = result.get("disease") or {}
    disease_suggestions = disease_result.get("suggestions") or []
    possible_diseases = [item for item in disease_suggestions if isinstance(item, dict)]
    likely_disease = max(possible_diseases, key=lambda item: item.get("probability", 0), default=None)
    treatment = ""
    if likely_disease:
        details = likely_disease.get("details") or {}
        treatment = details.get("treatment") or details.get("description") or ""
        if isinstance(treatment, dict):
            treatment = treatment.get("value", "")

    if healthy is True:
        health_condition = "No disease indicators detected in this image"
        status = "Healthy (provider estimate)"
        notification = None
        confidence = health_result.get("probability", species_probability)
    elif likely_disease:
        disease_name = likely_disease.get("name", "possible health issue")
        probability = likely_disease.get("probability")
        health_condition = f"Possible {disease_name}" + (f" ({probability:.0%} confidence)" if isinstance(probability, (int, float)) else "")
        status = "Possible issue — expert review"
        confidence = probability
        care = treatment or "Isolate affected plants if practical; check moisture, drainage and nearby plants, then request local agricultural or forestry advice."
        notification = (
            f"Image-based screening flagged a possible {disease_name} for {common_name or 'your plant'}. "
            f"Suggested next step: {care} This is not a diagnosis; confirm with a local plant-health expert."
        )
    elif healthy is False:
        health_condition = "Possible stress or disease indicators; cause uncertain"
        status = "Needs attention — uncertain cause"
        confidence = health_result.get("probability", species_probability)
        notification = (
            f"Image screening found possible health stress for {common_name or 'your plant'}, but did not identify a reliable cause. "
            "Check watering, drainage and visible symptoms, and seek local expert review. This is not a confirmed diagnosis."
        )
        care = "Check soil moisture and drainage, document changes, and ask a local forestry/agricultural expert to inspect the plant."
        treatment = treatment or care
    else:
        health_condition = "Uncertain — the image did not support a reliable health assessment"
        status = "Uncertain — expert review"
        confidence = species_probability
        treatment = "Capture a clear photo of leaves, stem and whole plant in natural light, or ask a local expert to review it."
        notification = None

    return {
        "identified_common_name": common_name,
        "identified_scientific_name": scientific_name,
        "possible_health_condition": health_condition,
        "care_recommendation": treatment or "No specific care recommendation was returned. Verify with a local plant-health expert.",
        "analysis_confidence": confidence,
        "analysis_provider": "Plant.id",
        "analysis_status": status,
        "notification_message": notification,
    }
