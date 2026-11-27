from rest_framework.routers import DefaultRouter
from .views import ConversationViewSet

router = DefaultRouter()
router.register('conversation', ConversationViewSet, basename='conversation')

urlpatterns = router.urls
