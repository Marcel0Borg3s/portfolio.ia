from rest_framework.routers import DefaultRouter
from .views import AIConfigurationViewSet

router = DefaultRouter()
router.register('aiconfiguration', AIConfigurationViewSet, basename='aiconfiguration')

urlpatterns = router.urls
