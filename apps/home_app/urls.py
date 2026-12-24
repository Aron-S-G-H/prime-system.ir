from django.urls import path
from django.views.decorators.cache import cache_page
from . import views

app_name = 'main'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('about/', cache_page(60 * 60)(views.AboutView.as_view()), name='about'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
]