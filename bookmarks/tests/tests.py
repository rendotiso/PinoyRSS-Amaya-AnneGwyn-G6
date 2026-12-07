from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser
from bookmarks.models import Bookmark
from feeds.models import Article, Category, NewsOutlet


class BookmarksTests(TestCase):
    def setUp(self):
        self.owner = CustomUser.objects.create_user(
            username='owner', email='owner@example.com', password='StrongPassword123!'
        )
        self.other = CustomUser.objects.create_user(
            username='other', email='other@example.com', password='StrongPassword123!'
        )
        self.admin = CustomUser.objects.create_user(
            username='adminuser', email='admin@example.com', password='StrongPassword123!', role='admin', is_staff=True
        )
        outlet = NewsOutlet.objects.create(outlet_name='GMA News', feed_url='https://data.gmanetwork.com/rss')
        self.cat_news = Category.objects.create(category_name='General')
        self.cat_tech = Category.objects.create(category_name='Technology')
        self.article = Article.objects.create(
            title='DOST launches new satellite',
            article_url='https://data.gmanetwork.com/1',
            summary='Space tech milestone.',
            published_at=timezone.now(),
            outlet=outlet,
            category=self.cat_news,
        )

    def test_add_bookmark_prevents_duplicates(self):
        self.client.force_login(self.owner)
        url = reverse('add_bookmark', args=[self.article.id])

        self.client.post(url)
        self.client.post(url)
        self.assertEqual(Bookmark.objects.filter(user=self.owner, article=self.article).count(), 1)

    def test_edit_bookmark_isolates_ownership(self):
        bm = Bookmark.objects.create(user=self.owner, article=self.article)
        edit_url = reverse('edit_bookmark', args=[bm.id])

        self.client.force_login(self.other)
        self.assertEqual(self.client.get(edit_url).status_code, 404)

        self.client.force_login(self.owner)
        resp = self.client.post(edit_url, {'note': 'Important science story', 'category': self.cat_tech.id})
        self.assertRedirects(resp, reverse('my_bookmarks'))
        bm.refresh_from_db()
        self.assertEqual(bm.note, 'Important science story')
        self.assertEqual(bm.display_category, self.cat_tech)

    def test_delete_bookmark_permissions(self):
        bm = Bookmark.objects.create(user=self.owner, article=self.article)
        del_url = reverse('delete_bookmark', args=[bm.id])

        self.client.force_login(self.other)
        self.client.post(del_url)
        self.assertTrue(Bookmark.objects.filter(pk=bm.id).exists())

        self.client.force_login(self.admin)
        self.client.post(del_url)
        self.assertFalse(Bookmark.objects.filter(pk=bm.id).exists())