from PIL import Image
import io

def inspect_image(file_bytes: bytes, filename: str) -> dict:
    """
    Extracts basic metadata from an image.
    Does NOT run ML prediction.
    """
    try:
        with Image.open(io.BytesIO(file_bytes)) as img:
            return {
                "filename": filename,
                "format": img.format,
                "mode": img.mode,
                "width": img.width,
                "height": img.height,
                "size_bytes": len(file_bytes)
            }
    except Exception as e:
        raise ValueError(f"Could not read image: {str(e)}")
