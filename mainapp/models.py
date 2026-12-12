from django.db import models
from django.utils import timezone
from datetime import timedelta
import secrets

# Create your models here.
class Enquiry(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    contactno = models.CharField(max_length=15)
    email = models.EmailField(max_length=100)
    subject = models.CharField(max_length=200)
    messages = models.TextField()
    enqdate = models.DateTimeField(auto_now_add=True)


class SiteFeedback(models.Model):
    """General feedback left by a visitor/user from the public feedback panel
    on the home page. Shown publicly on the site and reviewed by the admin
    in the admin dashboard."""

    name = models.CharField(max_length=100)
    email = models.EmailField(max_length=100)
    usertype = models.CharField(max_length=20, default='visitor')
    rating = models.PositiveSmallIntegerField(default=5, help_text="Rating out of 5")
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} - {self.rating}/5"


class LoginInfo(models.Model):
    usertype = models.CharField(max_length=20)
    username = models.CharField(max_length=100)
    password = models.CharField(max_length=200)
    status = models.CharField(max_length=10, default='active')
    # Email is verified via OTP before the account can log in.
    is_verified = models.BooleanField(default=False)
    # Set by an admin to temporarily disable an account.
    is_blocked = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.username} - {self.usertype}"


class OTP(models.Model):
    """One-time-passcodes used for register email verification and
    login two-factor verification."""

    PURPOSE_CHOICES = (
        ('register', 'Register'),
        ('login', 'Login'),
        ('reset', 'Reset Password'),
    )

    email = models.EmailField(max_length=100)
    code = models.CharField(max_length=6)
    purpose = models.CharField(max_length=10, choices=PURPOSE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)
    attempts = models.PositiveSmallIntegerField(default=0)

    def is_expired(self):
        from django.conf import settings
        valid_minutes = getattr(settings, 'OTP_VALID_MINUTES', 10)
        return timezone.now() > self.created_at + timedelta(minutes=valid_minutes)

    def is_locked(self):
        from django.conf import settings
        max_attempts = getattr(settings, 'MAX_OTP_ATTEMPTS', 5)
        return self.attempts >= max_attempts

    def record_failed_attempt(self):
        from django.conf import settings
        max_attempts = getattr(settings, 'MAX_OTP_ATTEMPTS', 5)
        self.attempts += 1
        if self.attempts >= max_attempts:
            self.is_used = True  # lock this code out, force the user to request a new one
        self.save()

    @classmethod
    def generate(cls, email, purpose):
        """Invalidate previous unused OTPs for this email/purpose and create a new one."""
        cls.objects.filter(email=email, purpose=purpose, is_used=False).update(is_used=True)
        code = f"{secrets.randbelow(1000000):06d}"
        return cls.objects.create(email=email, code=code, purpose=purpose)

    @classmethod
    def seconds_until_resend_allowed(cls, email, purpose):
        """Returns how many seconds the user must still wait before requesting
        another OTP, or 0 if they're free to request one now."""
        from django.conf import settings
        cooldown = getattr(settings, 'OTP_RESEND_COOLDOWN_SECONDS', 30)
        last = cls.objects.filter(email=email, purpose=purpose).order_by('-created_at').first()
        if not last:
            return 0
        elapsed = (timezone.now() - last.created_at).total_seconds()
        remaining = cooldown - elapsed
        return max(0, int(remaining))

    def __str__(self):
        return f"{self.email} - {self.purpose} - {self.code}"

class UserInfo(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(max_length=100)
    contactno = models.CharField(max_length=15)
    address = models.TextField()
    picture = models.ImageField(upload_to='profiles',blank=True)
    bio = models.TextField()
    login=models.OneToOneField(LoginInfo,on_delete=models.CASCADE)
    def __str__(self):
        return f"{self.name} - {self.email}"


class Report(models.Model):
    """A misbehavior report filed by a homeowner against a contractor, or by
    a contractor against a homeowner, in connection with a project. Admin
    reviews these and can take action (e.g. block the reported user)."""

    REASON_CHOICES = [
        ('harassment', 'Harassment or abusive behavior'),
        ('fraud', 'Fraud or scam'),
        ('poor_quality', 'Poor quality / incomplete work'),
        ('non_payment', 'Non-payment or payment dispute'),
        ('unprofessional', 'Unprofessional conduct'),
        ('other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('reviewed', 'Reviewed'),
        ('action_taken', 'Action Taken'),
        ('dismissed', 'Dismissed'),
    ]

    reporter = models.ForeignKey(UserInfo, on_delete=models.CASCADE, related_name='reports_filed')
    reported_user = models.ForeignKey(UserInfo, on_delete=models.CASCADE, related_name='reports_received')
    # String reference avoids a circular import - Project lives in homeownerapp,
    # which itself imports UserInfo from this module.
    project = models.ForeignKey(
        'homeownerapp.Project', on_delete=models.SET_NULL, null=True, blank=True, related_name='reports'
    )
    reason = models.CharField(max_length=30, choices=REASON_CHOICES, default='other')
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Report by {self.reporter.name} against {self.reported_user.name} ({self.status})"
