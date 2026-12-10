from django.urls import path

from knowledge.views import (
    ChatAPIView,
    ChatSessionAPIView,
    KnowledgeSourcesAPIView,
    KnowledgeStatusView,
    PortfolioOverviewAPIView,
    ReindexAPIView,
)

urlpatterns = [
    path('portfolio/', PortfolioOverviewAPIView.as_view(), name='portfolio-overview'),
    path('knowledge/status/', KnowledgeStatusView.as_view(), name='knowledge-status'),
    path('knowledge/sources/', KnowledgeSourcesAPIView.as_view(), name='knowledge-sources'),
    path('knowledge/reindex/', ReindexAPIView.as_view(), name='knowledge-reindex'),
    path('knowledge/chat/', ChatAPIView.as_view(), name='knowledge-chat'),
    path(
        'knowledge/chat/<uuid:session_id>/',
        ChatSessionAPIView.as_view(),
        name='knowledge-session',
    ),
]
