"""
URL configuration for SBH project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from mainapp import views

from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.index, name='index'),
    path('about/', views.about, name='about'),
    path('project/', views.project, name='project'),
    path('service/', views.service, name='service'),
    path('contact/', views.contact, name='contact'),
    path('submit-feedback/', views.submit_feedback, name='submit_feedback'),
    path('devolop/', views.devolop, name= 'devolop'),
    path('adminlogin/', views.adminlogin, name='adminlogin'),
    path('adminapp/',include('adminapp.adminappurls')),
    path('homeownerapp/',include('homeownerapp.hurls')),
    path('contractorapp/',include('contractorapp.curls')),

    path('login/', views.login, name='login'),
    path('register/',views.register, name='register'),
    path('verify-register-otp/', views.verify_register_otp, name='verify_register_otp'),
    path('resend-register-otp/', views.resend_register_otp, name='resend_register_otp'),
    path('verify-login-otp/', views.verify_login_otp, name='verify_login_otp'),
    path('resend-login-otp/', views.resend_login_otp, name='resend_login_otp'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('verify-reset-otp/', views.verify_reset_otp, name='verify_reset_otp'),
    path('resend-reset-otp/', views.resend_reset_otp, name='resend_reset_otp'),
    path('reset-password/', views.reset_password, name='reset_password'),
    path('fotos/',views.fotos, name='fotos'),
    path('adminchangepass/',views.adminchangepass, name='adminchangepass'),
    path('detail/',views.detail, name='detail'),
    path('detail2/',views.detail2, name='detail2'),
    path('detail3/',views.detail3, name='detail3'),
    path('detail4/',views.detail4, name='detail4'),
    path('detail5/',views.detail5, name='detail5'),
    path('detail6/',views.detail6, name='detail6'),
    path('green/',views.green, name='green'),
    
    
      

]

urlpatterns +=static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
