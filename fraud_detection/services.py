"""Fraud detection services using image hashing and basic heuristics."""
import hashlib
import logging
from io import BytesIO

logger = logging.getLogger('fraud_detection')

# Optional imports - graceful fallback if not installed
try:
    import imagehash
    from PIL import Image
    IMAGEHASH_AVAILABLE = True
except ImportError:
    IMAGEHASH_AVAILABLE = False


def compute_image_hash(file_content):
    """
    Compute perceptual hash of an image for duplicate/similarity detection.
    Returns None if not available or on error.
    """
    if not IMAGEHASH_AVAILABLE:
        return None
    try:
        img = Image.open(BytesIO(file_content))
        return str(imagehash.phash(img))
    except Exception as e:
        logger.warning(f"Image hash failed: {e}")
        return None


def compute_file_hash(file_content):
    """Compute SHA-256 hash of file content."""
    return hashlib.sha256(file_content).hexdigest()


def check_duplicate_document(file_content, existing_hashes):
    """
    Check if document is duplicate by comparing SHA-256 and perceptual hash.
    existing_hashes: list of dicts with 'sha256' and optionally 'phash' keys
    """
    sha = compute_file_hash(file_content)
    for h in existing_hashes:
        if h.get('sha256') == sha:
            return True, 'exact_duplicate'
    if IMAGEHASH_AVAILABLE:
        phash = compute_image_hash(file_content)
        if phash:
            for h in existing_hashes:
                if h.get('phash'):
                    try:
                        diff = imagehash.hex_to_hash(phash) - imagehash.hex_to_hash(h['phash'])
                        if diff < 5:  # Very similar images
                            return True, 'similar_image'
                    except Exception:
                        pass
    return False, None


def analyze_document_suspicion(file_content, filename=None):
    """
    Basic fraud analysis: file type validation, size checks, hash consistency.
    Returns dict with risk_score (0-100), flags, and recommendations.
    """
    result = {'risk_score': 0, 'flags': [], 'recommendations': []}
    if not file_content:
        result['risk_score'] = 100
        result['flags'].append('empty_file')
        return result
    if len(file_content) > 10 * 1024 * 1024:  # 10MB
        result['flags'].append('large_file')
        result['risk_score'] += 10
        result['recommendations'].append('Verify file size is expected')
    if filename and not filename.lower().endswith(('.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.bmp')):
        result['flags'].append('unusual_extension')
        result['risk_score'] += 15
    if IMAGEHASH_AVAILABLE:
        try:
            img = Image.open(BytesIO(file_content))
            w, h = img.size
            if w < 100 or h < 100:
                result['flags'].append('very_small_image')
                result['risk_score'] += 20
            if w > 8000 or h > 8000:
                result['flags'].append('very_large_image')
                result['risk_score'] += 5
        except Exception:
            pass
    result['risk_score'] = min(100, result['risk_score'])
    return result
