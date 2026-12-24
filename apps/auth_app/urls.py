from django.urls import path
from . import views

app_name = 'auth'

urlpatterns = [
    path('login/', views.LoginPageView.as_view(), name='login'),
    path('otp/', views.OTPPageView.as_view(), name='otp'),
    path('otp/request/', views.OtpRequestView.as_view(), name='request_otp'),
    path('otp/verify/', views.OtpVerifyView.as_view(), name='verify_otp'),
    path('logout/', views.logout_view, name='logout'),
]