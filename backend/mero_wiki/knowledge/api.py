import re

from django.db.models import Q, TextField
from django.http import Http404
from django.utils.html import escape
from django.db.models.functions import Cast
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination
from taggit.models import Tag
from wagtail.models import Page
from wagtail.rich_text import expand_db_html

from .models import KnowledgeCategory, KnowledgePage, TaggedKnowledgePage


PAGE_LINK_PATTERN = re.compile(r"<a\b(?P<attrs>[^>]*)>", re.IGNORECASE)
PAGE_LINK_TYPE_PATTERN = re.compile(r'\blinktype=(["\'])page\1', re.IGNORECASE)
PAGE_ID_PATTERN = re.compile(r'\bid=(["\'])(\d+)\1', re.IGNORECASE)


class KnowledgePagination(PageNumberPagination):
    page_size = 9
    page_size_query_param = "page_size"
    max_page_size = 30


def _absolute_url(request, url):
    return request.build_absolute_uri(url) if url else None


def _published_internal_links(raw_html):
    page_ids = {
        int(match.group(2))
        for attrs in PAGE_LINK_PATTERN.findall(raw_html)
        if PAGE_LINK_TYPE_PATTERN.search(attrs)
        for match in [PAGE_ID_PATTERN.search(attrs)]
        if match
    }
    if not page_ids:
        return raw_html

    pages = {
        page.pk: page
        for page in KnowledgePage.objects.live().public().filter(pk__in=page_ids)
    }

    def replace_link(match):
        attrs = match.group("attrs")
        if not PAGE_LINK_TYPE_PATTERN.search(attrs):
            return match.group(0)

        page_id_match = PAGE_ID_PATTERN.search(attrs)
        page = pages.get(int(page_id_match.group(2))) if page_id_match else None
        attrs = PAGE_LINK_TYPE_PATTERN.sub("", attrs)
        attrs = PAGE_ID_PATTERN.sub("", attrs)

        if page:
            attrs = re.sub(r"\bhref=(['\"]).*?\1", "", attrs, flags=re.IGNORECASE)
            attrs = f'{attrs} href="/knowledge/{escape(page.slug)}"'

        return f"<a{attrs}>"

    return PAGE_LINK_PATTERN.sub(replace_link, raw_html)


def _serialize_rich_text(value):
    raw_html = getattr(value, "source", str(value))
    return str(expand_db_html(_published_internal_links(raw_html)))


def _serialize_image(image, request, *, filter_spec="max-1200x900", alt_text=""):
    if not image:
        return None

    rendition = image.get_rendition(filter_spec)
    return {
        "id": image.pk,
        "url": _absolute_url(request, rendition.url),
        "alt": alt_text or image.title,
        "width": rendition.width,
        "height": rendition.height,
    }


def _serialize_related_page(page):
    if not isinstance(page, KnowledgePage) or not page.live:
        return None
    return {"title": page.title, "slug": page.slug, "url": f"/knowledge/{page.slug}"}


def _serialize_block(block, request):
    value = block.value

    if block.block_type in {"paragraph"}:
        return {"type": block.block_type, "value": _serialize_rich_text(value)}
    if block.block_type == "heading":
        return {"type": "heading", "value": dict(value)}
    if block.block_type == "list":
        return {"type": "list", "value": list(value)}
    if block.block_type == "image":
        image = _serialize_image(
            value["image"],
            request,
            alt_text=value["alt_text"],
        )
        return {
            "type": "image",
            "value": {
                **(image or {}),
                "caption": value["caption"],
            },
        }
    if block.block_type == "quote":
        return {
            "type": "quote",
            "value": {
                "text": _serialize_rich_text(value["text"]),
                "attribution": value["attribution"],
            },
        }
    if block.block_type == "table":
        return {
            "type": "table",
            "value": {
                "headers": list(value["headers"]),
                "rows": [list(row) for row in value["rows"]],
            },
        }
    if block.block_type == "reference":
        return {
            "type": "reference",
            "value": {
                "label": value["label"],
                "url": value["url"],
                "details": _serialize_rich_text(value["details"]),
            },
        }
    if block.block_type == "related_articles":
        related = [
            serialized
            for page in value
            if (serialized := _serialize_related_page(page))
        ]
        return {"type": "related_articles", "value": related}

    return {"type": block.block_type, "value": str(value)}


def _serialize_information_panel(page, request):
    fields = []
    for block in page.information_panel:
        value = block.value
        image = _serialize_image(
            value["image"],
            request,
            filter_spec="max-500x500",
            alt_text=value["image_alt_text"],
        )
        fields.append(
            {
                "label": value["label"],
                "value": value["value"],
                "link": value["link"],
                "image": image,
            }
        )
    return fields


def serialize_article(page, request, *, include_body=True):
    featured_image = _serialize_image(
        page.featured_image,
        request,
        filter_spec="fill-800x520",
        alt_text=page.featured_image_alt,
    )
    publication_date = page.publication_date or (
        page.first_published_at.date() if page.first_published_at else None
    )
    author_name = getattr(page.author, "full_name", "") if page.author else ""

    data = {
        "title": page.title,
        "slug": page.slug,
        "subtitle": page.subtitle,
        "featured_image": featured_image,
        "image_caption": page.image_caption,
        "information_panel": _serialize_information_panel(page, request),
        "categories": [
            {"name": category.name, "slug": category.slug}
            for category in page.categories.all()
        ],
        "tags": [{"name": tag.name, "slug": tag.slug} for tag in page.tags.all()],
        "author": {"name": author_name} if author_name else None,
        "publication_date": publication_date.isoformat() if publication_date else None,
        "updated_at": (
            page.last_updated_at.isoformat() if page.last_updated_at else None
        ),
        "seo": {
            "title": page.seo_title or page.title,
            "description": page.search_description or page.subtitle,
        },
        "featured": page.featured,
    }

    if include_body:
        data["body"] = [_serialize_block(block, request) for block in page.body]
        data["related_articles"] = [
            article
            for block in data["body"]
            if block["type"] == "related_articles"
            for article in block["value"]
        ]

    return data


class KnowledgeListView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        queryset = (
            KnowledgePage.objects.live()
            .public()
            .select_related("featured_image", "author")
            .prefetch_related("categories", "tags")
            .order_by("-publication_date", "-first_published_at")
        )

        search = request.query_params.get("search", "").strip()
        category = request.query_params.get("category", "").strip()
        tag = request.query_params.get("tag", "").strip()
        featured = request.query_params.get("featured")

        if category:
            queryset = queryset.filter(categories__slug=category)
        if tag:
            queryset = queryset.filter(tags__slug=tag)
        if featured in {"true", "false"}:
            queryset = queryset.filter(featured=(featured == "true"))
        if search:
            queryset = queryset.annotate(
                searchable_body=Cast("body", output_field=TextField())
            ).filter(
                Q(title__icontains=search)
                | Q(subtitle__icontains=search)
                | Q(searchable_body__icontains=search)
            )

        paginator = KnowledgePagination()
        page = paginator.paginate_queryset(queryset.distinct(), request, view=self)
        results = [serialize_article(article, request, include_body=False) for article in page]
        return paginator.get_paginated_response(results)


class KnowledgeDetailView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, slug):
        page = (
            KnowledgePage.objects.live()
            .public()
            .select_related("featured_image", "author")
            .prefetch_related("categories", "tags")
            .filter(slug=slug)
            .first()
        )
        if page is None:
            raise Http404("Article not found")
        return Response(serialize_article(page, request))


class KnowledgeCategoryListView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        categories = (
            KnowledgeCategory.objects.filter(articles__live=True)
            .distinct()
            .order_by("name")
        )
        return Response(
            [{"name": category.name, "slug": category.slug} for category in categories]
        )


class KnowledgeTagListView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        tags = (
            TaggedKnowledgePage.objects.filter(content_object__live=True)
            .select_related("tag")
            .values("tag__name", "tag__slug")
            .distinct()
            .order_by("tag__name")
        )
        return Response(
            [{"name": tag["tag__name"], "slug": tag["tag__slug"]} for tag in tags]
        )
