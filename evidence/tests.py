import json
import hashlib
import tempfile
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .ai import LocalAIUnavailable, generate_local_text
from .models import (
    BlockchainBlock,
    CourtRequest,
    Crime,
    Evidence,
    EvidenceCustody,
    PoliceStation,
    RegistrationRequest,
    StaffAssignment,
    UserProfile,
)


class PublicRegistrationTests(TestCase):
    def setUp(self):
        self.station = PoliceStation.objects.create(
            name='Nadapuram Police Station',
            station_code='NDP001',
            address='Nadapuram',
            contact_number='1234567890'
        )

    def test_registration_forms_collect_position_address_and_optional_location(self):
        for route_name in ('register_court', 'register_police', 'register_staff'):
            with self.subTest(role=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)
                for field in (
                    'position',
                    'building',
                    'department',
                    'area',
                    'street',
                    'village',
                    'landmark',
                    'city',
                    'pincode',
                    'latitude',
                    'longitude',
                ):
                    self.assertContains(response, f'name="{field}"')
                self.assertContains(response, 'Use Current Location')
                self.assertContains(response, 'Open Maps to choose a location')
                self.assertContains(response, 'https://maps.google.com/?q=Current%20Location')

    def test_court_registration_waits_for_admin_approval_and_can_be_approved(self):
        response = self.client.post(reverse('register_court'), {
            'full_name': 'Court Example',
            'email': 'court@example.test',
            'phone': '1234567890',
            'organization': 'Example Court',
            'position': 'Court Clerk',
            'street': 'Main Street',
            'city': 'Kozhikode',
            'pincode': '673001',
            'latitude': '11.258800',
            'longitude': '75.780400',
            'username': 'court_user',
            'password': 'secure-pass-123',
            'confirm_password': 'secure-pass-123',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'waiting for administrator approval')
        self.assertContains(response, reverse('court_login'))
        user = User.objects.get(username='court_user')
        profile = UserProfile.objects.get(user=user)
        registration = RegistrationRequest.objects.get(user=user)
        self.assertEqual(profile.role, 'court')
        self.assertFalse(user.is_active)
        self.assertTrue(user.check_password('secure-pass-123'))
        self.assertEqual(registration.organization, 'Example Court')
        self.assertEqual(registration.position, 'Court Clerk')
        self.assertEqual(registration.street, 'Main Street')
        self.assertEqual(registration.city, 'Kozhikode')
        self.assertEqual(registration.pincode, '673001')
        self.assertEqual(str(registration.latitude), '11.258800')
        self.assertEqual(str(registration.longitude), '75.780400')
        self.assertEqual(registration.status, 'pending')

        login_response = self.client.post(reverse('login'), {
            'username': 'court_user',
            'password': 'secure-pass-123',
        })
        self.assertContains(login_response, 'waiting for administrator approval')

        admin = User.objects.create_superuser(
            username='registration_admin',
            password='secure-pass-123',
            email='admin@example.test',
        )
        self.client.force_login(admin)
        self.client.post(reverse('review_registration', args=[registration.id]), {
            'status': 'approved',
        })
        user.refresh_from_db()
        registration.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertEqual(registration.status, 'approved')

        self.client.logout()
        login_response = self.client.post(reverse('login'), {
            'username': 'court_user',
            'password': 'secure-pass-123',
        })
        self.assertRedirects(login_response, reverse('court_dashboard'))

    def test_police_registration_requires_station(self):
        response = self.client.post(reverse('register_police'), {
            'full_name': 'Police Example',
            'email': 'police@example.test',
            'phone': '1234567890',
            'position': 'Inspector',
            'street': 'Station Road',
            'city': 'Kozhikode',
            'pincode': '673001',
            'latitude': '11.258800',
            'longitude': '75.780400',
            'username': 'police_user',
            'password': 'secure-pass-123',
            'confirm_password': 'secure-pass-123',
            'police_station': '',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please select a police station')
        self.assertFalse(User.objects.filter(username='police_user').exists())

    def test_registration_requires_position_and_valid_location_coordinates(self):
        incomplete_response = self.client.post(reverse('register_staff'), {
            'full_name': 'Staff Example',
            'email': 'staff@example.test',
            'phone': '1234567890',
            'organization': 'Forensic Lab',
            'username': 'staff_user',
            'password': 'secure-pass-123',
            'confirm_password': 'secure-pass-123',
        })
        self.assertContains(
            incomplete_response,
            'Please fill in your name, email, phone, username, position, street, city, and pincode.',
        )
        self.assertFalse(User.objects.filter(username='staff_user').exists())

        response = self.client.post(reverse('register_staff'), {
            'full_name': 'Staff Example',
            'email': 'staff@example.test',
            'phone': '1234567890',
            'organization': 'Forensic Lab',
            'username': 'staff_user',
            'password': 'secure-pass-123',
            'confirm_password': 'secure-pass-123',
            'position': 'Evidence Technician',
            'street': 'Lab Road',
            'city': 'Kozhikode',
            'pincode': '673001',
            'latitude': '91',
            'longitude': '75.780400',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'The latitude must be between')
        self.assertFalse(User.objects.filter(username='staff_user').exists())

    def test_police_registration_waits_for_admin_approval(self):
        response = self.client.post(reverse('register_police'), {
            'full_name': 'Police Example',
            'email': 'police@example.test',
            'phone': '1234567890',
            'organization': 'Investigation Unit',
            'position': 'Inspector',
            'street': 'Station Road',
            'city': 'Kozhikode',
            'pincode': '673001',
            'latitude': '11.258800',
            'longitude': '75.780400',
            'username': 'police_user',
            'password': 'secure-pass-123',
            'confirm_password': 'secure-pass-123',
            'police_station': str(self.station.id),
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'waiting for administrator approval')
        self.assertContains(response, reverse('police_login'))
        user = User.objects.get(username='police_user')
        profile = UserProfile.objects.get(user=user)
        registration = RegistrationRequest.objects.get(user=user)
        self.assertEqual(profile.role, 'police')
        self.assertEqual(profile.police_station, self.station)
        self.assertFalse(user.is_active)
        self.assertEqual(registration.status, 'pending')

        admin = User.objects.create_superuser(
            username='police_approval_admin',
            password='secure-pass-123',
            email='admin@example.test',
        )
        self.client.force_login(admin)
        queue = self.client.get(reverse('manage_registrations'))
        self.assertContains(queue, 'Nadapuram Police Station')
        self.assertContains(queue, 'Inspector')
        self.assertContains(queue, 'Station Road')
        self.assertContains(queue, 'Open location in Maps')
        self.assertContains(
            queue,
            'https://maps.google.com/?q=11.258800,75.780400',
        )
        self.client.post(reverse('review_registration', args=[registration.id]), {
            'status': 'approved',
        })
        user.refresh_from_db()
        self.assertTrue(user.is_active)

        self.client.logout()
        login_response = self.client.post(reverse('login'), {
            'username': 'police_user',
            'password': 'secure-pass-123',
        })
        self.assertRedirects(login_response, reverse('police_dashboard'))

    def test_staff_registration_is_visible_to_admin_without_password(self):
        response = self.client.post(reverse('register_staff'), {
            'full_name': 'Staff Example',
            'email': 'staff@example.test',
            'phone': '1234567890',
            'organization': 'Forensic Lab',
            'position': 'Evidence Technician',
            'building': 'Forensic Block',
            'department': 'Evidence Unit',
            'area': 'Medical Campus',
            'street': 'Lab Road',
            'village': 'Sample Village',
            'landmark': 'Near Main Gate',
            'city': 'Kozhikode',
            'pincode': '673001',
            'username': 'staff_user',
            'password': 'secure-pass-123',
            'confirm_password': 'secure-pass-123',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse('staff_login'))

        user = User.objects.get(username='staff_user')
        registration = RegistrationRequest.objects.get(user=user)
        self.assertFalse(user.is_active)
        self.assertEqual(registration.role, 'staff')

        admin = User.objects.create_superuser(
            username='review_admin',
            password='secure-pass-123',
            email='admin@example.test',
        )
        self.client.force_login(admin)
        queue = self.client.get(reverse('manage_registrations'))
        self.assertContains(queue, 'Staff Example')
        self.assertContains(queue, 'staff@example.test')
        self.assertContains(queue, 'Forensic Lab')
        self.assertContains(queue, 'Evidence Technician')
        self.assertContains(queue, 'Forensic Block')
        self.assertContains(queue, 'Evidence Unit')
        self.assertContains(queue, 'Lab Road')
        self.assertNotContains(queue, user.password)

        self.client.post(reverse('review_registration', args=[registration.id]), {
            'status': 'approved',
        })
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.client.logout()
        login_response = self.client.post(reverse('login'), {
            'username': 'staff_user',
            'password': 'secure-pass-123',
        })
        self.assertRedirects(login_response, reverse('staff_dashboard'))

    def test_rejected_registration_cannot_log_in(self):
        self.client.post(reverse('register_court'), {
            'full_name': 'Rejected Applicant',
            'email': 'rejected@example.test',
            'phone': '1234567890',
            'organization': 'Example Court',
            'position': 'Court Clerk',
            'street': 'Main Street',
            'city': 'Kozhikode',
            'pincode': '673001',
            'username': 'rejected_court',
            'password': 'secure-pass-123',
            'confirm_password': 'secure-pass-123',
        })
        user = User.objects.get(username='rejected_court')
        registration = RegistrationRequest.objects.get(user=user)
        admin = User.objects.create_superuser(
            username='rejecting_admin',
            password='secure-pass-123',
            email='admin@example.test',
        )
        self.client.force_login(admin)
        response = self.client.post(
            reverse('review_registration', args=[registration.id]),
            {'status': 'rejected'},
        )
        self.assertRedirects(response, reverse('manage_registrations'))
        user.refresh_from_db()
        self.assertFalse(user.is_active)

        self.client.logout()
        response = self.client.post(reverse('login'), {
            'username': 'rejected_court',
            'password': 'secure-pass-123',
        })
        self.assertContains(response, 'registration was not approved')


class HomePagePresentationTests(TestCase):
    def test_removed_homepage_copy_and_all_original_module_logos(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        for removed_copy in (
            'Our system uses cryptographic hashing',
            'Manage staff, police stations and court requests.',
            'Request forensic evidence and view verified records.',
            'View allocated cases and verify collected evidence.',
            'Register crimes and submit evidence information.',
            'Local AI Insights',
            'Draft case summaries, reports and documentation checklists',
        ):
            with self.subTest(copy=removed_copy):
                self.assertNotContains(response, removed_copy)

        for logo in (
            'brand-mark.svg',
            'module-admin.svg',
            'module-court.svg',
            'module-staff.svg',
            'module-police.svg',
        ):
            with self.subTest(logo=logo):
                self.assertContains(response, logo)

    def test_homepage_removes_module_wording_and_keeps_department_links(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Module')
        self.assertNotContains(response, 'Modules')
        self.assertContains(response, 'class="hover-wave" aria-label="Choose Your Department"')
        self.assertContains(response, '<span class="wave-word">Department</span>')
        self.assertContains(response, f'href="{reverse("departments")}">User Login</a>')
        for route_name in ('court_login', 'police_login', 'staff_login'):
            with self.subTest(role_login=route_name):
                self.assertContains(response, reverse(route_name))
        self.assertContains(response, f'href="{reverse("admin_login")}">Admin Login</a>')
        self.assertContains(
            response,
            f'href="{reverse("court_login")}">Login</a>'
        )
        self.assertContains(
            response,
            f'href="{reverse("staff_login")}">Login</a>'
        )
        self.assertContains(
            response,
            f'href="{reverse("police_login")}">Login</a>'
        )
        self.assertContains(response, 'Admin Login</a>')
        self.assertNotContains(response, 'Register Court')
        self.assertNotContains(response, 'Register Police')

    def test_shared_user_login_does_not_show_registration_links(self):
        response = self.client.get(reverse('login'))
        for route_name in ('register_court', 'register_police', 'register_staff'):
            with self.subTest(route=route_name):
                self.assertNotContains(response, reverse(route_name))
        self.assertNotContains(response, 'New account?')

    def test_departments_page_contains_only_the_three_shared_user_roles(self):
        response = self.client.get(reverse('departments'))
        self.assertEqual(response.status_code, 200)
        for role, route in (
            ('Court', 'court_login'),
            ('Police', 'police_login'),
            ('Staff', 'staff_login'),
        ):
            with self.subTest(role=role):
                self.assertContains(response, reverse(route))
        self.assertNotContains(response, 'Admin Login')

    def test_login_pages_have_individual_register_and_password_help_controls(self):
        for login_route, register_route, role_label in (
            ('court_login', 'register_court', 'Court'),
            ('police_login', 'register_police', 'Police'),
            ('staff_login', 'register_staff', 'Staff'),
        ):
            with self.subTest(role=role_label):
                response = self.client.get(reverse(login_route))
                self.assertContains(response, 'New user?')
                self.assertContains(response, '>Register</a>')
                self.assertContains(response, reverse(register_route))
                self.assertContains(response, reverse('forgot_password'))
                self.assertLess(
                    response.content.index(b'register-button'),
                    response.content.index(b'Back to Home'),
                )
                self.assertNotContains(response, 'data-password-toggle')
                self.assertNotContains(response, '>Show</button>')
                other_roles = {'Court', 'Police', 'Staff'} - {role_label}
                for other_role in other_roles:
                    self.assertNotContains(response, f'Register {other_role}')

        admin_login = self.client.get(reverse('admin_login'))
        self.assertNotContains(admin_login, 'data-password-toggle')
        self.assertNotContains(admin_login, '>Show</button>')
        self.assertContains(admin_login, reverse('forgot_password'))

    def test_forgot_password_page_explains_admin_reset(self):
        response = self.client.get(reverse('forgot_password'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Reset User Password')
        self.assertContains(response, reverse('admin_login'))

    def test_registration_pages_do_not_show_back_to_login_links(self):
        for route_name in ('register_court', 'register_police', 'register_staff'):
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, '>Show</button>')
                self.assertNotContains(response, 'data-password-toggle')
                self.assertNotContains(response, 'Back to Login')
                self.assertNotContains(response, f'href="{reverse("login")}"')


class EvidenceWorkflowTests(TestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        media_settings = override_settings(MEDIA_ROOT=self.media_dir.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)

        self.station = PoliceStation.objects.create(
            name='Evidence Test Station',
            station_code='TEST001',
            address='Test address',
            contact_number='1234567890'
        )
        self.police = User.objects.create_user(
            username='evidence_police',
            password='secure-pass-123'
        )
        UserProfile.objects.create(
            user=self.police,
            role='police',
            police_station=self.station
        )
        self.crime = Crime.objects.create(
            crime_number='TEST-CRIME-001',
            title='Evidence upload test',
            description='Test case',
            location='Test location',
            police_station=self.station,
            created_by=self.police
        )

    def test_police_can_upload_evidence_and_create_chain_records(self):
        self.client.force_login(self.police)
        url = reverse('add_evidence', args=[self.crime.id])

        self.assertEqual(self.client.get(url).status_code, 200)

        content = b'Forensic test evidence'
        response = self.client.post(url, {
            'evidence_name': 'Test file',
            'description': 'Uploaded during automated test',
            'file': SimpleUploadedFile('evidence.txt', content),
        })

        evidence = Evidence.objects.get(evidence_name='Test file')
        block = BlockchainBlock.objects.get(evidence=evidence)
        self.assertRedirects(
            response,
            reverse('crime_details', args=[self.crime.id])
        )
        self.assertEqual(evidence.sha256_hash, hashlib.sha256(content).hexdigest())
        self.assertEqual(block.data_hash, evidence.sha256_hash)
        self.assertTrue(block.block_hash)
        self.assertTrue(EvidenceCustody.objects.filter(
            evidence=evidence,
            handled_by=self.police,
            action='collected'
        ).exists())

    def test_assigned_staff_can_collect_and_verify_evidence(self):
        staff_user = User.objects.create_user(
            username='evidence_staff',
            password='secure-pass-123'
        )
        UserProfile.objects.create(user=staff_user, role='staff')
        StaffAssignment.objects.create(
            staff=staff_user,
            crime=self.crime,
            assigned_by=self.police,
            task_description='Collect and verify evidence'
        )
        self.client.force_login(staff_user)
        response = self.client.post(
            reverse('add_evidence', args=[self.crime.id]),
            {
                'evidence_name': 'Staff collected file',
                'description': 'Collected by assigned staff',
                'file': SimpleUploadedFile('staff-evidence.txt', b'staff evidence'),
            }
        )

        evidence = Evidence.objects.get(evidence_name='Staff collected file')
        self.assertRedirects(response, reverse('staff_dashboard'))
        response = self.client.post(
            reverse('verify_evidence', args=[evidence.id]),
            {'status': 'verified', 'notes': 'Hash and file reviewed.'}
        )
        evidence.refresh_from_db()
        self.assertRedirects(response, reverse('staff_dashboard'))
        self.assertEqual(evidence.status, 'verified')
        self.assertTrue(EvidenceCustody.objects.filter(
            evidence=evidence,
            handled_by=staff_user,
            action='verified'
        ).exists())

    def test_media_download_requires_authorized_user(self):
        self.client.force_login(self.police)
        self.client.post(
            reverse('add_evidence', args=[self.crime.id]),
            {
                'evidence_name': 'Private file',
                'description': 'Private test evidence',
                'file': SimpleUploadedFile('private.txt', b'private evidence'),
            }
        )
        evidence = Evidence.objects.get(evidence_name='Private file')

        self.client.logout()
        response = self.client.get(f'/media/{evidence.file.name}')
        self.assertEqual(response.status_code, 302)

        other_station = PoliceStation.objects.create(
            name='Other Station',
            station_code='TEST002',
            address='Other address',
            contact_number='1234567891'
        )
        other_police = User.objects.create_user(
            username='other_police',
            password='secure-pass-123'
        )
        UserProfile.objects.create(
            user=other_police,
            role='police',
            police_station=other_station
        )
        self.client.force_login(other_police)
        response = self.client.get(
            reverse('serve_evidence_file', args=[evidence.id])
        )
        self.assertEqual(response.status_code, 404)


class RolePageTests(TestCase):
    def setUp(self):
        self.station = PoliceStation.objects.create(
            name='Role Test Station',
            station_code='ROLE001',
            address='Role test address',
            contact_number='1234567890'
        )
        self.admin = User.objects.create_superuser(
            username='role_admin',
            password='secure-pass-123',
            email='admin@example.test'
        )
        self.police = User.objects.create_user(
            username='role_police',
            password='secure-pass-123'
        )
        UserProfile.objects.create(
            user=self.police,
            role='police',
            police_station=self.station
        )
        self.staff = User.objects.create_user(
            username='role_staff',
            password='secure-pass-123'
        )
        UserProfile.objects.create(user=self.staff, role='staff')
        self.court = User.objects.create_user(
            username='role_court',
            password='secure-pass-123'
        )
        UserProfile.objects.create(user=self.court, role='court')
        self.crime = Crime.objects.create(
            crime_number='ROLE-CRIME-001',
            title='Role page test',
            description='Test case',
            location='Test location',
            police_station=self.station,
            created_by=self.police
        )
        StaffAssignment.objects.create(
            staff=self.staff,
            crime=self.crime,
            assigned_by=self.admin,
            task_description='Review the case'
        )
        self.evidence = Evidence.objects.create(
            crime=self.crime,
            evidence_name='Role test evidence',
            description='Evidence for role page test',
            collected_by=self.police
        )

    def assert_pages_load(self, username, route_names):
        user = User.objects.get(username=username)
        self.client.force_login(user)
        for route_name, args in route_names:
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name, args=args))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, '/static/css/style.css')

    def test_role_dashboards_and_pages_load(self):
        self.assert_pages_load('role_police', [
            ('police_dashboard', []),
            ('add_crime', []),
            ('view_crimes', []),
            ('crime_details', [self.crime.id]),
            ('edit_crime', [self.crime.id]),
            ('police_evidence_list', []),
            ('police_assignments', []),
            ('police_report', []),
            ('add_evidence', [self.crime.id]),
            ('blockchain_records', []),
            ('verify_blockchain', []),
            ('ai_insights', []),
        ])
        self.assert_pages_load('role_staff', [
            ('staff_dashboard', []),
            ('staff_profile', []),
            ('mark_attendance', []),
            ('verify_evidence', [self.evidence.id]),
            ('evidence_custody_history', [self.evidence.id]),
            ('ai_insights', []),
        ])
        self.assert_pages_load('role_court', [
            ('court_dashboard', []),
            ('request_evidence', []),
            ('approved_evidence', []),
            ('court_report', []),
            ('ai_insights', []),
        ])
        self.client.force_login(self.court)
        court_dashboard = self.client.get(reverse('court_dashboard'))
        for route_name, label in (
            ('request_evidence', 'Request Evidence'),
            ('approved_evidence', 'Approved Evidence'),
            ('court_report', 'Print Report'),
            ('ai_insights', 'AI Case Insights'),
            ('logout', 'Logout'),
        ):
            with self.subTest(court_action=label):
                self.assertContains(
                    court_dashboard,
                    f'class="btn" href="{reverse(route_name)}">{label}</a>'
                )
        self.assertNotContains(court_dashboard, ' | ')
        self.assert_pages_load('role_admin', [
            ('admin_dashboard', []),
            ('manage_registrations', []),
            ('manage_staff', []),
            ('manage_police', []),
            ('manage_stations', []),
            ('assign_staff', []),
            ('manage_court_requests', []),
            ('ai_insights', []),
        ])
        self.assertContains(
            self.client.get(reverse('manage_staff')),
            'role_staff'
        )
        self.assertContains(
            self.client.get(reverse('manage_police')),
            'role_police'
        )

    def test_anonymous_protected_pages_return_to_project_login(self):
        response = self.client.get(reverse('police_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse('login')))

    def test_each_role_login_shows_only_its_registration_link(self):
        routes = (
            ('court', 'court_login', 'register_court', 'role_court', 'court_dashboard'),
            ('police', 'police_login', 'register_police', 'role_police', 'police_dashboard'),
            ('staff', 'staff_login', 'register_staff', 'role_staff', 'staff_dashboard'),
        )
        registration_routes = ('register_court', 'register_police', 'register_staff')

        for role, login_route, registration_route, username, dashboard_route in routes:
            with self.subTest(role=role):
                page = self.client.get(reverse(login_route))
                self.assertEqual(page.status_code, 200)
                self.assertContains(page, reverse(registration_route))
                for other_registration in set(registration_routes) - {registration_route}:
                    self.assertNotContains(page, reverse(other_registration))

                response = self.client.post(reverse(login_route), {
                    'username': username,
                    'password': 'secure-pass-123',
                })
                self.assertRedirects(response, reverse(dashboard_route))
                self.client.logout()

        wrong_role_response = self.client.post(reverse('court_login'), {
            'username': 'role_police',
            'password': 'secure-pass-123',
        })
        self.assertEqual(wrong_role_response.status_code, 200)
        self.assertContains(wrong_role_response, 'Invalid court username or password')

    def test_superuser_must_use_the_separate_admin_login(self):
        response = self.client.post(reverse('login'), {
            'username': 'role_admin',
            'password': 'secure-pass-123',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Administrators must use the separate Admin Login page')
        self.assertRedirects(
            self.client.get(reverse('admin_dashboard')),
            f"{reverse('admin_login')}?next={reverse('admin_dashboard')}"
        )

    def test_admin_has_separate_password_login_and_only_admins_can_use_it(self):
        dashboard = self.client.get(reverse('admin_dashboard'))
        self.assertRedirects(
            dashboard,
            f"{reverse('admin_login')}?next={reverse('admin_dashboard')}"
        )

        page = self.client.get(reverse('admin_login'))
        self.assertContains(page, 'Administrator username')
        self.assertContains(page, 'type="password"')

        response = self.client.post(reverse('admin_login'), {
            'username': 'role_court',
            'password': 'secure-pass-123',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid administrator username or password')

        response = self.client.post(reverse('admin_login'), {
            'username': 'role_admin',
            'password': 'secure-pass-123',
        })
        self.assertRedirects(response, reverse('admin_dashboard'))
        dashboard = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(dashboard.status_code, 200)
        self.assertContains(dashboard, 'class="action-grid admin-actions"')
        self.assertLess(
            dashboard.content.index(b'Manage Staff'),
            dashboard.content.index(b'Register'),
        )

    def test_admin_can_reset_active_user_password(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse('reset_account_passwords'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '>Show</button>')
        self.assertNotContains(response, 'data-password-toggle')

        response = self.client.post(reverse('reset_account_passwords'), {
            'profile': self.court.userprofile.id,
            'password': 'new-temporary-123',
            'confirm_password': 'does-not-match',
        })
        self.assertContains(response, 'The passwords do not match')
        self.court.refresh_from_db()
        self.assertTrue(self.court.check_password('secure-pass-123'))

        response = self.client.post(reverse('reset_account_passwords'), {
            'profile': self.court.userprofile.id,
            'password': 'new-temporary-123',
            'confirm_password': 'new-temporary-123',
        })
        self.assertRedirects(response, reverse('reset_account_passwords'))
        self.assertNotIn('new-temporary-123'.encode(), response.content)
        self.court.refresh_from_db()
        self.assertTrue(self.court.check_password('new-temporary-123'))

        self.client.logout()
        response = self.client.post(reverse('court_login'), {
            'username': 'role_court',
            'password': 'new-temporary-123',
        })
        self.assertRedirects(response, reverse('court_dashboard'))

    def test_court_can_login_request_evidence_and_view_admin_approval(self):
        response = self.client.post(reverse('login'), {
            'username': 'role_court',
            'password': 'secure-pass-123',
        })
        self.assertRedirects(response, reverse('court_dashboard'))

        response = self.client.post(reverse('request_evidence'), {
            'evidence': self.evidence.id,
            'purpose': 'Review evidence for the court case.',
        })
        self.assertRedirects(response, reverse('court_dashboard'))
        court_request = CourtRequest.objects.get(requested_by=self.court)

        self.client.logout()
        response = self.client.post(reverse('admin_login'), {
            'username': 'role_admin',
            'password': 'secure-pass-123',
        })
        self.assertRedirects(response, reverse('admin_dashboard'))
        response = self.client.post(
            reverse('update_court_request', args=[court_request.id]),
            {'status': 'approved'},
        )
        self.assertRedirects(response, reverse('manage_court_requests'))
        court_request.refresh_from_db()
        self.assertEqual(court_request.status, 'approved')

        self.client.logout()
        self.client.post(reverse('login'), {
            'username': 'role_court',
            'password': 'secure-pass-123',
        })
        dashboard = self.client.get(reverse('court_dashboard'))
        self.assertContains(dashboard, 'Approved')

    def test_django_admin_screen_keeps_admin_features_and_loads_theme(self):
        self.client.force_login(self.admin)
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '/static/css/admin.css')
        self.assertContains(response, 'Evidence')


class LocalAIInsightsTests(TestCase):
    def setUp(self):
        self.station = PoliceStation.objects.create(
            name='AI Test Station',
            station_code='AI001',
            address='AI test address',
            contact_number='1234567890'
        )
        self.police = User.objects.create_user(
            username='ai_police',
            password='secure-pass-123'
        )
        UserProfile.objects.create(
            user=self.police,
            role='police',
            police_station=self.station
        )
        self.crime = Crime.objects.create(
            crime_number='AI-CASE-001',
            title='AI summary test',
            description='Known test details only.',
            location='Local test location',
            police_station=self.station,
            created_by=self.police
        )

    def test_ai_page_is_available_with_safe_local_processing_notice(self):
        self.client.force_login(self.police)
        response = self.client.get(reverse('ai_insights'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Local-only processing')
        self.assertContains(response, self.crime.crime_number)
        self.assertContains(response, 'llama3.2')
        self.assertContains(response, 'Evidence files are not sent')

    @patch('evidence.ai.urlopen')
    def test_ai_draft_uses_only_local_service_and_case_metadata(self, mock_urlopen):
        fake_response = mock_urlopen.return_value.__enter__.return_value
        fake_response.read.return_value = json.dumps({
            'response': 'Draft based only on the supplied test records.'
        }).encode('utf-8')
        self.client.force_login(self.police)

        response = self.client.post(reverse('ai_insights'), {
            'case_id': str(self.crime.id),
            'task': 'case_summary',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Draft based only on the supplied test records.')
        request = mock_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, 'http://127.0.0.1:11434/api/generate')
        request_body = json.loads(request.data)
        self.assertEqual(request_body['model'], 'llama3.2')
        self.assertIn(self.crime.crime_number, request_body['prompt'])
        self.assertIn('Do not decide guilt', request_body['prompt'])

    @patch('evidence.ai.urlopen')
    def test_external_ai_endpoint_is_rejected_without_network_access(self, mock_urlopen):
        with self.settings(OLLAMA_BASE_URL='https://ai.example.invalid'):
            with self.assertRaises(LocalAIUnavailable):
                generate_local_text('local-only test')
        mock_urlopen.assert_not_called()

    def test_court_ai_page_only_lists_cases_with_approved_requests(self):
        court = User.objects.create_user(
            username='ai_court',
            password='secure-pass-123'
        )
        UserProfile.objects.create(user=court, role='court')
        self.client.force_login(court)

        response = self.client.get(reverse('ai_insights'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No cases available')
        self.assertNotContains(response, self.crime.crime_number)
