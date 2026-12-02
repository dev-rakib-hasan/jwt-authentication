from django.urls import path
from . import views

urlpatterns = [
    # Register Login URLs
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    # Blog API URLs
    path('blog_list_create/', views.blog_list_create, name='blog_list_create'),
    path('blog_detail/<int:pk>/', views.blog_detail, name='blog_detail'),
    #Blog Like or Comment URLs
    path('blog_like/<int:pk>/', views.blog_like, name='blog_like'),
    path('blog_comment<int:pk>/', views.blog_comment, name='blog_comment'),
    # Password Reset URLs
    path('request_password_reset/', views.reset_password, name='request_password_reset'),
    path('send_otp/', views.send_otp, name='send_otp'),
    path('refresh_token/', views.RefreshTokenView.as_view(), name='refresh_token'),
]