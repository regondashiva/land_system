"""Audit log API views."""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.utils import timezone
from datetime import timedelta

from authentication.permissions import IsGovtOfficialOrAdmin


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsGovtOfficialOrAdmin])
def audit_log_list(request):
    """List audit logs (admin/govt official only)."""
    try:
        from audit_logs.models import get_audit_manager
        manager = get_audit_manager()
        action = request.query_params.get('action')
        limit = min(int(request.query_params.get('limit', 100)), 500)
        logs = manager.export_logs(action=action or None)[:limit]
        return Response({'logs': logs})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsGovtOfficialOrAdmin])
def audit_log_user(request, user_id):
    """Get audit logs for a specific user."""
    try:
        from audit_logs.models import get_audit_manager
        manager = get_audit_manager()
        limit = min(int(request.query_params.get('limit', 100)), 500)
        logs = manager.get_user_logs(user_id, limit=limit)
        return Response({'logs': logs})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsGovtOfficialOrAdmin])
def audit_log_resource(request, resource_type, resource_id):
    """Get audit logs for a specific resource."""
    try:
        from audit_logs.models import get_audit_manager
        manager = get_audit_manager()
        limit = min(int(request.query_params.get('limit', 100)), 500)
        logs = manager.get_resource_logs(resource_type, resource_id, limit=limit)
        return Response({'logs': logs})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsGovtOfficialOrAdmin])
def audit_log_failed(request):
    """Get failed audit attempts."""
    try:
        from audit_logs.models import get_audit_manager
        manager = get_audit_manager()
        limit = min(int(request.query_params.get('limit', 100)), 500)
        logs = manager.get_failed_attempts(limit=limit)
        return Response({'logs': logs})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsGovtOfficialOrAdmin])
def audit_log_summary(request):
    """Get audit log summary statistics."""
    try:
        from audit_logs.models import get_audit_manager
        manager = get_audit_manager()
        summary = manager.get_audit_summary()
        return Response(summary)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdminUser])
def audit_log_export(request):
    """Export audit logs (admin only)."""
    try:
        from audit_logs.models import get_audit_manager
        manager = get_audit_manager()
        user_id = request.query_params.get('user_id')
        action = request.query_params.get('action')
        logs = manager.export_logs(user_id=int(user_id) if user_id else None, action=action or None)
        return Response({'logs': logs, 'count': len(logs)})
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
