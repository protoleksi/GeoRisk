from django.contrib import admin

from .models import Earthquake, ReportEvent, RiskReport, WatchZone


@admin.register(WatchZone)
class WatchZoneAdmin(admin.ModelAdmin):
    list_display = ('name', 'latitude', 'longitude', 'radius_km', 'created_at')
    search_fields = ('name',)


@admin.register(Earthquake)
class EarthquakeAdmin(admin.ModelAdmin):
    list_display = ('external_id', 'source', 'magnitude', 'place', 'occurred_at')
    search_fields = ('external_id', 'place')


@admin.register(RiskReport)
class RiskReportAdmin(admin.ModelAdmin):
    list_display = ('zone', 'created_at', 'risk_index', 'risk_level', 'events_count')
    search_fields = ('zone__name', 'risk_level')


@admin.register(ReportEvent)
class ReportEventAdmin(admin.ModelAdmin):
    list_display = ('report', 'earthquake', 'distance_km', 'weight')
    search_fields = ('report__zone__name', 'earthquake__external_id', 'earthquake__place')
