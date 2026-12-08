from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('admin-panel/', views.admin_panel_view, name='admin_panel'),
    path('admin-panel/fetch-rss/', views.trigger_fetch_rss_view, name='trigger_fetch_rss'),
]