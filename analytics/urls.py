from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    path('analytics/', views.trends, name='trends'),
    path('analytics/topic/<int:pk>/', views.topic_detail, name='topic_detail'),
    path('analytics/pundit/', views.pundit_chat, name='pundit_chat'),
]
