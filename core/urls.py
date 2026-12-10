from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from core.views import health

# Rotas do projeto. Com URL_PREFIX definido (ex.: "portifolio_mb"), tudo fica sob
# esse subcaminho e o reverse() devolve a URL já com o prefixo.
patterns = [
    path('admin/', admin.site.urls),

    path('api/v1/', include('profile_cv.urls')),
    path('api/v1/', include('experience.urls')),
    path('api/v1/', include('education.urls')),
    path('api/v1/', include('skills.urls')),
    path('api/v1/', include('projects.urls')),
    path('api/v1/', include('certifications.urls')),
    path('api/v1/', include('aiconfiguration.urls')),
    path('api/v1/', include('conversation.urls')),
    path('api/v1/', include('knowledge.urls')),

    # Contrato do backend para o projeto de frontend
    path('api/health/', health, name='health'),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

]

if settings.DEBUG:
    patterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

if settings.URL_PREFIX:
    urlpatterns = [path(f'{settings.URL_PREFIX}/', include(patterns))]
else:
    urlpatterns = patterns
