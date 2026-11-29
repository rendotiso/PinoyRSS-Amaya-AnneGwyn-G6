from django.urls import path
from . import views

urlpatterns = [
    path('bookmarks/', views.my_bookmarks, name='my_bookmarks'),
    path('bookmark/add/<int:article_id>/', views.add_bookmark, name='add_bookmark'),
    path('bookmark/<int:bookmark_id>/edit/', views.edit_bookmark, name='edit_bookmark'),
    path('bookmark/delete/<int:bookmark_id>/', views.delete_bookmark, name='delete_bookmark'),
]
