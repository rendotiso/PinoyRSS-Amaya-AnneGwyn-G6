from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser
from feeds.categorizer import guess_category
from feeds.models import Article, Category, NewsOutlet
from feeds.text import sanitize_html, strip_tags


class FeedsTests(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(
            username='reader', email='reader@example.com', password='StrongPassword123!'
        )
        self.outlet = NewsOutlet.objects.create(
            outlet_name='Philippine Daily Inquirer',
            feed_url='https://newsinfo.inquirer.net/feed',
            country='Philippines',
            is_active=True,
        )
        self.politics = Category.objects.create(category_name='Politics')
        self.sports = Category.objects.create(category_name='Sports')

        now = timezone.now()
        self.art1 = Article.objects.create(
            title='Senate passes new infrastructure bill',
            article_url='https://newsinfo.inquirer.net/1',
            summary='Lawmakers approved the measure.',
            published_at=now,
            outlet=self.outlet,
            category=self.politics,
        )
        self.art2 = Article.objects.create(
            title='Gilas Pilipinas wins qualifier match',
            article_url='https://newsinfo.inquirer.net/2',
            summary='Basketball team advances.',
            published_at=now - timedelta(days=3),
            outlet=self.outlet,
            category=self.sports,
        )

    def test_br05_outlet_country_constraint(self):
        with self.assertRaises(IntegrityError):
            NewsOutlet.objects.create(
                outlet_name='Foreign News',
                feed_url='https://example.com/rss',
                country='United States',
            )

    def test_categorizer_tags_and_keywords(self):
        self.assertEqual(guess_category('Random headline', tags=['Sports']), 'Sports')
        self.assertEqual(guess_category('Malacañang issues executive order'), 'Politics')
        self.assertEqual(guess_category('PAGASA warns of incoming typhoon'), 'Weather')
        self.assertEqual(guess_category('Unrelated everyday notice'), 'General')

    def test_html_sanitizer_strips_scripts_and_tags(self):
        dirty = '<p>Hello <b>world</b></p><script>alert(1)</script>'
        self.assertEqual(sanitize_html(dirty), '<p>Hello <b>world</b></p>')
        self.assertEqual(strip_tags(dirty), 'Hello worldalert(1)')

    @patch('feeds.management.commands.fetch_rss.urlopen')
    @patch('feeds.management.commands.fetch_rss.feedparser.parse')
    def test_fetch_rss_command_categorizes_and_deduplicates(self, mock_parse, mock_urlopen):
        mock_urlopen.return_value.__enter__.return_value.read.return_value = b'<rss></rss>'
        mock_parse.return_value = SimpleNamespace(
            bozo=False,
            entries=[
                SimpleNamespace(
                    title='<b>BSP</b> holds interest rates steady',
                    link='https://newsinfo.inquirer.net/100?utm_source=rss',
                    summary='<p>Bangko Sentral keeps policy rate unchanged.</p>',
                    published_parsed=(2026, 12, 1, 8, 0, 0, 0, 0, 0),
                    tags=[],
                )
            ],
        )
        call_command('fetch_rss')
        call_command('fetch_rss')

        fetched = Article.objects.get(article_url='https://newsinfo.inquirer.net/100')
        self.assertEqual(fetched.title, 'BSP holds interest rates steady')
        self.assertEqual(fetched.summary, 'Bangko Sentral keeps policy rate unchanged.')
        self.assertEqual(fetched.category.category_name, 'Business')
        self.assertEqual(Article.objects.filter(article_url='https://newsinfo.inquirer.net/100').count(), 1)

    def test_article_list_filters_and_pagination_edge_cases(self):
        self.client.force_login(self.user)

        resp = self.client.get(reverse('article_list'), {'q': 'Senate', 'category': str(self.politics.id)})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(list(resp.context['articles']), [self.art1])

        bad_params = self.client.get(reverse('article_list'), {'outlet': 'abc', 'category': 'xyz', 'page': '999'})
        self.assertEqual(bad_params.status_code, 200)

    @patch('feeds.views.fetch_article_html', return_value='<p>Full article body text.</p>')
    def test_article_detail_fetches_content_once_and_404s_on_missing(self, mock_fetch):
        self.client.force_login(self.user)

        resp = self.client.get(reverse('article_detail', args=[self.art1.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Full article body text.')
        self.assertEqual(mock_fetch.call_count, 1)

        self.client.get(reverse('article_detail', args=[self.art1.id]))
        self.assertEqual(mock_fetch.call_count, 1)

        missing = self.client.get(reverse('article_detail', args=[99999]))
        self.assertEqual(missing.status_code, 404)