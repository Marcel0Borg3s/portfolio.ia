from rest_framework import viewsets
from profile_cv.models import Profile
from profile_cv.serializers import ProfileSerializer


class ProfileViewSet(viewsets.ModelViewSet):
    queryset = Profile.objects.all()
    serializer_class = ProfileSerializer
