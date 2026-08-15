from pathlib import Path


# Project root: M-SIM/
PROJECT_ROOT = Path(__file__).resolve().parent.parent

MODELS_DIR = PROJECT_ROOT / "models"


# Temperature display range
TEMPERATURE_MIN = -20.0
TEMPERATURE_MAX = 150.0


# Thermal colormap
COLORMAP = "inferno"


# Model definitions
MODELS = {
    "aim_9": {
        "name": "AIM-9 Missile",
        "path": MODELS_DIR / "missiles/air_to_air/aim-9_missile.glb",
        "temperature": 25.0,
        "rotation_z": 0.0,
    },

    "kh_38mt": {
        "name": "Kh-38MT Air-to-Ground Missile",
        "path": MODELS_DIR / "missiles/air_to_ground/kh-38mt_air-to-ground_missile.glb",
        "temperature": 25.0,
        "rotation_z": 0.0,
    },

    "fateh_110": {
        "name": "Fateh-110",
        "path": MODELS_DIR / "missiles/ground_to_air/missile_fateh_110/missile_fateh_110.glb",
        "temperature": 25.0,
        "rotation_z": 0.0,
    },

    "su25k": {
        "name": "Su-25K",
        "path": MODELS_DIR / "north_korea/su-25k_north_korea/su-25k_north_korea.glb",
        "temperature": 25.0,
        # Standing nose-up on load (Y-up vs Z-up mismatch) - rotation_x
        # tips it flat. If it lands upside-down, try -90.0 instead.
        "rotation_x": 90.0,
        "rotation_z": 90.0,
    },

    "su27m": {
        "name": "Sukhoi Su-27M",
        "path": MODELS_DIR / "russia/sukhoi_su-27m_ussr/sukhoi_su-27m_ussr.glb",
        "temperature": 25.0,
        # Same mismatch as su25k - see comment above.
        "rotation_x": 90.0,
        "rotation_z": 90.0,
    },

    "patriot": {
        "name": "Patriot SAM",
        "path": MODELS_DIR / "unknown/patriot_surface-to-air_missile_sam.glb",
        "temperature": 25.0,
        # Lying on its side on load (same Y-up vs Z-up mismatch as the
        # planes) - rotation_x tips it upright. If it lands upside-down
        # or on the wrong side, try -90.0 instead.
        "rotation_x": 90.0,
        "rotation_z": 0.0,
    },
}