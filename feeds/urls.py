from django.urls import path
from . import views

urlpatterns = [
    path('articles/', views.article_list, name='article_list'),
    path('articles/<int:article_id>/', views.article_detail, name='article_detail'),
    path('categories/', views.category_list, name='category_list'),
    path('cron/fetch-rss/', views.cron_fetch_rss, name='cron_fetch_rss'),
]