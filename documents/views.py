"""Document upload and OCR API views."""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .services import digitize_document


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def upload_document(request):
    """
    Upload document and optionally run OCR.
    Expects multipart/form-data with 'document' file.
    Optional: run_ocr=true to extract text.
    """
    document = request.FILES.get('document')
    if not document:
        return Response({'error': 'No document provided'}, status=status.HTTP_400_BAD_REQUEST)
    run_ocr = request.data.get('run_ocr', 'false').lower() == 'true'
    try:
        content = document.read()
        result = {
            'filename': document.name,
            'size': len(content),
        }
        if run_ocr:
            ocr_result = digitize_document(content, filename=document.name)
            result['ocr'] = ocr_result
        return Response(result)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def ocr_extract(request):
    """
    Extract text from uploaded image/PDF via OCR.
    Expects multipart/form-data with 'document' file.
    """
    document = request.FILES.get('document')
    if not document:
        return Response({'error': 'No document provided'}, status=status.HTTP_400_BAD_REQUEST)
    lang = request.data.get('lang', 'eng')
    try:
        content = document.read()
        result = digitize_document(content, filename=document.name, lang=lang)
        return Response(result)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
