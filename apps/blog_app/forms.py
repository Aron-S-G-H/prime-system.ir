from django import forms
from django.utils.translation import gettext_lazy as _
from .models import BlogComment


class BlogCommentForm(forms.ModelForm):
    rating = forms.IntegerField(
        label=_("rating"),
        required=False,
        initial=0,
        min_value=0,
        max_value=5,
    )
    class Meta:
        model = BlogComment
        fields = ("comment", "rating")
        widgets = {
            "comment": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 5,
                    "placeholder": _("write your comment..."),
                }
            ),
        }

    def clean_rating(self):
        rating = self.cleaned_data.get("rating")
        return 0 if rating is None else rating

    def clean_comment(self):
        comment = self.cleaned_data.get("comment", "").strip()
        if not comment:
            raise forms.ValidationError(_("Comment text is required."))
        return comment