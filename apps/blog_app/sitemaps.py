from django.contrib.sitemaps import Sitemap
from .models import BlogPost


class BlogSiteMap(Sitemap):
    changefreq = "weekly"
    priority = 0.7
    protocol = 'https'

    def items(self):
        return BlogPost.objects.filter(is_published=True).only("slug", "update_at").order_by("-created_at")

    def lastmod(self, obj):
        return obj.update_at

    def location(self, item):
        return item.get_absolute_url()