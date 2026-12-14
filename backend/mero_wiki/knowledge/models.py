from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify
from modelcluster.contrib.taggit import ClusterTaggableManager
from modelcluster.fields import ParentalKey, ParentalManyToManyField
from taggit.models import TaggedItemBase
from wagtail.admin.panels import FieldPanel, MultiFieldPanel
from wagtail.fields import StreamField
from wagtail.models import Page
from wagtail.search import index
from wagtail.snippets.models import register_snippet

from .blocks import ARTICLE_BLOCKS, INFORMATION_PANEL_BLOCKS


@register_snippet
class KnowledgeCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.CharField(max_length=300, blank=True)

    panels = [
        FieldPanel("name"),
        FieldPanel("slug"),
        FieldPanel("description"),
    ]

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "knowledge categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            self.slug = base_slug
            suffix = 2
            while KnowledgeCategory.objects.filter(slug=self.slug).exclude(pk=self.pk).exists():
                self.slug = f"{base_slug}-{suffix}"
                suffix += 1
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class TaggedKnowledgePage(TaggedItemBase):
    content_object = ParentalKey(
        "knowledge.KnowledgePage",
        related_name="tagged_items",
        on_delete=models.CASCADE,
    )


class KnowledgePage(Page):
    subtitle = models.CharField(max_length=280, blank=True)
    featured_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    featured_image_alt = models.CharField(max_length=255, blank=True)
    image_caption = models.CharField(max_length=500, blank=True)
    body = StreamField(ARTICLE_BLOCKS, blank=True, use_json_field=True)
    information_panel = StreamField(
        INFORMATION_PANEL_BLOCKS,
        blank=True,
        use_json_field=True,
    )
    categories = ParentalManyToManyField(
        KnowledgeCategory,
        blank=True,
        related_name="articles",
    )
    tags = ClusterTaggableManager(through=TaggedKnowledgePage, blank=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="knowledge_articles",
    )
    publication_date = models.DateField(default=timezone.localdate, blank=True, null=True)
    last_updated_at = models.DateTimeField(auto_now=True)
    featured = models.BooleanField(default=False)

    parent_page_types = ["wagtailcore.Page"]
    subpage_types = []

    content_panels = Page.content_panels + [
        FieldPanel("subtitle"),
        FieldPanel("featured_image"),
        FieldPanel("featured_image_alt"),
        FieldPanel("image_caption"),
        FieldPanel("body"),
        FieldPanel("information_panel"),
        FieldPanel("categories"),
        FieldPanel("tags"),
        FieldPanel("author"),
        MultiFieldPanel(
            [
                FieldPanel("publication_date"),
                FieldPanel("featured"),
            ],
            heading="Article settings",
        ),
    ]

    search_fields = Page.search_fields + [
        index.SearchField("subtitle"),
        index.SearchField("body"),
    ]

    class Meta:
        ordering = ["-publication_date", "-first_published_at"]
        verbose_name = "knowledge article"
        verbose_name_plural = "knowledge articles"

    def __str__(self):
        return self.title

    def serve_preview(self, request, mode_name):
        from django.shortcuts import render

        from .api import serialize_article

        return render(
            request,
            "knowledge/preview.html",
            {"article": serialize_article(self, request)},
        )
