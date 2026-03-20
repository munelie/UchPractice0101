from django.urls import path
from . import views

urlpatterns = [
    path('', views.calculator_view, name='calculator'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('history/', views.history_view, name='history'),
    path('calculation/<int:calc_id>/', views.calculation_detail_view, name='calculation_detail'),
    path('favorite/add/<int:calc_id>/', views.add_favorite_view, name='add_favorite'),
    path('favorite/remove/<int:calc_id>/', views.remove_favorite_view, name='remove_favorite'),
    path('calculation/delete/<int:calc_id>/', views.delete_calculation_view, name='delete_calculation'),
    path('export/pdf/<int:calc_id>/', views.export_pdf_view, name='export_pdf'),
    path('export/excel/<int:calc_id>/', views.export_excel_view, name='export_excel'),
    path('admin-panel/', views.admin_panel_view, name='admin_panel'),
    path('admin-panel/users/', views.manage_users_view, name='manage_users'),
    path('admin-panel/users/create/', views.create_user_view, name='create_user'),
    path('admin-panel/users/edit/<int:user_id>/', views.edit_user_view, name='edit_user'),
    path('admin-panel/users/delete/<int:user_id>/', views.delete_user_view, name='delete_user'),
    path('admin-panel/settings/', views.system_settings_view, name='system_settings'),
    path('admin-panel/logs/', views.audit_logs_view, name='audit_logs'),
]