from django.shortcuts import render,redirect
from django.contrib import messages
from mainapp.models import *
from  .forms import ProjectForm
from homeownerapp.models import *
from contractorapp.models import *
from django.utils import timezone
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

def _send_project_confirmation_email(homeowner, project):
    """Confirms to the homeowner that their project was submitted, and lets
    them know they'll be emailed again as soon as a contractor applies."""
    subject = "Project submitted successfully - BuildSphere"
    body = (
        f"Hi {homeowner.name},\n\n"
        f"Your project \"{project.projectname}\" has been submitted successfully.\n\n"
        f"You will receive an email as soon as a contractor applies for this project, "
        f"so keep an eye on your inbox. You can also track applications anytime from "
        f"your dashboard.\n\n"
        f"- Team BuildSphere"
    )
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [homeowner.email], fail_silently=False)


def _notify_contractors_new_project(project):
    """Lets every contractor on the platform know a new project has been
    posted, so they can go apply for it."""
    contractor_emails = list(
        UserInfo.objects.filter(login__usertype='contractor').values_list('email', flat=True)
    )
    if not contractor_emails:
        return
    subject = f"New project available - {project.projectname}"
    location_bit = f" in {project.location}" if project.location else ""
    body = (
        f"A new project \"{project.projectname}\"{location_bit} has just been posted on "
        f"BuildSphere.\n\n"
        f"Log in to your contractor dashboard, check it out, and apply if you're "
        f"interested.\n\n"
        f"- Team BuildSphere"
    )
    for email in contractor_emails:
        try:
            send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=False)
        except (BadHeaderError, SMTPException, OSError):
            continue


def _send_project_assigned_email(contractor, project):
    """Tells the winning contractor that the homeowner has assigned the
    project to them."""
    subject = f"You've been assigned a project - {project.projectname}"
    body = (
        f"Hi {contractor.name},\n\n"
        f"Congratulations! {project.homeowner.name} has assigned you the project "
        f"\"{project.projectname}\".\n\n"
        f"Log in to your contractor dashboard to view the full project details and get "
        f"started.\n\n"
        f"- Team BuildSphere"
    )
    send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [contractor.email], fail_silently=False)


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
def homeownerdash(request):
        if not 'homeownerid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        my_projects = Project.objects.filter(homeowner=homeowner)
        pending_notifications = ContractorApplication.objects.filter(
            project__homeowner=homeowner, status='pending'
        ).count()
        context = {
            'name':homeowner.name,
            'homeownerid':homeownerid,
            'tc' : UserInfo.objects.filter(login__usertype="contractor").count(),
            'thp' : my_projects.count(),
            'tpp': my_projects.filter(status= "under_construction").count(),
            'tvp': my_projects.filter(status="completed").count(),
            'tplanned': my_projects.filter(status="planned").count(),
            'notifications_count': pending_notifications,
            'total_feedback': Feedback.objects.filter(homeowner=homeowner).count(),
        }
        return render(request,'homeownerdash.html',context)

def homeownerlogout(request):
        if 'homeownerid' in request.session:
            del request.session['homeownerid']
            messages.success(request,"You are logged out")
            return redirect('login')
        else:
            return redirect('login')


def homeownerchangepass(request):
        if not 'homeownerid' in request.session:
            messages.error(request, "you are not logged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        if request.method == 'POST':
            oldpwd = request.POST.get('oldpwd')
            newpwd = request.POST.get('newpwd')
            confirmpwd = request.POST.get('confirmpwd')
            try:
                homeowner = LoginInfo.objects.get(username=homeownerid)
                if not check_password(oldpwd, homeowner.password):
                    messages.error(request, "Old password is incorrect")
                    return redirect('homeownerchangepass')
                elif newpwd != confirmpwd:
                    messages.error(request, "new password and confirm password do not match")
                    return redirect('homeownerchangepass')
                elif check_password(newpwd, homeowner.password):
                    messages.error(request, "new password is same as old password")
                    return redirect('homeownerchangepass')
                else:
                    try:
                        validate_password(newpwd)
                    except ValidationError as e:
                        for err in e.messages:
                            messages.error(request, err)
                        return redirect('homeownerchangepass')
                    homeowner.password = make_password(newpwd)
                    homeowner.save()
                    messages.success(request, "password change successfully")
                    return redirect('homeownerdash')
            except LoginInfo.DoesNotExist:
                messages.error(request, "something went wrong")
                return redirect('login')
        return render(request, 'homeownerchangepass.html' ,{'homeownerid':homeownerid})

def homeownerprofile(request):
        if not 'homeownerid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        context = {
            'name':homeowner.name,
            'homeownerid':homeownerid,
            'homeowner':homeowner

        }
        return render(request, 'homeownerprofile.html',context)



def homeowneredit(request):
        if not 'homeownerid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        context = {
            'name':homeowner.name,
            'homeownerid':homeownerid,
            'homeowner':homeowner

        }
        if request.method == "POST":
            name = request.POST.get('name')
            contactno = request.POST.get('contactno')
            address = request.POST.get('address')
            bio = request.POST.get('bio')
            profile = request.FILES.get('profile')
            homeowner.name = name
            homeowner.contactno = contactno
            homeowner.address = address
            homeowner.bio = bio
            homeowner.picture = profile
            homeowner.save()
            messages.success(request, "Your profile has been update")
            return redirect('homeownerprofile')



        return render(request, 'homeowneredit.html',context)

def addproject(request):
        if not 'homeownerid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        form = ProjectForm()
        context = {
            'name':homeowner.name,
            'homeownerid':homeownerid,
            'form':form,
        }

        if request.method == "POST":
            form = ProjectForm(request.POST)
            if form.is_valid():
                project = form.save(commit=False)
                project.homeowner = homeowner
                project.save()
                # Save any gallery images the homeowner picked/uploaded for
                # this project so contractors can see them later.
                gallery_images = request.FILES.getlist('gallery_images')
                for img in gallery_images:
                    ProjectImage.objects.create(project=project, image=img)

                # Confirm submission to the homeowner, and let every
                # contractor know a new project is available to apply for.
                try:
                    _send_project_confirmation_email(homeowner, project)
                except (BadHeaderError, SMTPException, OSError):
                    pass
                try:
                    _notify_contractors_new_project(project)
                except (BadHeaderError, SMTPException, OSError):
                    pass

                messages.success(request, "Project has been added")
                return redirect('homeownerviewprojects')
            else:
                context['form'] = form
        return render(request, 'addproject.html',context)


def homeownerviewprojects(request):
        if not 'homeownerid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        projects = Project.objects.filter(homeowner=homeowner)
        
        context = {
            'name':homeowner.name,
            'homeownerid':homeownerid,
            'projects':projects,
            

        }
        return render(request,'homeownerviewprojects.html',context)


def homeownerviewapplications(request, id):
        if not 'homeownerid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        project = Project.objects.filter(id=id, homeowner=homeowner).first()
        if not project:
            messages.error(request, "You do not have access to this project")
            return redirect('homeownerviewprojects')
        applications = ContractorApplication.objects.filter(project=project)
       
        
        context = {
            'name':homeowner.name,
            'homeownerid':homeownerid,
            'project':project,
            'applications':applications
            

        }
        return render(request, 'homeownerviewapplications.html',context)


def rejectapp(request, id):
        if not 'homeownerid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        app = ContractorApplication.objects.filter(id=id, project__homeowner=homeowner).first()
        if not app:
            messages.error(request, "You do not have access to this application")
            return redirect('homeownerviewprojects')
        app.status = 'rejected'
        app.save()
        messages.success(request, "Application has been rejected")
        return redirect('homeownerviewapplications',id=app.project.id)

def approveapp(request, id):
        if not 'homeownerid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        app = ContractorApplication.objects.filter(id=id, project__homeowner=homeowner).first()
        if not app:
            messages.error(request, "You do not have access to this application")
            return redirect('homeownerviewprojects')
        project = Project.objects.get(id=app.project.id)
        apps = ContractorApplication.objects.filter(project=app.project).update(status="rejected")
        app.status = 'approved'
        app.save()
        project.contractor = app.contractor
        project.start_date = timezone.now()
        project.status = 'under_construction'
        project.save()

        # Let the winning contractor know they've been assigned this project.
        try:
            _send_project_assigned_email(app.contractor, project)
        except (BadHeaderError, SMTPException, OSError):
            pass

        messages.success(request, "Application has been approved")
        return redirect('homeownerviewapplications',id=app.project.id)


def runningprojects(request):
        if not 'homeownerid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        projects= Project.objects.filter(homeowner=homeowner,status='under_construction')
       
        
        context = {
            'name':homeowner.name,
            'homeownerid':homeownerid,
            'projects':projects
            

        }
        return render(request, 'runningprojects.html',context)

def viewupdates(request,id):
        if not 'homeownerid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        project = Project.objects.filter(id=id, homeowner=homeowner).first()
        if not project:
            messages.error(request, "You do not have access to this project")
            return redirect('homeownerviewprojects')
        updates = ProgressUpdate.objects.filter(project=project)     
        
        context = {
            'name':homeowner.name,
            'homeownerid':homeownerid,
            'project':project,
            'updates':updates,

        }
        return render(request, 'viewupdates.html',context)

def addfeedback(request, id):
        if not 'homeownerid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        project = Project.objects.get(id=id)

        if project.homeowner_id != homeowner.id:
            messages.error(request, "You can not give feedback for this project")
            return redirect('homeownercompleatedprojects')

        if not project.contractor:
            messages.error(request, "This project has no assigned contractor yet")
            return redirect('homeownercompleatedprojects')

        existing = Feedback.objects.filter(project=project, homeowner=homeowner).first()

        if request.method == 'POST':
            rating = request.POST.get('rating') or 5
            comment = request.POST.get('comment', '')
            if existing:
                existing.rating = rating
                existing.comment = comment
                existing.save()
                messages.success(request, "Your feedback has been updated")
            else:
                Feedback.objects.create(
                    project=project,
                    homeowner=homeowner,
                    contractor=project.contractor,
                    rating=rating,
                    comment=comment,
                )
                messages.success(request, "Thank you for your feedback")
            return redirect('homeownercompleatedprojects')

        context = {
            'name': homeowner.name,
            'homeownerid': homeownerid,
            'project': project,
            'existing': existing,
        }
        return render(request, 'addfeedback.html', context)


def homeownercompleatedprojects(request):
        if not 'homeownerid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        projects = Project.objects.filter(homeowner=homeowner,status='completed')
       
        
        context = {
            'name':homeowner.name,
            'homeownerid':homeownerid,
            'projects':projects,
            

        }
        return render(request, 'homeownercompleatedprojects.html',context)


# ---------------------------------------------------------------------------
# Chat (homeowner <-> assigned contractor)
# ---------------------------------------------------------------------------

def homeownerchat(request, id):
        if not 'homeownerid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        project = Project.objects.filter(id=id, homeowner=homeowner).first()
        if not project:
            messages.error(request, "You do not have access to this project")
            return redirect('homeownerviewprojects')
        if not project.contractor:
            messages.error(request, "A contractor must be assigned to this project before you can chat")
            return redirect('homeownerviewprojects')

        if request.method == 'POST':
            text = request.POST.get('message', '').strip()
            if text:
                ChatMessage.objects.create(project=project, sender=homeowner, message=text)
            return redirect('homeownerchat', id=id)

        context = {
            'name': homeowner.name,
            'homeownerid': homeownerid,
            'project': project,
            'chat_messages': project.chat_messages.all(),
            'current_user_id': homeowner.id,
        }
        return render(request, 'homeownerchat.html', context)


def homeownerchat_poll(request, id):
        if not 'homeownerid' in request.session:
            return JsonResponse({'error': 'unauthorized'}, status=403)
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        project = Project.objects.filter(id=id, homeowner=homeowner).first()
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
            'mine': m.sender_id == homeowner.id,
            'message': m.message,
            'timestamp': m.timestamp.strftime('%d %b, %I:%M %p'),
        } for m in chat_messages]
        return JsonResponse({'messages': data})


# ---------------------------------------------------------------------------
# Report misbehavior (homeowner -> contractor)
# ---------------------------------------------------------------------------

def reportcontractor(request, id):
        if not 'homeownerid' in request.session:
            messages.error(request,"You are not looged in")
            return redirect('login')
        homeownerid = request.session.get('homeownerid')
        homeowner = UserInfo.objects.filter(email=homeownerid).first()
        project = Project.objects.filter(id=id, homeowner=homeowner).first()
        if not project:
            messages.error(request, "You do not have access to this project")
            return redirect('homeownerviewprojects')
        if not project.contractor:
            messages.error(request, "This project has no assigned contractor to report")
            return redirect('homeownerviewprojects')

        if request.method == 'POST':
            reason = request.POST.get('reason', 'other')
            description = request.POST.get('description', '').strip()
            if not description:
                messages.error(request, "Please describe the issue before submitting")
                return redirect('reportcontractor', id=id)
            report = Report.objects.create(
                reporter=homeowner,
                reported_user=project.contractor,
                project=project,
                reason=reason,
                description=description,
            )
            try:
                _send_report_admin_email(report)
            except (BadHeaderError, SMTPException, OSError):
                pass
            messages.success(request, "Your report has been submitted. Our admin team will review it shortly.")
            return redirect('runningprojects')

        context = {
            'name': homeowner.name,
            'homeownerid': homeownerid,
            'project': project,
            'reported_user': project.contractor,
            'reason_choices': Report.REASON_CHOICES,
        }
        return render(request, 'reportcontractor.html', context)







