from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from feeds.models import Article, Category
from .forms import BookmarkForm
from .models import Bookmark

PAGE_SIZE = 10


def _safe_next(request, default):
    nxt = request.POST.get('next') or request.GET.get('next')
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return nxt
    return default


@login_required
@require_POST
def add_bookmark(request, article_id):
    """Create: save an article (BR-03: only once per user)."""
    article = get_object_or_404(Article, pk=article_id)
    with transaction.atomic():
        _, created = Bookmark.objects.get_or_create(user=request.user, article=article)
    if created:
        messages.success(request, 'Saved to your bookmarks.')
    else:
        messages.info(request, 'You already bookmarked this article.')
    return redirect(_safe_next(request, 'article_list'))


@login_required
def my_bookmarks(request):
    """Read: only the logged-in user's bookmarks, with search, category filter and pagination."""
    qs = Bookmark.objects.filter(user=request.user).select_related(
        'article', 'article__outlet', 'article__category', 'category'
    )
    q = request.GET.get('q', '').strip()
    category = request.GET.get('category', '')
    if q:
        qs = qs.filter(Q(article__title__icontains=q) | Q(note__icontains=q))
    if category.isdigit():
        cid = int(category)
        qs = qs.filter(Q(category_id=cid) | Q(category__isnull=True, article__category_id=cid))

    page = Paginator(qs, PAGE_SIZE).get_page(request.GET.get('page'))
    params = request.GET.copy()
    params.pop('page', None)
    return render(request, 'bookmarks/my_bookmarks.html', {
        'page': page,
        'q': q,
        'category': category,
        'categories': Category.objects.all(),
        'total': Bookmark.objects.filter(user=request.user).count(),
        'querystring': params.urlencode(),
    })


@login_required
def edit_bookmark(request, bookmark_id):
    """Update: change the note and/or the category of one of your own bookmarks."""
    bookmark = get_object_or_404(
        Bookmark.objects.select_related('article', 'article__outlet', 'article__category'),
        pk=bookmark_id,
        user=request.user,
    )
    form = BookmarkForm(request.POST or None, instance=bookmark)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            form.save()
        messages.success(request, 'Bookmark updated.')
        return redirect(_safe_next(request, 'my_bookmarks'))
    return render(request, 'bookmarks/bookmark_edit.html', {
        'form': form,
        'bookmark': bookmark,
        'next': request.GET.get('next', ''),
    })


@login_required
@require_POST
def delete_bookmark(request, bookmark_id):
    """Delete: owners (and admins) may remove a bookmark."""
    bookmark = get_object_or_404(Bookmark, pk=bookmark_id)
    if request.user == bookmark.user or request.user.role == 'admin':
        with transaction.atomic():
            bookmark.delete()
        messages.success(request, 'Bookmark removed.')
    else:
        messages.error(request, 'You do not have permission to delete this.')
    return redirect(_safe_next(request, 'my_bookmarks'))