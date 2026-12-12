from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.cache import cache_control
from django.utils import timezone

# NOTE: UserInfo/LoginInfo/Enquiry/Project all live in mainapp/contractorapp/
# homeownerapp - this app's own (unused) UserInfo model in adminapp/models.py
# is intentionally NOT imported here, since the rest of the project (and the
# templates below) all assume the mainapp.UserInfo + LoginInfo schema.
from mainapp.models import *
from homeownerapp.models import *
from contractorapp.models import *


# Create your views here.
@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def admindash(request):
    if not 'adminid' in request.session:
        messages.error(request, "you are not logged in")
        return redirect('adminlogin')
    adminid = request.session.get('adminid')
    context = {
        'adminid': adminid,
        'th': UserInfo.objects.filter(login__usertype="homeowner").count(),
        'tc': UserInfo.objects.filter(login__usertype="contractor").count(),
        'tp': Project.objects.all().count(),
        'trp': Project.objects.filter(status="under_construction").count(),
        'tcp': Project.objects.filter(status="completed").count(),
        'tdp': Project.objects.filter(status="delayed").count(),
        'tcancelled': Project.objects.filter(status="cancelled").count(),
        'enqs': Enquiry.objects.all().count(),
        'total_feedback': SiteFeedback.objects.all().count(),
    }
    return render(request, 'admindash.html', context)


@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def adminlogout(request):
    if 'adminid' in request.session:
        del request.session['adminid']
        messages.success(request, "You are logged out")
        return redirect('adminlogin')
    else:
        return redirect('index')


@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def viewenq(request):
    if not 'adminid' in request.session:
        messages.error(request, "you are not logged in")
        return redirect('adminlogin')
    enqs = Enquiry.objects.all()
    return render(request, 'viewenq.html', {'enqs': enqs})


@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def delenq(request, id):
    if not 'adminid' in request.session:
        messages.error(request, "you are not logged in")
        return redirect('adminlogin')
    enq = get_object_or_404(Enquiry, id=id)
    enq.delete()
    messages.success(request, "Enquiry deleted successfully")
    return redirect('viewenq')


@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def viewfeedback(request):
    """Shows every piece of public feedback submitted from the home page
    feedback panel, along with the submitter's details, to the admin."""
    if not 'adminid' in request.session:
        messages.error(request, "you are not logged in")
        return redirect('adminlogin')
    feedbacks = SiteFeedback.objects.all()
    return render(request, 'viewfeedback.html', {'feedbacks': feedbacks})


@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def delfeedback(request, id):
    if not 'adminid' in request.session:
        messages.error(request, "you are not logged in")
        return redirect('adminlogin')
    fb = get_object_or_404(SiteFeedback, id=id)
    fb.delete()
    messages.success(request, "Feedback deleted successfully")
    return redirect('viewfeedback')


@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def changepass(request):
    if not 'adminid' in request.session:
        messages.error(request, "you are not logged in")
        return redirect('adminlogin')
    adminid = request.session.get('adminid')
    if request.method == 'POST':
        from django.contrib.auth.hashers import check_password, make_password
        oldpwd = request.POST.get('oldpwd')
        newpwd = request.POST.get('newpwd')
        confirmpwd = request.POST.get('Confirmpwd')
        try:
            admin = LoginInfo.objects.get(username=adminid)
            if not check_password(oldpwd, admin.password):
                messages.error(request, "Old password is incorrect")
                return redirect('changepass')
            elif newpwd != confirmpwd:
                messages.error(request, "New password and confirm password do not match")
                return redirect('changepass')
            elif check_password(newpwd, admin.password):
                messages.error(request, "New password cannot be the same as old password")
                return redirect('changepass')
            else:
                admin.password = make_password(newpwd)
                admin.save()
                messages.success(request, "Password changed successfully")
                return redirect('admindash')
        except LoginInfo.DoesNotExist:
            messages.error(request, "something went wrong")
            return redirect('adminlogin')
    return render(request, 'changepass.html', {'adminid': adminid})


@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def managecontractors(request):
    if not 'adminid' in request.session:
        messages.error(request, "You are not logged in")
        return redirect('adminlogin')

    adminid = request.session.get('adminid')
    contractor = (
        UserInfo.objects
        .filter(login__usertype='contractor', login__is_blocked=False)
        .select_related('login')
        .order_by('name')
    )

    return render(request, 'managecontractors.html', {
        'adminid': adminid,
        'contractor': contractor,
    })


@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def managehomeowners(request):
    if 'adminid' not in request.session:
        messages.error(request, "You are not logged in")
        return redirect('adminlogin')

    adminid = request.session.get('adminid')
    homeowners = (
        UserInfo.objects
        .filter(login__usertype='homeowner', login__is_blocked=False)
        .select_related('login')
        .order_by('name')
    )

    return render(request, 'managehomeowners.html', {
        'adminid': adminid,
        'homeowners': homeowners,
    })


def toggle_homeowner_block(request, id):
    if 'adminid' not in request.session:
        messages.error(request, "You are not logged in")
        return redirect('adminlogin')

    homeowner = get_object_or_404(UserInfo, id=id, login__usertype='homeowner')

    if request.method == 'POST':
        homeowner.login.is_blocked = not homeowner.login.is_blocked
        homeowner.login.save()
        status = "blocked" if homeowner.login.is_blocked else "unblocked"
        messages.success(request, f"{homeowner.name} has been {status}.")

    return redirect('managehomeowners')


def block_homeowner(request, id):
    if 'adminid' not in request.session:
        messages.error(request, "You are not logged in")
        return redirect('adminlogin')

    homeowner = get_object_or_404(
        UserInfo,
        id=id,
        login__usertype='homeowner'
    )

    if request.method == 'POST':
        homeowner.login.is_blocked = True
        homeowner.login.save()

        messages.success(
            request,
            f"{homeowner.name} blocked successfully!"
        )

    return redirect('managehomeowners')

def unblock_homeowner(request, id):
    if 'adminid' not in request.session:
        messages.error(request, "You are not logged in")
        return redirect('adminlogin')

    homeowner = get_object_or_404(UserInfo, id=id, login__usertype='homeowner')
    if request.method == 'POST':
        homeowner.login.is_blocked = False
        homeowner.login.save()
        messages.success(request, f"{homeowner.name} unblocked successfully!")
    return redirect('managehomeowners')


def block_contractor(request, id):
    if 'adminid' not in request.session:
        messages.error(request, "You are not logged in")
        return redirect('adminlogin')

    contractor = get_object_or_404(UserInfo, id=id, login__usertype='contractor')
    if request.method == 'POST':
        contractor.login.is_blocked = True
        contractor.login.save()
        messages.success(request, f"{contractor.name} blocked successfully!")

    return redirect('managecontractors')


def unblock_contractor(request, id):
    if 'adminid' not in request.session:
        messages.error(request, "You are not logged in")
        return redirect('adminlogin')

    contractor = get_object_or_404(UserInfo, id=id, login__usertype='contractor')
    if request.method == 'POST':
        contractor.login.is_blocked = False
        contractor.login.save()
        messages.success(request, f"{contractor.name} unblocked successfully!")

    return redirect('managecontractors')


def delete_homeowner(request, id):
    """Permanently deletes a blocked homeowner's account (and, via cascade,
    their projects, reports, feedback and chat messages). Only allowed on
    accounts that are currently blocked, as a safety guard against deleting
    an active account by mistake."""
    if 'adminid' not in request.session:
        messages.error(request, "You are not logged in")
        return redirect('adminlogin')

    homeowner = get_object_or_404(
        UserInfo, id=id, login__usertype='homeowner', login__is_blocked=True
    )

    if request.method == 'POST':
        name = homeowner.name
        homeowner.login.delete()  # cascades to the UserInfo row too
        messages.success(request, f"{name} has been permanently deleted.")

    return redirect('kali')


def delete_contractor(request, id):
    """Permanently deletes a blocked contractor's account (and, via cascade,
    their applications, assigned projects' link, reports, feedback and chat
    messages). Only allowed on accounts that are currently blocked."""
    if 'adminid' not in request.session:
        messages.error(request, "You are not logged in")
        return redirect('adminlogin')

    contractor = get_object_or_404(
        UserInfo, id=id, login__usertype='contractor', login__is_blocked=True
    )

    if request.method == 'POST':
        name = contractor.name
        contractor.login.delete()  # cascades to the UserInfo row too
        messages.success(request, f"{name} has been permanently deleted.")

    return redirect('kali')


@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def viewreports(request):
    """Shows every misbehavior report filed by a homeowner against a
    contractor, or vice versa, so the admin can review and act on it."""
    if 'adminid' not in request.session:
        messages.error(request, "You are not logged in")
        return redirect('adminlogin')

    adminid = request.session.get('adminid')
    status_filter = request.GET.get('status', '')
    reports = Report.objects.select_related('reporter', 'reported_user', 'project').all()
    if status_filter:
        reports = reports.filter(status=status_filter)

    return render(request, 'viewreports.html', {
        'adminid': adminid,
        'reports': reports,
        'status_filter': status_filter,
        'pending_count': Report.objects.filter(status='pending').count(),
    })


@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def resolvereport(request, id):
    """Lets the admin mark a report as reviewed/dismissed/action-taken, add
    a note, and optionally block the reported user in the same step."""
    if 'adminid' not in request.session:
        messages.error(request, "You are not logged in")
        return redirect('adminlogin')

    report = get_object_or_404(Report, id=id)

    if request.method == 'POST':
        new_status = request.POST.get('status', report.status)
        admin_notes = request.POST.get('admin_notes', '').strip()
        block_user = request.POST.get('block_user') == 'yes'

        report.status = new_status
        report.admin_notes = admin_notes
        report.resolved_at = timezone.now()
        report.save()

        if block_user:
            report.reported_user.login.is_blocked = True
            report.reported_user.login.save()
            messages.success(request, f"Report updated and {report.reported_user.name} has been blocked.")
        else:
            messages.success(request, "Report updated successfully.")

    return redirect('viewreports')


@cache_control(no_cache=True, must_revalidate=True, no_store=True)
def kali(request):
    """List of currently blocked homeowner/contractor accounts."""
    if 'adminid' not in request.session:
        messages.error(request, "You are not logged in")
        return redirect('adminlogin')

    adminid = request.session.get('adminid')

    blocked_users = (
        UserInfo.objects
        .filter(login__is_blocked=True, login__usertype__in=['contractor', 'homeowner'])
        .select_related('login')
        .order_by('name')
    )

    return render(request, 'kali.html', {
        'adminid': adminid,
        'blocked_users': blocked_users,
    })
