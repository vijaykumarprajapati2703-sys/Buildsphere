from django.shortcuts import render,redirect
from django.contrib import messages
from mainapp.models import *
from homeownerapp.models import *
from .models import *
from decimal import Decimal
from  django.utils  import  timezone
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import BadHeaderError, send_mail
from django.conf import settings
from django.http import JsonResponse
from smtplib import SMTPException


# ---------------------------------------------------------------------------
# Email helpers
# ---------------------------------------------------------------------------

def _send_application_received_email(project, contractor):
    """Lets the homeowner know a contractor has applied for their project."""
    subject = f"New application for your project - {project.projectname}"
    body = (
        f"Hi {project.homeowner.name},\n\n"
        f"{contractor.name} has applied for your project \"{project.projectname}\".\n\n"
        f"Log in to your homeowner dashboard to review the application and assign the "
        f"project to a contractor if you'd like to proceed.\n\n"
        f"- Team BuildSphere"
    )
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [project.homeowner.email], fail_silently=False)


def _send_progress_update_email(project, update):
    """Lets the homeowner know their contractor posted a new progress update."""
    subject = f"Progress update for {project.projectname} - {update.progress_percent}%"
    body = (
        f"Hi {project.homeowner.name},\n\n"
        f"{update.updated_by.name} has posted a new progress update for your project "
        f"\"{project.projectname}\":\n\n"
        f"Progress: {update.progress_percent}%\n"
        f"Update: {update.update_text}\n\n"
        f"Log in to your homeowner dashboard to view full details and any attached "
        f"photos.\n\n"
        f"- Team BuildSphere"
    )
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [project.homeowner.email], fail_silently=False)


def _send_report_admin_email(report):
    """Notifies the admin team whenever a new misbehavior report is filed."""
    subject = f"New user report submitted - {report.get_reason_display()}"
    project_bit = f"Project: {report.project.projectname}\n" if report.project else ""
    body = (
        f"A new report has been submitted on BuildSphere.\n\n"
        f"Reported by: {report.reporter.name} ({report.reporter.email})\n"
        f"Reported user: {report.reported_user.name} ({report.reported_user.email})\n"
        f"{project_bit}"
        f"Reason: {report.get_reason_display()}\n"
        f"Description: {report.description}\n\n"
        f"Please log in to the admin dashboard to review this report and take action."
    )
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [settings.ADMIN_NOTIFY_EMAIL], fail_silently=False)


# Create your views here.
def contractordash(request):
    if not 'contractorid' in request.session:
        messages.error(request,'You Are not Logged in as contractor')
        return redirect('login')
    contractorid = request.session.get('contractorid')
    contractor = UserInfo.objects.filter(email=contractorid).first()
    my_projects = Project.objects.filter(contractor=contractor)

    # Number of assigned projects that started in each calendar month
    # (Jan..Dec) of the current year - used to draw the monthly bar chart.
    monthly_projects = [0] * 12
    for p in my_projects:
        if p.start_date:
            monthly_projects[p.start_date.month - 1] += 1

    context = {
        'name':contractor.name,
        'contractorid':contractorid,
        'th' : UserInfo.objects.filter(login__usertype="homeowner").count(),
        'tp' : my_projects.count(),
        'trp': my_projects.filter(status= "under_construction").count(),
        'tcp': my_projects.filter(status="completed").count(),
        'tpend': my_projects.exclude(status__in=["under_construction", "completed"]).count(),
        'total_feedback': Feedback.objects.filter(contractor=contractor).count(),
        'monthly_projects': monthly_projects,
    }
    return render(request, 'contractordash.html',context)

def contractorchangepass(request):
    if not 'contractorid' in request.session:
        messages.error(request, "you are not logged in")
        return redirect('login')
    contractorid = request.session.get('contractorid')
    if request.method == 'POST':
        oldpwd = request.POST.get('oldpwd')
        newpwd = request.POST.get('newpwd')
        Confirmpwd = request.POST.get('Confirmpwd')
        try:
            contractor = LoginInfo.objects.get(username=contractorid)
            if not check_password(oldpwd, contractor.password):
                messages.error(request, "Old password is incorrect")
                return redirect('contractorchangepass')
            elif newpwd != Confirmpwd:
                messages.error(request, "new password and confirm password do not match")
                return redirect('contractorchangepass')
            elif check_password(newpwd, contractor.password):
                messages.error(request, "new password is same as old password")
                return redirect('contractorchangepass')
            else:
                try:
                    validate_password(newpwd)
                except ValidationError as e:
                    for err in e.messages:
                        messages.error(request, err)
                    return redirect('contractorchangepass')
                contractor.password = make_password(newpwd)
                contractor.save()
                messages.success(request, "password change successfully")
                return redirect('contractordash')
        except LoginInfo.DoesNotExist:
            messages.error(request, "something went wrong")
            return redirect('login')
    return render(request, 'contractorchangepass.html' ,{'contractorid':contractorid})





def contractorprofile(request):
    if not 'contractorid' in request.session:
        messages.error(request,"You are not looged in")
        return redirect('login')
    contractorid = request.session.get('contractorid')
    contractor = UserInfo.objects.filter(email=contractorid).first()
    context = {
        'name':contractor.name,
        'contractorid':contractorid,
        'contractor':contractor

    }
    return render(request, 'contractorprofile.html',context)


def contractoredit(request):
    if not 'contractorid' in request.session:
        messages.error(request,"You are not looged in")
        return redirect('login')
    contractorid = request.session.get('contractorid')
    contractor = UserInfo.objects.filter(email=contractorid).first()
    context = {
        'name':contractor.name,
        'contractorid':contractorid,
        'contractor':contractor,

    }
    if request.method == "POST":
        name = request.POST.get('name')
        contactno = request.POST.get('contactno')
        address = request.POST.get('address')
        bio = request.POST.get('bio')
        profile = request.FILES.get('profile')
        contractor.name = name
        contractor.contactno = contactno
        contractor.address = address
        contractor.bio = bio
        contractor.picture = profile
        contractor.save()
        messages.success(request, "Your profile has been update")
        return redirect('contractorprofile')
    return render(request, 'contractoredit.html',context)






def contractorviewprojects(request):
        if not 'contractorid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        contractorid = request.session.get('contractorid')
        contractor = UserInfo.objects.filter(email=contractorid).first()
        projects = Project.objects.filter(contractor=None)
        
        context = {
            'name':contractor.name,
            'contractorid':contractorid,
            'projects':projects,
            

        }
        return render(request, 'contractorviewprojects.html',context)


def applyproject(request,id):
    if not 'contractorid' in request.session:
        messages.error(request,"You are not looged in")
        return redirect('login')
    contractorid = request.session.get('contractorid')
    contractor = UserInfo.objects.filter(email=contractorid).first()
    project = Project.objects.get(id=id)
    context = {
        'name':contractor.name,
        'contractorid':contractorid,
        'project':project
    }
    if project.contractor is not None:
        messages.warning(request, "This project has already been assigned to a contractor")
        return redirect('contractorviewprojects')
    application = ContractorApplication.objects.filter(project=project,contractor=contractor)
    if application.exists():
        messages.warning(request,"You have already applied for projecrt ")
        return redirect('contractorviewprojects')
    if request.method == 'POST':
        proposal_text = request.POST.get('proposal_text')
        design_file = request.FILES.get('design_file')
        estimated_budget = request.POST.get('estimated_budget')
        try:
            estimated_budget = Decimal( request.POST.get('estimated_budget'))
        except:
            messages.error(request, "Invalid enstimated budget")
            return redirect('contractorviewprojects')
        estimated_duration = request.POST.get('estimated_duration')
        app = ContractorApplication(
            contractor=contractor,
            project=project,
            proposal_text=proposal_text,
            design_file=design_file,
            estimated_budget=estimated_budget,
            estimated_duration=estimated_duration

        )
        app.save()

        # Let the homeowner know a contractor has applied for their project.
        try:
            _send_application_received_email(project, contractor)
        except (BadHeaderError, SMTPException, OSError):
            pass

        messages.success(request, "Project Application submitted successfully")
        return redirect('contractorviewprojects')
    return render(request, 'applyproject.html',context)



def contractorapplications(request):
    if not 'contractorid' in request.session:
        messages.error(request,"You are not looged in")
        return redirect('login')
    contractorid = request.session.get('contractorid')
    contractor = UserInfo.objects.filter(email=contractorid).first()
    applications = ContractorApplication.objects.filter(contractor=contractor)
    context = {
        'name':contractor.name,
        'contractorid':contractorid,
        'applications':applications
        

    }
    return render(request, 'contractorapplications.html',context)


def assignedprojects(request):
    if not 'contractorid' in request.session:
        messages.error(request,"You are not looged in")
        return redirect('login')
    contractorid = request.session.get('contractorid')
    contractor = UserInfo.objects.filter(email=contractorid).first()
    projects = Project.objects.filter(contractor=contractor)

    context = {
        'name':contractor.name,
        'contractorid':contractorid,
        'projects':projects

    }
    return render(request, 'assignedprojects.html',context)



def addprogress (request,id):
    if not 'contractorid' in request.session:
        messages.error(request,'You Are not Logged in as contractor')
        return redirect('login')
    contractorid = request.session.get('contractorid')
    contractor = UserInfo.objects.filter(email=contractorid).first()
    projects = Project.objects.filter(id=id, contractor=contractor).first()
    if not projects:
        messages.error(request, "You do not have access to this project")
        return redirect('assignedprojects')
    context = {
        'name':contractor.name,
        'contractorid':contractorid,
        'projects':projects
    }
    if request.method == 'POST':
        update_text = request.POST.get('update_text')
        image = request.FILES.get('image')
        progress_percent = int(request.POST.get('progress_percent'))
        pu = ProgressUpdate(

            project=projects,
            update_text = update_text,
            image = image,
            progress_percent=progress_percent,
            updated_by = contractor

        )
        if progress_percent > 100:
            messages.error(request, "Progress can not be more than 100%")
            return redirect('addprogress',id=id)
        elif progress_percent < 0 or progress_percent < projects.progress:
            messages.error(request, "progress cannot be less than 0% or 1%")
            return redirect('addprogress',id=id)
        if progress_percent == 100:
            projects.status = 'completed'
        projects.progress = progress_percent
        projects.save()
        pu.save()

        # Let the homeowner know progress has been updated.
        try:
            _send_progress_update_email(projects, pu)
        except (BadHeaderError, SMTPException, OSError):
            pass

        messages.success(request, "Progress Updated successfully")
        return redirect('assignedprojects')

    return render(request, 'addprogress.html', context)


def compleat(request):
        if not 'contractorid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        contractorid = request.session.get('contractorid')
        contractor = UserInfo.objects.filter(email=contractorid).first()
        projects = Project.objects.filter(contractor=contractor,status='completed')
       
        
        context = {
            'name':contractor.name,
            'contractorid':contractorid,
            'projects':projects,
            

        }
        return render(request, 'compleat.html',context)


# ---------------------------------------------------------------------------
# Chat (contractor <-> homeowner who assigned the project)
# ---------------------------------------------------------------------------

def contractorchat(request, id):
    if not 'contractorid' in request.session:
        messages.error(request,"You are not looged in")
        return redirect('login')
    contractorid = request.session.get('contractorid')
    contractor = UserInfo.objects.filter(email=contractorid).first()
    project = Project.objects.filter(id=id, contractor=contractor).first()
    if not project:
        messages.error(request, "You do not have access to this project")
        return redirect('assignedprojects')

    if request.method == 'POST':
        text = request.POST.get('message', '').strip()
        if text:
            ChatMessage.objects.create(project=project, sender=contractor, message=text)
        return redirect('contractorchat', id=id)

    context = {
        'name': contractor.name,
        'contractorid': contractorid,
        'project': project,
        'chat_messages': project.chat_messages.all(),
        'current_user_id': contractor.id,
    }
    return render(request, 'contractorchat.html', context)


def contractorchat_poll(request, id):
    if not 'contractorid' in request.session:
        return JsonResponse({'error': 'unauthorized'}, status=403)
    contractorid = request.session.get('contractorid')
    contractor = UserInfo.objects.filter(email=contractorid).first()
    project = Project.objects.filter(id=id, contractor=contractor).first()
    if not project:
        return JsonResponse({'error': 'forbidden'}, status=403)

    after_id = request.GET.get('after', 0)
    try:
        after_id = int(after_id)
    except (TypeError, ValueError):
        after_id = 0

    chat_messages = project.chat_messages.filter(id__gt=after_id)
    data = [{
        'id': m.id,
        'sender': m.sender.name,
        'mine': m.sender_id == contractor.id,
        'message': m.message,
        'timestamp': m.timestamp.strftime('%d %b, %I:%M %p'),
    } for m in chat_messages]
    return JsonResponse({'messages': data})


# ---------------------------------------------------------------------------
# Report misbehavior (contractor -> homeowner)
# ---------------------------------------------------------------------------

def reporthomeowner(request, id):
    if not 'contractorid' in request.session:
        messages.error(request,"You are not looged in")
        return redirect('login')
    contractorid = request.session.get('contractorid')
    contractor = UserInfo.objects.filter(email=contractorid).first()
    project = Project.objects.filter(id=id, contractor=contractor).first()
    if not project:
        messages.error(request, "You do not have access to this project")
        return redirect('assignedprojects')

    if request.method == 'POST':
        reason = request.POST.get('reason', 'other')
        description = request.POST.get('description', '').strip()
        if not description:
            messages.error(request, "Please describe the issue before submitting")
            return redirect('reporthomeowner', id=id)
        report = Report.objects.create(
            reporter=contractor,
            reported_user=project.homeowner,
            project=project,
            reason=reason,
            description=description,
        )
        try:
            _send_report_admin_email(report)
        except (BadHeaderError, SMTPException, OSError):
            pass
        messages.success(request, "Your report has been submitted. Our admin team will review it shortly.")
        return redirect('assignedprojects')

    context = {
        'name': contractor.name,
        'contractorid': contractorid,
        'project': project,
        'reported_user': project.homeowner,
        'reason_choices': Report.REASON_CHOICES,
    }
    return render(request, 'reporthomeowner.html', context)










    
