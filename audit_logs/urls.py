from django.urls import path
from . import views

app_name = 'audit_logs'

urlpatterns = [
    path('', views.audit_log_list, name='audit_log_list'),
    path('user/<int:user_id>/', views.audit_log_user, name='audit_log_user'),
    path('resource/<str:resource_type>/<str:resource_id>/', views.audit_log_resource, name='audit_log_resource'),
    path('failed/', views.audit_log_failed, name='audit_log_failed'),
    path('summary/', views.audit_log_summary, name='audit_log_summary'),
    path('export/', views.audit_log_export, name='audit_log_export'),
]
