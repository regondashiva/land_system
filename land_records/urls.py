from django.urls import path, include
from . import views

app_name = 'land_records'

urlpatterns = [
    # Land record endpoints (specific paths before uuid paths)
    path('', views.LandRecordListCreateView.as_view(), name='land-record-list'),
    path('statistics/', views.land_record_statistics, name='land-record-statistics'),
    path('search/', views.search_land_records, name='search-land-records'),
    path('<uuid:pk>/', views.LandRecordDetailView.as_view(), name='land-record-detail'),
    path('<uuid:pk>/verify/', views.verify_land_record, name='verify-land-record'),
    
    # Land document endpoints
    path('<uuid:land_record_id>/documents/', views.LandDocumentListCreateView.as_view(), name='land-document-list'),
    path('documents/<uuid:pk>/', views.LandDocumentDetailView.as_view(), name='land-document-detail'),
]
