from django.urls import path
from .views import ContactPageView, ContactMessageCreateView


app_name = "contact"

urlpatterns = [
    path("", ContactPageView.as_view(), name="page"),
    path("messages/", ContactMessageCreateView.as_view(), name="message_create"),
]