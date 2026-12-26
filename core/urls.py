from django.urls import path

from core import views

app_name = 'core'

urlpatterns = [
    path('zones/new/', views.zone_form, name='zone_create'),
    path('zones/<int:pk>/edit/', views.zone_form, name='zone_edit'),
    path('reports/<int:pk>/', views.report_detail, name='report_detail'),
]
