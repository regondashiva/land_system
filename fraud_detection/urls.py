from django.urls import path
from . import views

app_name = 'fraud_detection'

urlpatterns = [
    path('analyze/', views.analyze_document, name='analyze_document'),
    path('check-duplicate/', views.check_duplicate, name='check_duplicate'),
]
