from django.urls import path

from .api import (
    KnowledgeCategoryListView,
    KnowledgeDetailView,
    KnowledgeListView,
    KnowledgeTagListView,
)

urlpatterns = [
    path("", KnowledgeListView.as_view(), name="knowledge-list"),
    path("categories/", KnowledgeCategoryListView.as_view(), name="knowledge-categories"),
    path("tags/", KnowledgeTagListView.as_view(), name="knowledge-tags"),
    path("<slug:slug>/", KnowledgeDetailView.as_view(), name="knowledge-detail"),
]
