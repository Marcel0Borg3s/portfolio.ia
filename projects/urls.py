from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import ProjectImageView, ProjectViewSet

router = DefaultRouter()
router.register('projects', ProjectViewSet, basename='project')

urlpatterns = [
    path('projects/<uuid:pk>/image/', ProjectImageView.as_view(), name='project-image'),
    *router.urls,
]
