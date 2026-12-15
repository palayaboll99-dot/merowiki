from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from rest_framework.test import APIClient
from wagtail.models import Page

from .models import KnowledgeCategory, KnowledgePage


class KnowledgeApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email="knowledge-reader@example.com",
            full_name="Knowledge Reader",
            tc=True,
            password="StrongPass1",
        )
        self.client.force_authenticate(user=self.user)
        self.root = Page.get_first_root_node()
        self.category = KnowledgeCategory.objects.create(
            name="Cinema",
            description="Cinema articles",
        )

    def create_article(self, title, slug, *, body=None, published=True, categories=()):
        page = KnowledgePage(
            title=title,
            slug=slug,
            subtitle=f"About {title}",
            body=body or [],
            live=False,
        )
        self.root.add_child(instance=page)
        if categories:
            page.categories.add(*categories)
        if published:
            page.save_revision().publish()
        else:
            page.save_revision()
        return page

    def test_preview_handles_missing_last_updated_at(self):
        article = self.create_article(
            "Draft preview",
            "draft-preview",
            published=False,
        )
        article.last_updated_at = None

        response = article.serve_preview(RequestFactory().get("/"), "")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<h1>Draft preview</h1>")

    def test_authenticated_list_returns_published_articles_and_pagination(self):
        article = self.create_article(
            "A published article",
            "published-article",
            body=[("paragraph", "<p>Public content</p>")],
            categories=[self.category],
        )
        self.create_article(
            "A second published article",
            "second-article",
            categories=[self.category],
        )
        self.create_article("A draft article", "draft-article", published=False)

        response = self.client.get("/knowledge/?page_size=1")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)
        self.assertIsNotNone(response.data["next"])
        self.assertEqual(response.data["results"][0]["slug"], "second-article")
        self.assertEqual(
            response.data["results"][0]["categories"],
            [{"name": "Cinema", "slug": "cinema"}],
        )

    def test_knowledge_endpoints_require_authentication(self):
        client = APIClient()
        for path in (
            "/knowledge/",
            "/knowledge/categories/",
            "/knowledge/tags/",
            "/knowledge/article/",
        ):
            with self.subTest(path=path):
                response = client.get(path)
                self.assertEqual(response.status_code, 401)

    def test_detail_expands_internal_article_links_for_react(self):
        linked_article = self.create_article("Linked article", "linked-article")
        source = self.create_article(
            "Source article",
            "source-article",
            body=[
                (
                    "paragraph",
                    f'<p>Read <a linktype="page" id="{linked_article.pk}">this article</a>.</p>',
                )
            ],
        )

        response = self.client.get(f"/knowledge/{source.slug}/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'href="/knowledge/linked-article"',
            response.data["body"][0]["value"],
        )

    def test_draft_articles_are_not_publicly_retrievable(self):
        self.create_article("Unpublished article", "unpublished-article", published=False)

        list_response = self.client.get("/knowledge/")
        detail_response = self.client.get("/knowledge/unpublished-article/")

        self.assertEqual(list_response.data["count"], 0)
        self.assertEqual(detail_response.status_code, 404)

    def test_search_and_category_filters_are_applied(self):
        self.create_article(
            "Shah Rukh Khan",
            "shah-rukh-khan",
            body=[("paragraph", "<p>Hindi cinema and acting</p>")],
            categories=[self.category],
        )
        self.create_article("Other topic", "other-topic")

        response = self.client.get(
            "/knowledge/",
            {"search": "Shah Rukh Khan", "category": "cinema"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["slug"] for item in response.data["results"]], ["shah-rukh-khan"])

    def test_cms_admin_route_is_available(self):
        response = self.client.get("/cms/")

        self.assertEqual(response.status_code, 302)
        self.assertIn("/cms/login/", response["Location"])
