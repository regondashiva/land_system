"""OCR digitization services using Tesseract."""
import logging
from io import BytesIO

logger = logging.getLogger('documents')

try:
    import pytesseract
    from PIL import Image
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    pytesseract = None


def extract_text_from_image(file_content, lang='eng'):
    """
    Extract text from image using Tesseract OCR.
    Returns dict with 'text', 'confidence' (avg), 'raw_data' (optional).
    """
    if not TESSERACT_AVAILABLE:
        return {'text': '', 'confidence': 0, 'error': 'pytesseract or PIL not installed'}
    try:
        img = Image.open(BytesIO(file_content))
        # Convert to RGB if necessary
        if img.mode not in ('RGB', 'L'):
            img = img.convert('RGB')
        text = pytesseract.image_to_string(img, lang=lang)
        data = pytesseract.image_to_data(img, lang=lang, output_type=pytesseract.Output.DICT)
        confidences = [int(c) for c in data.get('conf', []) if c != '-1']
        avg_conf = sum(confidences) / len(confidences) if confidences else 0
        return {
            'text': text.strip(),
            'confidence': round(avg_conf, 2),
            'word_count': len([w for w in text.split() if w])
        }
    except Exception as e:
        logger.warning(f"OCR failed: {e}")
        return {'text': '', 'confidence': 0, 'error': str(e)}


def extract_text_from_pdf(file_content, lang='eng'):
    """
    Extract text from PDF (first page as image if pdf2image available).
    Falls back to empty if pdf2image not installed.
    """
    try:
        from pdf2image import convert_from_bytes
        images = convert_from_bytes(file_content, first_page=1, last_page=1)
        if images:
            buf = BytesIO()
            images[0].save(buf, format='PNG')
            return extract_text_from_image(buf.getvalue(), lang=lang)
    except ImportError:
        return {'text': '', 'confidence': 0, 'error': 'pdf2image not installed'}
    except Exception as e:
        return {'text': '', 'confidence': 0, 'error': str(e)}
    return {'text': '', 'confidence': 0}


def digitize_document(file_content, filename=None, lang='eng'):
    """
    Digitize document: extract text via OCR based on file type.
    """
    if not file_content:
        return {'text': '', 'confidence': 0, 'error': 'empty_file'}
    ext = (filename or '').lower().split('.')[-1] if filename else ''
    if ext == 'pdf':
        return extract_text_from_pdf(file_content, lang=lang)
    return extract_text_from_image(file_content, lang=lang)
