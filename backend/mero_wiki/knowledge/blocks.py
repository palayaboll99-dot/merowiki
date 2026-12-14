from wagtail import blocks
from wagtail.images.blocks import ImageChooserBlock


class HeadingBlock(blocks.StructBlock):
    text = blocks.CharBlock(max_length=255)
    level = blocks.ChoiceBlock(
        choices=[
            ("h2", "Heading 2"),
            ("h3", "Heading 3"),
            ("h4", "Heading 4"),
        ],
        default="h2",
    )


class ArticleImageBlock(blocks.StructBlock):
    image = ImageChooserBlock()
    alt_text = blocks.CharBlock(max_length=255)
    caption = blocks.CharBlock(max_length=500, required=False)


class QuoteBlock(blocks.StructBlock):
    text = blocks.RichTextBlock(features=["bold", "italic", "link"])
    attribution = blocks.CharBlock(max_length=255, required=False)


class TableBlock(blocks.StructBlock):
    headers = blocks.ListBlock(blocks.CharBlock(max_length=255), required=False)
    rows = blocks.ListBlock(
        blocks.ListBlock(blocks.CharBlock(max_length=2000), min_num=1)
    )


class ReferenceBlock(blocks.StructBlock):
    label = blocks.CharBlock(max_length=255)
    url = blocks.URLBlock(required=False)
    details = blocks.RichTextBlock(features=["bold", "italic", "link"], required=False)


class InformationFieldBlock(blocks.StructBlock):
    label = blocks.CharBlock(max_length=100)
    value = blocks.CharBlock(max_length=1000, required=False)
    link = blocks.URLBlock(required=False)
    image = ImageChooserBlock(required=False)
    image_alt_text = blocks.CharBlock(max_length=255, required=False)


ARTICLE_BLOCKS = [
    (
        "paragraph",
        blocks.RichTextBlock(
            features=[
                "h2",
                "h3",
                "h4",
                "bold",
                "italic",
                "ol",
                "ul",
                "link",
                "document-link",
            ]
        ),
    ),
    ("heading", HeadingBlock()),
    ("list", blocks.ListBlock(blocks.CharBlock(max_length=2000))),
    ("image", ArticleImageBlock()),
    ("quote", QuoteBlock()),
    ("table", TableBlock()),
    ("reference", ReferenceBlock()),
    (
        "related_articles",
        blocks.ListBlock(
            blocks.PageChooserBlock(page_type="knowledge.KnowledgePage"),
            max_num=8,
        ),
    ),
]

INFORMATION_PANEL_BLOCKS = [("field", InformationFieldBlock())]
