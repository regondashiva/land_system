from django.urls import path
from . import views

app_name = 'mutations'

urlpatterns = [
    # Mutation request endpoints
    path('', views.MutationRequestListCreateView.as_view(), name='mutation-request-list'),
    path('<uuid:pk>/', views.MutationRequestDetailView.as_view(), name='mutation-request-detail'),
    path('<uuid:pk>/request-approval-otp/', views.request_approval_otp, name='request-approval-otp'),
    path('<uuid:pk>/approve/', views.approve_mutation, name='approve-mutation'),
    path('<uuid:pk>/reject/', views.reject_mutation, name='reject-mutation'),
    
    # Mutation document endpoints
    path('<uuid:mutation_id>/documents/', views.MutationDocumentListCreateView.as_view(), name='mutation-document-list'),
    path('documents/<uuid:pk>/', views.MutationDocumentDetailView.as_view(), name='mutation-document-detail'),
    
    # Mutation history and comments
    path('<uuid:mutation_id>/history/', views.mutation_history, name='mutation-history'),
    path('<uuid:mutation_id>/comments/', views.MutationCommentListCreateView.as_view(), name='mutation-comment-list'),
]
