from django.urls import path
from . import views

urlpatterns = [
    path('', views.UploadView.as_view(), name='upload'),
    path('records/', views.RecordsView.as_view(), name='records'),
    path('api/records/', views.RecordsDataTablesAPIView.as_view(), name='api_records'),
]
