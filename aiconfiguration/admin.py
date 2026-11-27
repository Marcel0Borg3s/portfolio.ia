from django.contrib import admin
from aiconfiguration.models import AIConfiguration


@admin.register(AIConfiguration)
class AIConfigurationAppAdmin(admin.ModelAdmin):
    list_display = tuple(field.name for field in AIConfiguration._meta.fields)
