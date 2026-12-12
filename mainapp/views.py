from django.shortcuts import render, redirect
from django.urls import reverse
from . models import *
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import BadHeaderError, send_mail 
from django.conf import settings
from django.contrib import messages
from smtplib import SMTPException


import requests
from django.utils import timezone


# Create your views here.
def _landing_stats():
    """Numbers shown on the home page hero/stats sections, computed live
    from the database instead of being hardcoded in the template."""
    current_year = timezone.now().year
    years_experience = max(current_year - getattr(settings, 'SBH_FOUNDED_YEAR', current_year), 1)

    try:
        from homeownerapp.models import Project
        total_projects = Project.objects.all().count()
        completed_projects = Project.objects.filter(status="completed").count()
        delayed_projects = Project.objects.filter(status="delayed").count()
    except Exception:
        total_projects = completed_projects = delayed_projects = 0

    team_members = UserInfo.objects.filter(login__usertype="contractor").count()

    feedbacks = SiteFeedback.objects.all()
    if feedbacks.exists():
        avg_rating = sum(f.rating for f in feedbacks) / feedbacks.count()
        client_satisfaction = round((avg_rating / 5) * 100)
    else:
        client_satisfaction = 98

    relevant_for_ontime = completed_projects + delayed_projects
    if relevant_for_ontime:
        on_time_percent = round((completed_projects / relevant_for_ontime) * 100)
    else:
        on_time_percent = 98

    return {
        'years_experience': years_experience,
        'total_projects': total_projects,
        'completed_projects': completed_projects,
        'team_members': team_members,
        'client_satisfaction': client_satisfaction,
        'on_time_percent': on_time_percent,
    }


def index(request):
    context = _landing_stats()
    context['feedback_list'] = SiteFeedback.objects.all()[:6]
    return render(request, 'index.html', context)
 
def about(request):
    return render(request, 'about.html', _landing_stats())
def project(request):
    return render(request, 'project.html', _landing_stats())

def service(request):
    return render(request, 'service.html')

def fotos(request):
    return render(request, 'fotos.html')

def detail(request):
    return render(request,'detail.html')

def detail2(request):
    return render(request,'detail2.html')

def detail3(request):
    return render(request,'detail3.html')

def detail4(request):
    return render(request,'detail4.html')

def detail5(request):
    return render(request,'detail5.html')

def detail6(request):
    return render(request,'detail6.html')

def green(request):
    return render(request, 'green.html')


def contact(request):
    if request.method == 'POST' :
        name = request.POST.get('name')
        contactno = request.POST.get('contactno')
        email = request.POST.get('email')
        subject = request.POST.get('subject')
        message = request.POST.get('messages')
        enq = Enquiry(name = name, contactno = contactno, email = email, subject = subject, messages = message) 
        enq.save()
        url = "http://sms.bulkssms.com/submitsms.jsp"
        params = {
            "user": "BRIJESH",
            "key": "066c862acdXX",
            "mobile": f"{contactno}",
            "message": "Thanks for enquiry we will contact you soon.\n\n-SMART BUILD HUB(SBH)",
            "senderid": "UPDSMS",
            "accusage": "1",
            "entityid": "1201159543060917386",
            "tempid": "1207169476099469445"
        }
        try:
            requests.get(url, params=params, timeout=5)
        except requests.RequestException:
            # Don't let a failed SMS provider break the enquiry submission.
            pass

        # Notify the admin team by email about who submitted the enquiry,
        # and send the enquirer a confirmation email of their own.
        try:
            _send_enquiry_admin_email(enq)
        except (BadHeaderError, SMTPException, OSError):
            pass
        try:
            _send_enquiry_confirmation_email(enq)
        except (BadHeaderError, SMTPException, OSError):
            pass

        messages.success(request,"Your enquiry has been submitted successfully")
        return redirect('contact')
    return render(request, 'contact.html')


def _send_enquiry_admin_email(enq):
    """Emails the admin team with the full details of who just submitted an
    enquiry, so it doesn't only sit in the database waiting to be checked."""
    subject = f"New Enquiry Submitted - {enq.subject}"
    body = (
        f"A new enquiry has been submitted on BuildSphere.\n\n"
        f"Name: {enq.name}\n"
        f"Contact No: {enq.contactno}\n"
        f"Email: {enq.email}\n"
        f"Subject: {enq.subject}\n"
        f"Message: {enq.messages}\n"
        f"Submitted on: {enq.enqdate.strftime('%d %b %Y, %I:%M %p')}\n\n"
        f"Please log in to the admin dashboard to view or respond to this enquiry."
    )
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [settings.ADMIN_NOTIFY_EMAIL], fail_silently=False)


def _send_enquiry_confirmation_email(enq):
    """Thanks the person who submitted the enquiry and lets them know it was
    received."""
    subject = "We've received your enquiry - BuildSphere"
    body = (
        f"Hi {enq.name},\n\n"
        f"Thank you for reaching out to BuildSphere! We've received your enquiry regarding "
        f"\"{enq.subject}\" and our team will get back to you shortly.\n\n"
        f"Here's a copy of what you sent us:\n\"{enq.messages}\"\n\n"
        f"If this wasn't you, please ignore this email.\n\n"
        f"- Team BuildSphere"
    )
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [enq.email], fail_silently=False)


def submit_feedback(request):
    """Handles feedback submitted from the public feedback panel on the home
    page. Saves the feedback, sends the submitter a thank-you email, and
    shows it in the admin dashboard along with the submitter's details."""
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        rating = request.POST.get('rating', '5')
        message = request.POST.get('message', '').strip()

        # Work out what kind of user is leaving feedback (if logged in) so
        # the admin can see the full user detail alongside the feedback.
        if 'homeownerid' in request.session:
            usertype = 'homeowner'
        elif 'contractorid' in request.session:
            usertype = 'contractor'
        elif 'adminid' in request.session:
            usertype = 'admin'
        else:
            usertype = 'visitor'

        if not name or not email or not message:
            messages.error(request, "Please fill in your name, email, and feedback message.")
            return redirect('index')

        try:
            rating = int(rating)
        except (TypeError, ValueError):
            rating = 5
        rating = min(max(rating, 1), 5)

        fb = SiteFeedback(name=name, email=email, usertype=usertype, rating=rating, message=message)
        fb.save()

        try:
            _send_feedback_thankyou_email(fb)
        except (BadHeaderError, SMTPException, OSError):
            pass

        messages.success(request, "Thank you for your feedback! We really appreciate it.")
        return redirect(f"{reverse('index')}#feedback")
    return redirect('index')


def _send_feedback_thankyou_email(fb):
    subject = "Thank you for your feedback - BuildSphere"
    body = (
        f"Hi {fb.name},\n\n"
        f"Thank you for taking the time to share your feedback with BuildSphere! "
        f"We truly value your {fb.rating}/5 rating and your comments:\n\n"
        f"\"{fb.message}\"\n\n"
        f"Your input helps us keep improving our platform and service for everyone.\n\n"
        f"- Team BuildSphere"
    )
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [fb.email], fail_silently=False)

def devolop(request):
    return render(request, 'devolop.html')


# ---------------------------------------------------------------------------
# OTP helpers
# ---------------------------------------------------------------------------

def _send_otp_email(email, otp_code, purpose):
    if purpose == 'register':
        subject = "Verify your email - BuildSphere"
        body = (
            f"Welcome to BuildSphere!\n\n"
            f"Your email verification code is: {otp_code}\n"
            f"This code expires in {getattr(settings, 'OTP_VALID_MINUTES', 10)} minutes.\n\n"
            f"If you did not create an account, you can ignore this email."
        )
    elif purpose == 'reset':
        subject = "Reset your password - BuildSphere"
        body = (
            f"We received a request to reset your BuildSphere password.\n\n"
            f"Your password reset code is: {otp_code}\n"
            f"This code expires in {getattr(settings, 'OTP_VALID_MINUTES', 10)} minutes.\n\n"
            f"If you did not request a password reset, you can safely ignore this email."
        )
    else:
        subject = "Your login verification code - BuildSphere"
        body = (
            f"Your one-time login code is: {otp_code}\n"
            f"This code expires in {getattr(settings, 'OTP_VALID_MINUTES', 10)} minutes.\n\n"
            f"If you did not attempt to log in, please secure your account immediately."
        )
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=False)


def _send_welcome_email(name, email):
    subject = "Welcome to BuildSphere!"
    body = (
        f"Hi {name},\n\n"
        f"Thank you for registering with BuildSphere! Your account has been created successfully "
        f"with the username: {email}\n\n"
        f"Please use the password you chose during registration to log in. "
        f"If you ever forget it, you can reset it anytime using the 'Forgot Password' option on the login page.\n\n"
        f"Thank you for choosing BuildSphere!"
    )
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=False)


def adminlogin(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        try:
            ad = LoginInfo.objects.get(username=username, usertype="admin")
            if check_password(password, ad.password):
                if ad.is_blocked:
                    messages.error(request, "Your account has been blocked. Please contact support.")
                    return redirect('adminlogin')

                # Credentials are correct - send a login OTP for 2-factor verification.
                otp = OTP.generate(username, 'login')
                _send_otp_email(username, otp.code, 'login')
                request.session['pending_email'] = username
                request.session['pending_usertype'] = 'admin'
                request.session['pending_remember'] = bool(request.POST.get('remember'))
                messages.info(request, "We've sent a verification code to your email.")
                return redirect('verify_login_otp')
            else:
                messages.error(request, "Invalid username or password")
                return redirect('adminlogin')
        except LoginInfo.DoesNotExist:
            messages.error(request, "Invalid username or password")
            return redirect('adminlogin')
    return render(request, 'adminlogin.html')


def login(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip().lower()
        password = request.POST.get('password')
        try:
            log = LoginInfo.objects.get(username__iexact=username)
        except LoginInfo.DoesNotExist:
            messages.error(request, "Invalid username or password")
            return redirect('login')

        if not check_password(password, log.password):
            messages.error(request, "Invalid username or password")
            return redirect('login')

        if log.is_blocked:
            messages.error(request, "Your account has been blocked by the admin. Please contact support.")
            return redirect('login')

        if log.usertype.lower() not in ("homeowner", "contractor"):
            messages.error(request, "Something went wrong")
            return redirect('login')

        if not log.is_verified:
            # Email was never verified after registration - send a fresh
            # registration OTP instead of a login OTP.
            otp = OTP.generate(username, 'register')
            _send_otp_email(username, otp.code, 'register')
            request.session['pending_email'] = username
            messages.info(request, "Please verify your email first. We've sent you a new code.")
            return redirect('verify_register_otp')

        # Credentials are correct - log the homeowner/contractor straight in.
        # (No login OTP step for these two roles; admin login still uses one.)
        if bool(request.POST.get('remember')):
            request.session.set_expiry(60 * 60 * 24 * 30)  # 30 days
        else:
            request.session.set_expiry(0)  # expires when browser closes

        if log.usertype.lower() == 'homeowner':
            request.session['homeownerid'] = username
            messages.success(request, "Welcome homeowner")
            return redirect('homeownerdash')
        else:
            request.session['contractorid'] = username
            messages.success(request, "Welcome contractor")
            return redirect('contractordash')

    return render(request,'login.html')


def verify_login_otp(request):
    email = request.session.get('pending_email')
    if not email:
        usertype = request.session.get('pending_usertype')
        messages.error(request, "Please log in again")
        return redirect('adminlogin' if usertype == 'admin' else 'login')

    if request.method == 'POST':
        code = request.POST.get('otp', '').strip()
        otp = OTP.objects.filter(email=email, purpose='login', is_used=False).order_by('-created_at').first()

        if not otp or otp.code != code:
            if otp:
                otp.record_failed_attempt()
                if otp.is_locked():
                    messages.error(request, "Too many incorrect attempts. Please request a new code.")
                    return redirect('verify_login_otp')
            messages.error(request, "Invalid verification code")
            return redirect('verify_login_otp')

        if otp.is_expired():
            messages.error(request, "This code has expired. Please request a new one.")
            return redirect('verify_login_otp')

        otp.is_used = True
        otp.save()

        usertype = request.session.pop('pending_usertype', None)
        request.session.pop('pending_email', None)

        remember = request.session.pop('pending_remember', False)
        if remember:
            request.session.set_expiry(60 * 60 * 24 * 30)  # 30 days
        else:
            request.session.set_expiry(0)  # expires when browser closes

        if usertype == 'homeowner':
            request.session['homeownerid'] = email
            messages.success(request, "Welcome homeowner")
            return redirect('homeownerdash')
        elif usertype == 'contractor':
            request.session['contractorid'] = email
            messages.success(request, "Welcome contractor")
            return redirect('contractordash')
        elif usertype == 'admin':
            request.session['adminid'] = email
            messages.success(request, "Welcome Admin")
            return redirect('admindash')
        else:
            messages.error(request, "Something went wrong")
            return redirect('login')

    return render(request, 'verify_otp.html', {'email': email, 'purpose': 'login'})


def resend_login_otp(request):
    email = request.session.get('pending_email')
    if not email:
        messages.error(request, "Please log in again")
        return redirect('login')
    wait = OTP.seconds_until_resend_allowed(email, 'login')
    if wait > 0:
        messages.error(request, f"Please wait {wait} seconds before requesting another code.")
        return redirect('verify_login_otp')
    otp = OTP.generate(email, 'login')
    _send_otp_email(email, otp.code, 'login')
    messages.success(request, "A new verification code has been sent to your email")
    return redirect('verify_login_otp')


def register(request):
    if request.method == "POST":
        name = request.POST.get('name')
        email = request.POST.get('email')
        contactno = request.POST.get('contactno')
        usertype = request.POST.get('usertype')
        password = request.POST.get('password')

        if not all([name, email, contactno, usertype, password]):
            messages.error(request, "Please fill in all fields")
            return redirect('register')

        # Normalize the email so "User@Gmail.com" and "user@gmail.com"
        # are treated as the same account (avoids duplicate registrations
        # caused only by different casing/whitespace).
        email = email.strip().lower()

        try:
            validate_password(password)
        except ValidationError as e:
            for err in e.messages:
                messages.error(request, err)
            return redirect('register')

        if LoginInfo.objects.filter(username__iexact=email).exists():
            messages.error(request, "You are already registered with this email. Please log in instead.")
            return redirect('register')

        log = LoginInfo(usertype=usertype, username=email, password=make_password(password), is_verified=False)
        log.save()
        user = UserInfo(name=name, email=email, contactno=contactno, login=log)
        user.save()

        _send_welcome_email(name, email)

        otp = OTP.generate(email, 'register')
        _send_otp_email(email, otp.code, 'register')

        request.session['pending_email'] = email
        messages.success(request, "Account created! Please check your email for a verification code.")
        return redirect('verify_register_otp')

    return render(request, 'register.html')


def verify_register_otp(request):
    email = request.session.get('pending_email')
    if not email:
        messages.error(request, "Please register first")
        return redirect('register')

    if request.method == 'POST':
        code = request.POST.get('otp', '').strip()
        otp = OTP.objects.filter(email=email, purpose='register', is_used=False).order_by('-created_at').first()

        if not otp or otp.code != code:
            if otp:
                otp.record_failed_attempt()
                if otp.is_locked():
                    messages.error(request, "Too many incorrect attempts. Please request a new code.")
                    return redirect('verify_register_otp')
            messages.error(request, "Invalid verification code")
            return redirect('verify_register_otp')

        if otp.is_expired():
            messages.error(request, "This code has expired. Please request a new one.")
            return redirect('verify_register_otp')

        otp.is_used = True
        otp.save()

        log = LoginInfo.objects.filter(username=email).first()
        if log:
            log.is_verified = True
            log.save()

        request.session.pop('pending_email', None)
        messages.success(request, "Email verified successfully! You can now log in.")
        return redirect('login')

    return render(request, 'verify_otp.html', {'email': email, 'purpose': 'register'})


def resend_register_otp(request):
    email = request.session.get('pending_email')
    if not email:
        messages.error(request, "Please register first")
        return redirect('register')
    wait = OTP.seconds_until_resend_allowed(email, 'register')
    if wait > 0:
        messages.error(request, f"Please wait {wait} seconds before requesting another code.")
        return redirect('verify_register_otp')
    otp = OTP.generate(email, 'register')
    _send_otp_email(email, otp.code, 'register')
    messages.success(request, "A new verification code has been sent to your email")
    return redirect('verify_register_otp')


def adminchangepass(request):
    if 'adminid' not in request.session:
        messages.error(request, "You are not logged in as admin")
        return redirect('adminlogin')

    if request.method == 'POST':
        oldpwd = request.POST.get('oldpwd')
        newpwd = request.POST.get('newpwd')
        confirmpwd = request.POST.get('Confirmpwd')
        adminid = request.session.get('adminid')
        try:
            admin = LoginInfo.objects.get(username=adminid)
            if not check_password(oldpwd, admin.password):
                messages.error(request, "Old password is incorrect")
                return redirect('adminchangepass')
            elif newpwd != confirmpwd:
                messages.error(request, "New password and confirm password do not match")
                return redirect('adminchangepass')
            elif check_password(newpwd, admin.password):
                messages.error(request, "New password cannot be the same as old password")
                return redirect('adminchangepass')
            else:
                try:
                    validate_password(newpwd)
                except ValidationError as e:
                    for err in e.messages:
                        messages.error(request, err)
                    return redirect('adminchangepass')
                admin.password = make_password(newpwd)
                admin.save()
                messages.success(request, "Password changed successfully")
                return redirect('adminlogin')
        except LoginInfo.DoesNotExist:
            messages.error(request, "Something went wrong")
            return redirect('adminchangepass')
    return render(request, 'changepass.html')


# ---------------------------------------------------------------------------
# Forgot password (via email OTP)
# ---------------------------------------------------------------------------

def forgot_password(request):
    if request.method == "POST":
        email = request.POST.get('email', '').strip()

        log = LoginInfo.objects.filter(username=email).first()
        if log:
            otp = OTP.generate(email, 'reset')
            _send_otp_email(email, otp.code, 'reset')

        # Same message whether or not the account exists, so we don't reveal
        # which emails are registered.
        request.session['reset_email'] = email
        messages.success(request, "If an account exists for that email, a reset code has been sent.")
        return redirect('verify_reset_otp')

    return render(request, 'forgot_password.html')


def verify_reset_otp(request):
    email = request.session.get('reset_email')
    if not email:
        messages.error(request, "Please start the password reset process again")
        return redirect('forgot_password')

    if request.method == 'POST':
        code = request.POST.get('otp', '').strip()
        otp = OTP.objects.filter(email=email, purpose='reset', is_used=False).order_by('-created_at').first()

        if not otp or otp.code != code:
            if otp:
                otp.record_failed_attempt()
                if otp.is_locked():
                    messages.error(request, "Too many incorrect attempts. Please request a new code.")
                    return redirect('verify_reset_otp')
            messages.error(request, "Invalid verification code")
            return redirect('verify_reset_otp')

        if otp.is_expired():
            messages.error(request, "This code has expired. Please request a new one.")
            return redirect('verify_reset_otp')

        otp.is_used = True
        otp.save()

        # Mark that this email has passed OTP verification so reset_password
        # can be accessed without re-entering the code.
        request.session['reset_verified_email'] = email
        return redirect('reset_password')

    return render(request, 'verify_otp.html', {'email': email, 'purpose': 'reset'})


def resend_reset_otp(request):
    email = request.session.get('reset_email')
    if not email:
        messages.error(request, "Please start the password reset process again")
        return redirect('forgot_password')

    wait = OTP.seconds_until_resend_allowed(email, 'reset')
    if wait > 0:
        messages.error(request, f"Please wait {wait} seconds before requesting another code.")
        return redirect('verify_reset_otp')

    log = LoginInfo.objects.filter(username=email).first()
    if log:
        otp = OTP.generate(email, 'reset')
        _send_otp_email(email, otp.code, 'reset')

    messages.success(request, "If an account exists for that email, a new code has been sent.")
    return redirect('verify_reset_otp')


def reset_password(request):
    email = request.session.get('reset_verified_email')
    if not email:
        messages.error(request, "Please verify your email first")
        return redirect('forgot_password')

    if request.method == 'POST':
        newpwd = request.POST.get('newpwd')
        confirmpwd = request.POST.get('confirmpwd')

        if not newpwd or newpwd != confirmpwd:
            messages.error(request, "Passwords do not match")
            return redirect('reset_password')

        try:
            validate_password(newpwd)
        except ValidationError as e:
            for err in e.messages:
                messages.error(request, err)
            return redirect('reset_password')

        log = LoginInfo.objects.filter(username=email).first()
        if not log:
            messages.error(request, "Something went wrong")
            return redirect('forgot_password')

        log.password = make_password(newpwd)
        log.save()

        request.session.pop('reset_verified_email', None)
        request.session.pop('reset_email', None)
        messages.success(request, "Password reset successfully! You can now log in.")

        if log.usertype.lower() == 'admin':
            return redirect('adminlogin')
        return redirect('login')

    return render(request, 'reset_password.html', {'email': email})




























def devolop(request):
    return render(request, 'devolop.html')