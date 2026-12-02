
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


# 1. Police Station
class PoliceStation(models.Model):
    name = models.CharField(max_length=150)
    station_code = models.CharField(max_length=30, unique=True)
    address = models.TextField()
    contact_number = models.CharField(max_length=15)

    def __str__(self):
        return self.name


# 2. User Profile
class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('police', 'Police'),
        ('staff', 'Staff'),
        ('court', 'Court'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    phone = models.CharField(max_length=15, blank=True)
    police_station = models.ForeignKey(
        PoliceStation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    def __str__(self):
        return self.user.username


class RegistrationRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='registration_request'
    )
    role = models.CharField(max_length=20, choices=UserProfile.ROLE_CHOICES)
    organization = models.CharField(max_length=150, blank=True)
    position = models.CharField(max_length=150, blank=True)
    building = models.CharField(max_length=150, blank=True)
    department = models.CharField(max_length=150, blank=True)
    area = models.CharField(max_length=150, blank=True)
    street = models.CharField(max_length=150, blank=True)
    village = models.CharField(max_length=150, blank=True)
    landmark = models.CharField(max_length=200, blank=True)
    city = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=20, blank=True)
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    longitude = models.DecimalField(
        max_digits=10,
        decimal_places=6,
        null=True,
        blank=True,
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_registration_requests'
    )

    class Meta:
        ordering = ('-submitted_at',)

    def __str__(self):
        return f'{self.user.username} ({self.role}) - {self.status}'


# 3. Crime Details
class Crime(models.Model):
    crime_number = models.CharField(max_length=50, unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=200)
    police_station = models.ForeignKey(
        PoliceStation,
        on_delete=models.CASCADE
    )
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    reported_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.crime_number


# 4. Forensic Evidence
class Evidence(models.Model):
    STATUS_CHOICES = [
        ('collected', 'Collected'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    ]

    crime = models.ForeignKey(
        Crime,
        on_delete=models.CASCADE,
        related_name='evidence'
    )
    evidence_name = models.CharField(max_length=200)
    description = models.TextField()
    file = models.FileField(
        upload_to='evidence_files/',
        blank=True,
        null=True
    )
    collected_by = models.ForeignKey(User, on_delete=models.CASCADE)
    collected_at = models.DateTimeField(auto_now_add=True)
    sha256_hash = models.CharField(max_length=64, blank=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='collected'
    )

    def __str__(self):
        return self.evidence_name


# 5. Court Request
class CourtRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    crime = models.ForeignKey(Crime, on_delete=models.CASCADE)
    evidence = models.ForeignKey(Evidence, on_delete=models.CASCADE)
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE)
    purpose = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    requested_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Court Request - {self.crime.crime_number}"


# 6. Blockchain Records
class BlockchainBlock(models.Model):
    evidence = models.OneToOneField(
        Evidence,
        on_delete=models.CASCADE
    )
    block_index = models.PositiveIntegerField()
    previous_hash = models.CharField(max_length=64)
    data_hash = models.CharField(max_length=64)
    block_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Block {self.block_index}"


# 7. Staff Attendance
class Attendance(models.Model):
    staff = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField(default=timezone.localdate)
    check_in = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['staff', 'date'],
                name='unique_staff_attendance_per_day'
            )
        ]

    def __str__(self):
        return f"{self.staff.username} - {self.date}"
    
# 8. Staff Assignment
class StaffAssignment(models.Model):
    STATUS_CHOICES = [
        ('assigned', 'Assigned'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
    ]

    staff = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='staff_assignments'
    )

    crime = models.ForeignKey(
        Crime,
        on_delete=models.CASCADE,
        related_name='staff_assignments'
    )

    assigned_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='created_assignments'
    )

    task_description = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='assigned'
    )

    assigned_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.staff.username} - {self.crime.crime_number}"

class EvidenceCustody(models.Model):
    ACTION_CHOICES = [
        ('collected', 'Evidence Collected'),
        ('verified', 'Evidence Verified'),
        ('rejected', 'Evidence Rejected'),
    ]

    evidence = models.ForeignKey(
        Evidence,
        on_delete=models.CASCADE,
        related_name='custody_records'
    )

    handled_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES
    )

    notes = models.TextField(blank=True)

    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.evidence.evidence_name} - {self.action}"