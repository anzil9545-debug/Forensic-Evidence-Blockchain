import secrets

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from evidence.models import (
    Crime,
    PoliceStation,
    StaffAssignment,
    UserProfile,
)


class Command(BaseCommand):
    help = 'Create local demo accounts and one assigned demonstration case.'

    @transaction.atomic
    def handle(self, *args, **options):
        station, _ = PoliceStation.objects.get_or_create(
            station_code='DEMO-FORENSIC',
            defaults={
                'name': 'Forensic Demonstration Station',
                'address': 'Local demonstration data',
                'contact_number': '0000000000',
            }
        )

        accounts = (
            ('demo_admin_2026', 'admin'),
            ('demo_police_2026', 'police'),
            ('demo_staff_2026', 'staff'),
            ('demo_court_2026', 'court'),
        )
        created_users = {}

        for username, role in accounts:
            existing = User.objects.filter(username=username).first()
            if existing:
                created_users[role] = existing
                self.stdout.write(
                    self.style.WARNING(
                        f'{username} already exists; left unchanged.'
                    )
                )
                continue

            password = secrets.token_urlsafe(18)
            user = User.objects.create_user(
                username=username,
                password=password,
                is_staff=(role == 'admin'),
                is_superuser=(role == 'admin'),
            )
            UserProfile.objects.create(
                user=user,
                role=role,
                police_station=station if role == 'police' else None,
            )
            created_users[role] = user
            self.stdout.write(f'{role.title()} username: {username}')
            self.stdout.write(f'{role.title()} password: {password}')

        police = created_users.get('police')
        staff = created_users.get('staff')
        admin = created_users.get('admin')
        if police and staff and admin:
            crime, _ = Crime.objects.get_or_create(
                crime_number='DEMO-CASE-2026-001',
                defaults={
                    'title': 'Demonstration evidence case',
                    'description': 'Sample case for testing the local workflow.',
                    'location': 'Demonstration Station',
                    'police_station': station,
                    'created_by': police,
                }
            )
            StaffAssignment.objects.get_or_create(
                staff=staff,
                crime=crime,
                defaults={
                    'assigned_by': admin,
                    'task_description': (
                        'Collect, upload, and verify demonstration evidence.'
                    ),
                }
            )

        self.stdout.write(self.style.SUCCESS(
            'Demo setup complete. Save newly generated credentials securely.'
        ))
