from datetime import timedelta
from io import StringIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.db.models import Count
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from bookmarks.models import Bookmark
from feeds.models import Article, Category, NewsOutlet
from feeds.views import attach_bookmarks


def _is_admin(user):
    return user.is_staff or user.role == 'admin'


@login_required
def dashboard_view(request):
    since = timezone.now() - timedelta(days=1)
    latest = attach_bookmarks(request.user, Article.objects.select_related('outlet', 'category')[:6])
    return render(request, 'dashboard/home.html', {
        'is_admin': _is_admin(request.user),
        'latest': latest,
        'bookmark_count': Bookmark.objects.filter(user=request.user).count(),
        'today_count': Article.objects.filter(published_at__gte=since).count(),
        'outlet_count': NewsOutlet.objects.filter(is_active=True).count(),
        'categories': Category.objects.annotate(n=Count('articles')).filter(n__gt=0).order_by('-n')[:8],
        'recent_bookmarks': Bookmark.objects.filter(user=request.user)
                                    .select_related('article', 'article__outlet')[:3],
    })


@login_required
def admin_panel_view(request):
    if not _is_admin(request.user):
        raise PermissionDenied
    return render(request, 'dashboard/admin_panel.html', {
        'outlets': NewsOutlet.objects.annotate(n=Count('articles')),
        'article_total': Article.objects.count(),
        'user_total': request.user.__class__.objects.count(),
        'category_total': Category.objects.count(),
    })


@login_required
@require_POST
def trigger_fetch_rss_view(request):
    if not _is_admin(request.user):
        raise PermissionDenied
    out = StringIO()
    try:
        call_command('fetch_rss', stdout=out)
        messages.success(request, 'RSS feeds fetched successfully.')
    except Exception as exc:
        messages.error(request, f'RSS fetch failed: {exc}')
    return redirect('admin_panel')