from django.contrib import admin
from django.shortcuts import render
from django.urls import path, include


def custom_404(request, exception):
    return render(request, 'error/404.html', status=404)


def custom_500(request):
    return render(request, 'error/500.html', status=500)


handler404 = custom_404
handler500 = custom_500

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('accounts/', include('django.contrib.auth.urls')),
    path('', include('dashboard.urls')),
    path('', include('feeds.urls')),
    path('', include('bookmarks.urls')),
]