from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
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

]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
