from datetime import datetime, timezone as dt_timezone
from django.db import transaction
import feedparser
from django.core.management.base import BaseCommand
from django.utils import timezone

from feeds.categorizer import DEFAULT_CATEGORIES, guess_category
from feeds.models import Article, Category, NewsOutlet
from feeds.text import strip_tags


class Command(BaseCommand):
    help = 'Fetches RSS feeds from active News Outlets and saves them to the database'

    def handle(self, *args, **kwargs):
        outlets = NewsOutlet.objects.filter(is_active=True)

        if not outlets.exists():
            self.stdout.write(self.style.WARNING('No active news outlets found. Add some in the admin panel.'))
            return

        for outlet in outlets:
            self.stdout.write(f"Fetching feed for {outlet.outlet_name}...")
            feed = feedparser.parse(outlet.feed_url)

            if getattr(feed, 'bozo', False) and not getattr(feed, 'entries', None):
                self.stdout.write(
                    self.style.ERROR(f"Failed to parse feed for {outlet.outlet_name}. Error: {feed.bozo_exception}")
                )
                continue

            articles_added = 0

            for entry in feed.entries:
                link = (getattr(entry, 'link', '') or '').strip()
                title = strip_tags(getattr(entry, 'title', '') or '').strip()[:255]
                if not link or not title:
                    continue

                published_date = timezone.now()
                if getattr(entry, 'published_parsed', None):
                    published_date = datetime(*entry.published_parsed[:6], tzinfo=dt_timezone.utc)
                elif getattr(entry, 'updated_parsed', None):
                    published_date = datetime(*entry.updated_parsed[:6], tzinfo=dt_timezone.utc)

                raw_summary = getattr(entry, 'summary', '') or getattr(entry, 'description', '') or ''
                clean_summary = strip_tags(raw_summary)

                tags = [
                    t.get('term', '')
                    for t in getattr(entry, 'tags', []) or []
                    if isinstance(t, dict)
                ]
                category_name = guess_category(title, clean_summary, tags=tags)
                with transaction.atomic():
                    category_obj, _ = Category.objects.get_or_create(
                        category_name=category_name,
                        defaults={'description': DEFAULT_CATEGORIES.get(category_name, '')},
                    )

                    _, created = Article.objects.get_or_create(
                        article_url=link,
                        defaults={
                            'title': title,
                            'summary': clean_summary,
                            'published_at': published_date,
                            'outlet': outlet,
                            'category': category_obj,
                        },
                    )

                if created:
                    articles_added += 1

            self.stdout.write(
                self.style.SUCCESS(f"Successfully added {articles_added} new articles from {outlet.outlet_name}.")
            )

        self.stdout.write(self.style.SUCCESS('Finished fetching all feeds.'))