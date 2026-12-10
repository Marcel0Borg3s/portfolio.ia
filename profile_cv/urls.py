from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import ProfileCVFileView, ProfileViewSet

router = DefaultRouter()
router.register('profile_cv', ProfileViewSet, basename='profile')

urlpatterns = [
    path(
        'profile_cv/<uuid:pk>/cv/',
        ProfileCVFileView.as_view(),
        name='profile-cv-file',
    ),
    *router.urls,
]
