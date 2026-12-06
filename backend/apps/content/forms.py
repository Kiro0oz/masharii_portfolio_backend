"""Admin forms enforcing bilingual completeness and per-field RTL/LTR widgets."""

from django import forms
from tinymce.widgets import TinyMCE

from .models import Article, Book, Episode, Podcast, SharePreview


RTL_TEXT_ATTRS = {
    "dir": "rtl",
    "class": "vTextField bilingual-rtl-input",
    "style": "direction: rtl; text-align: right;",
}

RTL_TEXTAREA_ATTRS = {
    "dir": "rtl",
    "rows": 4,
    "class": "vLargeTextField bilingual-rtl-input",
    "style": "direction: rtl; text-align: right;",
}

LTR_TEXT_ATTRS = {
    "dir": "ltr",
    "class": "vTextField bilingual-ltr-input",
    "style": "direction: ltr; text-align: left;",
}

LTR_TEXTAREA_ATTRS = {
    "dir": "ltr",
    "rows": 4,
    "class": "vLargeTextField bilingual-ltr-input",
    "style": "direction: ltr; text-align: left;",
}


class PodcastAdminForm(forms.ModelForm):
    class Meta:
        model = Podcast
        fields = "__all__"
        widgets = {
            "name_ar": forms.TextInput(attrs=RTL_TEXT_ATTRS),
            "description_ar": forms.Textarea(attrs=RTL_TEXTAREA_ATTRS),
            "company_name_ar": forms.TextInput(attrs=RTL_TEXT_ATTRS),
            "director_caption_ar": forms.TextInput(attrs=RTL_TEXT_ATTRS),
            "name_en": forms.TextInput(attrs=LTR_TEXT_ATTRS),
            "description_en": forms.Textarea(attrs=LTR_TEXTAREA_ATTRS),
            "company_name_en": forms.TextInput(attrs=LTR_TEXT_ATTRS),
            "director_caption_en": forms.TextInput(attrs=LTR_TEXT_ATTRS),
        }


class EpisodeInlineForm(forms.ModelForm):
    class Meta:
        model = Episode
        fields = "__all__"
        widgets = {
            "title_ar": forms.TextInput(attrs=RTL_TEXT_ATTRS),
            "title_en": forms.TextInput(attrs=LTR_TEXT_ATTRS),
            "edition_ar": forms.TextInput(attrs=RTL_TEXT_ATTRS),
            "edition_en": forms.TextInput(attrs=LTR_TEXT_ATTRS),
            "youtube_url": forms.URLInput(
                attrs={
                    "dir": "ltr",
                    "class": "vURLField youtube-url-input",
                    "placeholder": "https://www.youtube.com/watch?v=...",
                }
            ),
        }


class ArticleAdminForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = "__all__"
        widgets = {
            "title_ar": forms.TextInput(attrs=RTL_TEXT_ATTRS),
            "excerpt_ar": forms.Textarea(attrs=RTL_TEXTAREA_ATTRS),
            "body_ar": TinyMCE(
                attrs={"cols": 80, "rows": 20, "dir": "rtl"},
                mce_attrs={
                    "directionality": "rtl",
                    "content_style": (
                        "body { direction: rtl; text-align: right; "
                        "font-family: 'Segoe UI', Tahoma, Arial, sans-serif; "
                        "font-size: 16px; line-height: 1.9; color: #1f1f23; padding: 10px 14px; }"
                    ),
                },
            ),
            "title_en": forms.TextInput(attrs=LTR_TEXT_ATTRS),
            "excerpt_en": forms.Textarea(attrs=LTR_TEXTAREA_ATTRS),
            "body_en": TinyMCE(
                attrs={"cols": 80, "rows": 20, "dir": "ltr"},
                mce_attrs={
                    "directionality": "ltr",
                    "content_style": (
                        "body { direction: ltr; text-align: left; "
                        "font-family: 'Segoe UI', Arial, sans-serif; "
                        "font-size: 16px; line-height: 1.85; color: #1f1f23; padding: 10px 14px; }"
                    ),
                },
            ),
        }


class BookAdminForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = "__all__"
        widgets = {
            "title_ar": forms.TextInput(attrs=RTL_TEXT_ATTRS),
            "subtitle_ar": forms.TextInput(attrs=RTL_TEXT_ATTRS),
            "title_en": forms.TextInput(attrs=LTR_TEXT_ATTRS),
            "subtitle_en": forms.TextInput(attrs=LTR_TEXT_ATTRS),
        }


class SharePreviewAdminForm(forms.ModelForm):
    class Meta:
        model = SharePreview
        fields = "__all__"
        widgets = {
            "title_ar": forms.TextInput(attrs=RTL_TEXT_ATTRS),
            "description_ar": forms.Textarea(attrs=RTL_TEXTAREA_ATTRS),
            "title_en": forms.TextInput(attrs=LTR_TEXT_ATTRS),
            "description_en": forms.Textarea(attrs=LTR_TEXTAREA_ATTRS),
        }
