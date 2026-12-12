from django.urls import path
from . import views

urlpatterns = [
    path('contractor/', views.contractordash, name='contractordash'),
    
    path('contractorchangepass/', views.contractorchangepass, name='contractorchangepass'),
    path('contractorprofile/', views.contractorprofile, name='contractorprofile'), 
    path('contractoredit/', views.contractoredit, name='contractoredit'),
    path('contractorviewprojects/', views.contractorviewprojects, name='contractorviewprojects'),
    path('applyproject/<id>', views.applyproject, name='applyproject'),
    path('contractorapplications/', views.contractorapplications, name='contractorapplications'),
    path('assignedprojects/', views.assignedprojects, name='assignedprojects'),
    path('addprogress/<id>', views.addprogress, name='addprogress'),
    path('compleat/', views.compleat, name='compleat'),
    path('contractorchat/<id>', views.contractorchat, name='contractorchat'),
    path('contractorchat-poll/<id>', views.contractorchat_poll, name='contractorchat_poll'),
    path('reporthomeowner/<id>', views.reporthomeowner, name='reporthomeowner'),

]