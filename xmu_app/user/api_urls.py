from . import views, admin_views
from django.urls import path

urlpatterns = [
    path('login/', views.LoginView.as_view(), name='login'),
    path('admin/list/', admin_views.UserManagementViewSet.as_view({'get':'list'}), name='list'),
    path('admin/create/', admin_views.UserManagementViewSet.as_view({'post':'create'}), name='create'),
    path('admin/update/', admin_views.UserManagementViewSet.as_view({'post':'update'}), name='update'),
    path('admin/retrieve/', admin_views.UserManagementViewSet.as_view({'get':'retrieve'}), name='retrieve'),
    path('admin/destroy/', admin_views.UserManagementViewSet.as_view({'post':'destroy'}), name='destroy'),
    path('admin/bulk_create/', admin_views.UserManagementViewSet.as_view({'post':'bulk_create'}), name='bulk_create'),
    path('admin/reset_password/', admin_views.UserManagementViewSet.as_view({'post':'reset_password'}), name='reset_password'),
    path('admin/statistics/', admin_views.UserManagementViewSet.as_view({'get':'statistics'}), name='statistics'),
    path('admin/search/', admin_views.UserManagementViewSet.as_view({'get':'search'}), name='search'),
]