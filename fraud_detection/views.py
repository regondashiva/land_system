"""Fraud detection API views."""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.http import JsonResponse

from .services import analyze_document_suspicion, check_duplicate_document, compute_image_hash, compute_file_hash


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def analyze_document(request):
    """
    Analyze uploaded document for fraud indicators.
    Expects multipart/form-data with 'document' file.
    """
    document = request.FILES.get('document')
    if not document:
        return Response({'error': 'No document provided'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        content = document.read()
        result = analyze_document_suspicion(content, filename=document.name)
        result['sha256'] = compute_file_hash(content)
        result['phash'] = compute_image_hash(content)
        return Response(result)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def check_duplicate(request):
    """
    Check if document is duplicate of existing documents.
    Expects multipart/form-data with 'document' file and optional 'existing_hashes' JSON.
    """
    document = request.FILES.get('document')
    if not document:
        return Response({'error': 'No document provided'}, status=status.HTTP_400_BAD_REQUEST)
    existing = request.data.get('existing_hashes', [])
    if isinstance(existing, str):
        import json
        try:
            existing = json.loads(existing)
        except Exception:
            existing = []
    try:
        content = document.read()
        is_dup, reason = check_duplicate_document(content, existing)
        return Response({
            'is_duplicate': is_dup,
            'duplicate_reason': reason,
            'sha256': compute_file_hash(content),
            'phash': compute_image_hash(content)
        })
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
