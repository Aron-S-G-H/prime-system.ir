from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from core.mixins import TimeStampMixin, SeoMixin
from django.utils.text import slugify
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from core.fields.model_fields import ImageModelField, TitleModelField, SlugModelField, EditorModelField, CreatedAtModelField
from django.db.models import Q


class BlogCategory(models.Model):
    title = TitleModelField()
    english_title = TitleModelField(verbose_name=_("english title"))
    slug = SlugModelField()

    class Meta:
        verbose_name = _("blog category")
        verbose_name_plural = _("blog categories")

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.english_title)
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = (set(kwargs["update_fields"]) | {"slug"})
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.title


class BlogTag(models.Model):
    title = TitleModelField(max_length=50)
    english_title = TitleModelField(max_length=50, verbose_name=_("english name"))
    slug = SlugModelField(max_length=64)

    class Meta:
        verbose_name = _("blog tag")
        verbose_name_plural = _("blog tags")

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.english_title)
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = (set(kwargs["update_fields"]) | {"slug"})
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.title


class BlogPost(TimeStampMixin, SeoMixin):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='blogs',
        verbose_name=_("author"),
    )
    category = models.ForeignKey(
        BlogCategory,
        verbose_name=_("category"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="blogs",
    )
    title = TitleModelField(max_length=255)
    english_title = TitleModelField(max_length=255, verbose_name=_("english title"))
    content = EditorModelField()
    tags = models.ManyToManyField(
        BlogTag,
        related_name='blogs',
        verbose_name=_("tags"),
    )
    is_published = models.BooleanField(
        default=False,
        verbose_name=_("published"),
    )
    slug = SlugModelField(max_length=255)

    class Meta:
        verbose_name = _("blog post")
        verbose_name_plural = _("blog posts")
        indexes = [
            models.Index(
                fields=["is_published", "-created_at"],
                name="blog_published_created_idx",
            ),
        ]

    def get_absolute_url(self):
        return reverse('blog:detail', kwargs={'slug': self.slug})

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.english_title)
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = (set(kwargs["update_fields"]) | {"slug"})
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.title


class BlogCoverImage(models.Model):
    blog = models.OneToOneField(
        BlogPost,
        verbose_name=_("blog post"),
        on_delete=models.CASCADE,
        related_name="cover_image",
    )
    image = ImageModelField(
        upload_to='blog_cover_images',
        verbose_name=_('image'),
        help_text=_("image resolution 822 × 522 pixels"),
    )

    class Meta:
        verbose_name = _("blog cover image")
        verbose_name_plural = _("blog cover images")

    def __str__(self) -> str:
        return f"{self.blog.title} - cover image"


class BlogComment(models.Model):
    blog = models.ForeignKey(
        BlogPost,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name=_("blog post"),
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("user"),
        on_delete=models.SET_NULL,
        related_name="blog_comments",
        null=True,
        blank=True,
    )
    comment = models.TextField(
        verbose_name=_("comment"),
    )
    rating = models.PositiveSmallIntegerField(
        verbose_name=_("rating"),
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
    )
    created_at = CreatedAtModelField()

    class Meta:
        verbose_name = _("blog comment")
        verbose_name_plural = _("blog comments")
        constraints = [
            models.CheckConstraint(
                condition=(Q(rating__gte=0) & Q(rating__lte=5)),
                name="blog_comment_rating_0_5",
            ),
        ]

    def __str__(self) -> str:
        author = self.user or _("Deleted user")
        return f"{author} - {self.comment[:40]}"