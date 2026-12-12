from django.urls import path
from . import views

urlpatterns =[

path('homeownerdash/',views.homeownerdash, name='homeownerdash'),
path('homeownerlogout/',views.homeownerlogout, name='homeownerlogout'),
path('homeownerchangepass/',views.homeownerchangepass, name='homeownerchangepass'),
path('homeownerprofile/',views.homeownerprofile, name='homeownerprofile'),
path('homeowneredit/',views.homeowneredit, name='homeowneredit'),
path('addproject/',views.addproject,name='addproject'),
path('homeownerviewprojects/',views.homeownerviewprojects,name='homeownerviewprojects'),
path('homeownerviewapplications/<id>',views.homeownerviewapplications,name='homeownerviewapplications'),
path('rejectapp/<id>',views.rejectapp,name='rejectapp'),
path('approveapp/<id>',views.approveapp,name='approveapp'),
path('runningprojects/',views.runningprojects,name='runningprojects'),
path('viewupdates/<id>',views.viewupdates,name='viewupdates'),
path('homeownercompleatedprojects',views.homeownercompleatedprojects,name='homeownercompleatedprojects'),
path('addfeedback/<id>',views.addfeedback,name='addfeedback'),
path('homeownerchat/<id>',views.homeownerchat,name='homeownerchat'),
path('homeownerchat-poll/<id>',views.homeownerchat_poll,name='homeownerchat_poll'),
path('reportcontractor/<id>',views.reportcontractor,name='reportcontractor'),


]