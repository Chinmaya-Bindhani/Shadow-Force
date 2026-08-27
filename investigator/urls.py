from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('api/network/', views.api_network, name='api_network'),
    path('api/fraud_rings/', views.api_fraud_rings, name='api_fraud_rings'),
]
