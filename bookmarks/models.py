from django.conf import settings
from django.db import models

from feeds.models import Article, Category


class Bookmark(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookmarks')
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='bookmarked_by')
    note = models.TextField(blank=True, max_length=500)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name='bookmarks',
                                 help_text="Leave empty to keep the article's own category.")
    bookmarked_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'article')   
        ordering = ['-bookmarked_at']

    @property
    def display_category(self):
        return self.category or self.article.category

    def __str__(self):
        return f"{self.user.username} - {self.article.title}"
