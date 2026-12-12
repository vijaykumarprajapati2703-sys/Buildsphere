from django.urls import path
from.import views

urlpatterns = [

        path('adminapp/', views.admindash,name='admindash'),
        path('adminlogout/', views.adminlogout, name='adminlogout'),
        path('viewenq/', views.viewenq, name='viewenq'),
        path('delenq/<id>', views.delenq, name='delenq'),
        path('viewfeedback/', views.viewfeedback, name='viewfeedback'),
        path('delfeedback/<id>', views.delfeedback, name='delfeedback'),
        path('changepass/',views.changepass, name='changepass'),
        path('managecontractors/',views.managecontractors, name='managecontractors'),
        path('kali/', views.kali, name='kali'),
        path('managehomeowners/', views.managehomeowners, name='managehomeowners'),
        path('homeowner/toggle/<int:id>/', views.toggle_homeowner_block, name='toggle_homeowner_block'),
        path('admin/contractors/', views.managecontractors, name='managecontractors'),
        path('homeowner/block/<int:id>/', views.block_homeowner, name='block_homeowner'),
        path('homeowner/unblock/<int:id>/', views.unblock_homeowner, name='unblock_homeowner'),
        path('contractor/block/<int:id>/', views.block_contractor, name='block_contractor'),
        path('contractor/unblock/<int:id>/', views.unblock_contractor, name='unblock_contractor'),
        path('homeowner/delete/<int:id>/', views.delete_homeowner, name='delete_homeowner'),
        path('contractor/delete/<int:id>/', views.delete_contractor, name='delete_contractor'),
        path('viewreports/', views.viewreports, name='viewreports'),
        path('resolvereport/<int:id>/', views.resolvereport, name='resolvereport'),

]
