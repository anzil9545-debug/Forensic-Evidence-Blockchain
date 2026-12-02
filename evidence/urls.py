
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('departments/', views.departments, name='departments'),
    path('login/', views.user_login, name='login'),
    path('login/court/', views.role_login, {'role': 'court'}, name='court_login'),
    path('login/police/', views.role_login, {'role': 'police'}, name='police_login'),
    path('login/staff/', views.role_login, {'role': 'staff'}, name='staff_login'),
    path('system-admin/login/', views.admin_login, name='admin_login'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('register/court/', views.register_court, name='register_court'),
    path('register/police/', views.register_police, name='register_police'),
    path('register/staff/', views.register_staff, name='register_staff'),
    path('logout/', views.user_logout, name='logout'),
    path('ai-insights/', views.ai_insights, name='ai_insights'),

   
    path('police/dashboard/', views.police_dashboard, name='police_dashboard'),
    path('staff/dashboard/', views.staff_dashboard, name='staff_dashboard'),
    path('court/dashboard/', views.court_dashboard, name='court_dashboard'),

   
    path('police/add-crime/', views.add_crime, name='add_crime'),
    path('police/view-crimes/', views.view_crimes, name='view_crimes'),
    path('police/crime-details/<int:crime_id>/', views.crime_details, name='crime_details'),
    path('police/edit-crime/<int:crime_id>/', views.edit_crime, name='edit_crime'),
    path('police/delete-crime/<int:crime_id>/', views.delete_crime, name='delete_crime'),

    
    path('police/add-evidence/<int:crime_id>/', views.add_evidence, name='add_evidence'),
    path('blockchain/', views.blockchain_records, name='blockchain_records'),
    path('verify-blockchain/', views.verify_blockchain, name='verify_blockchain'),


    path('staff/profile/', views.staff_profile, name='staff_profile'),
    path('staff/update-assignment/<int:assignment_id>/', views.update_assignment, name='update_assignment'),
    path('staff/attendance/', views.mark_attendance, name='mark_attendance'),


    path('system-admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('system-admin/reset-passwords/', views.reset_account_passwords, name='reset_account_passwords'),
    path('system-admin/registrations/', views.manage_registrations, name='manage_registrations'),
    path('system-admin/review-registration/<int:request_id>/', views.review_registration, name='review_registration'),
    path('system-admin/staff/', views.manage_staff, name='manage_staff'),
    path('system-admin/police/', views.manage_police, name='manage_police'),
    path('system-admin/toggle-police/<int:profile_id>/', views.toggle_police, name='toggle_police'),
    path('system-admin/add-staff/', views.add_staff, name='add_staff'),
    path('system-admin/toggle-staff/<int:staff_id>/', views.toggle_staff, name='toggle_staff'),
    path('system-admin/stations/', views.manage_stations, name='manage_stations'),
    path('system-admin/add-station/', views.add_station, name='add_station'),
    path('system-admin/assign-staff/', views.assign_staff, name='assign_staff'),
    path('system-admin/court-requests/', views.manage_court_requests, name='manage_court_requests'),
    path('system-admin/update-court-request/<int:request_id>/', views.update_court_request, name='update_court_request'),


    path('court/request-evidence/', views.request_evidence, name='request_evidence'),
    path('court/approved-evidence/', views.approved_evidence, name='approved_evidence'),
    path('court/report/', views.court_report, name='court_report'),
    path('court/verify-evidence/<int:request_id>/', views.verify_court_evidence, name='verify_court_evidence'),

    path('evidence/<int:evidence_id>/file/', views.serve_evidence_file, name='serve_evidence_file'),
    path('police/evidence/', views.police_evidence_list, name='police_evidence_list'),
    path('police/assignments/', views.police_assignments, name='police_assignments'),
    path('police/report/', views.police_report, name='police_report'),
path(
    'staff/verify-evidence/<int:evidence_id>/',
    views.verify_evidence,
    name='verify_evidence'
),

path(
    'evidence/<int:evidence_id>/custody/',
    views.evidence_custody_history,
    name='evidence_custody_history'
),







]
