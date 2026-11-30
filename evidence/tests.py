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
    Crime,
    Evidence,
    EvidenceCustody,
    PoliceStation,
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

    def test_court_can_register(self):
        response = self.client.post(reverse('register_court'), {
            'username': 'court_user',
            'password': 'secure-pass-123',
            'confirm_password': 'secure-pass-123',
        })

        self.assertRedirects(response, reverse('court_dashboard'))
        user = User.objects.get(username='court_user')
        self.assertEqual(UserProfile.objects.get(user=user).role, 'court')

    def test_police_registration_requires_station(self):
        response = self.client.post(reverse('register_police'), {
            'username': 'police_user',
            'password': 'secure-pass-123',
            'confirm_password': 'secure-pass-123',
            'police_station': '',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please select a police station')
        self.assertFalse(User.objects.filter(username='police_user').exists())

    def test_police_can_register_for_station(self):
        response = self.client.post(reverse('register_police'), {
            'username': 'police_user',
            'password': 'secure-pass-123',
            'confirm_password': 'secure-pass-123',
            'police_station': str(self.station.id),
        })

        self.assertRedirects(response, reverse('police_dashboard'))
        user = User.objects.get(username='police_user')
        profile = UserProfile.objects.get(user=user)
        self.assertEqual(profile.role, 'police')
        self.assertEqual(profile.police_station, self.station)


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
        for action in ('Open Admin</a>', 'Register Court</a>', 'Open Staff Login</a>', 'Register Police</a>'):
            with self.subTest(action=action):
                self.assertContains(response, action)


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
        self.assert_pages_load('role_admin', [
            ('admin_dashboard', []),
            ('manage_staff', []),
            ('manage_police', []),
            ('manage_stations', []),
            ('assign_staff', []),
            ('manage_court_requests', []),
            ('ai_insights', []),
        ])

    def test_anonymous_protected_pages_return_to_project_login(self):
        response = self.client.get(reverse('police_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse('login')))

    def test_superuser_login_opens_project_admin_module(self):
        response = self.client.post(reverse('login'), {
            'username': 'role_admin',
            'password': 'secure-pass-123',
        })
        self.assertRedirects(response, reverse('admin_dashboard'))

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
