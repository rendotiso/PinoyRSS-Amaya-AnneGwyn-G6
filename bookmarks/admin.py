from django.contrib import admin
from .models import Bookmark


@admin.register(Bookmark)
class BookmarkAdmin(admin.ModelAdmin):
    list_display = ('user', 'article', 'category', 'bookmarked_at')
    list_filter = ('category',)
    search_fields = ('user__username', 'article__title', 'note')
