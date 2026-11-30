
from django.contrib import admin
from .models import (
    PoliceStation,
    UserProfile,
    Crime,
    Evidence,
    CourtRequest,
    BlockchainBlock,
    Attendance,
    StaffAssignment,
    EvidenceCustody,
)

@admin.register(PoliceStation)
class PoliceStationAdmin(admin.ModelAdmin):
    list_display = ('name', 'station_code', 'contact_number')


@admin.register(Crime)
class CrimeAdmin(admin.ModelAdmin):
    list_display = ('crime_number', 'title', 'police_station', 'reported_at')


@admin.register(Evidence)
class EvidenceAdmin(admin.ModelAdmin):
    list_display = ('evidence_name', 'crime', 'collected_by', 'status', 'collected_at')
    list_filter = ('status', 'collected_at')
    search_fields = ('evidence_name', 'crime__crime_number', 'sha256_hash')


@admin.register(CourtRequest)
class CourtRequestAdmin(admin.ModelAdmin):
    list_display = ('crime', 'requested_by', 'status', 'requested_at')


admin.site.register(UserProfile)
admin.site.register(BlockchainBlock)
admin.site.register(StaffAssignment)
admin.site.register(EvidenceCustody)


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('staff', 'date', 'check_in')
    list_filter = ('date',)
