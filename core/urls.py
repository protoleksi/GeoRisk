from django.urls import path

from core import views

app_name = 'core'

urlpatterns = [
    path('', views.zone_list, name='zone_list'),
    path('zones/new/', views.zone_form, name='zone_create'),
    path('zones/<int:pk>/edit/', views.zone_form, name='zone_edit'),
    path('zones/<int:pk>/reports/', views.zone_reports, name='zone_reports'),
    path(
        'zones/<int:pk>/recalculate/',
        views.zone_recalculate,
        name='zone_recalculate',
    ),
    path('reports/<int:pk>/', views.report_detail, name='report_detail'),
]
