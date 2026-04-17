"""
Solar Lead Scout — Geocoder Service
Converts a zip code to (latitude, longitude) using pgeocode (no API key required).
"""
import pgeocode


def zip_to_coords(zip_code: str) -> tuple[float, float] | None:
    """
    Convert a US zip code to (latitude, longitude).
    Returns None if the zip code is invalid.
    """
    nomi = pgeocode.Nominatim("us")
    result = nomi.query_postal_code(zip_code)

    if result is None or str(result.get("latitude", "")) == "nan":
        return None

    return float(result["latitude"]), float(result["longitude"])


if __name__ == "__main__":
    coords = zip_to_coords("10001")
    print(f"NYC (10001) → {coords}")
