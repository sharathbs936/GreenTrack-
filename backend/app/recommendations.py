import math

# Transparent starter heuristic. Verify species and spacing with local forestry experts.
SPECIES = {
    "sandy": ["Neem (Azadirachta indica)", "Babul (Vachellia nilotica)", "Tamarind (Tamarindus indica)", "Pongamia (Millettia pinnata)", "Palmyra palm (Borassus flabellifer)", "Indian jujube (Ziziphus mauritiana)"],
    "clay": ["Arjuna (Terminalia arjuna)", "Jamun (Syzygium cumini)", "Banyan (Ficus benghalensis)", "Kadamba (Neolamarckia cadamba)", "Indian gooseberry (Phyllanthus emblica)", "Bael (Aegle marmelos)"],
    "loamy": ["Neem (Azadirachta indica)", "Jamun (Syzygium cumini)", "Indian gooseberry (Phyllanthus emblica)", "Mango (Mangifera indica)", "Karanja (Millettia pinnata)", "Indian rosewood (Dalbergia latifolia)"],
    "red": ["Tamarind (Tamarindus indica)", "Neem (Azadirachta indica)", "Pongamia (Millettia pinnata)", "Sandalwood (Santalum album)", "Indian kino (Pterocarpus marsupium)", "Indian gooseberry (Phyllanthus emblica)"],
    "black": ["Neem (Azadirachta indica)", "Jamun (Syzygium cumini)", "Arjuna (Terminalia arjuna)", "Bael (Aegle marmelos)", "Karanj (Millettia pinnata)", "Banyan (Ficus benghalensis)"],
}

def build_plan(area_hectares: float, soil: str, water: str, preferred: str):
    spacing = 5.0 if preferred.lower() in {"agroforestry", "fruit trees"} else 4.0
    area_m2 = area_hectares * 10_000
    count = max(1, int(area_m2 / (spacing * spacing) * 0.70))
    rows = max(1, int(math.sqrt(count * 0.70)))
    columns = max(1, math.ceil(count / rows))
    normalized_soil = soil.lower()
    key = next((name for name in SPECIES if name in normalized_soil), "loamy")
    water_note = "Plan regular watering during dry periods and establish rainwater capture." if water.lower() not in {"high", "reliable", "abundant"} else "Use deep watering during establishment; monitor soil moisture."
    return {"species": SPECIES[key], "sapling_count": count, "spacing_meters": spacing,
            "water_recommendation": water_note, "layout_rows": rows, "layout_columns": columns,
            "recommendations": "Estimate uses planted area × 70% utilization ÷ spacing². Confirm species, spacing and local suitability with a forestry or agricultural expert."}
