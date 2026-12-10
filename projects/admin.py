from django.contrib import admin
from projects.models import Project


@admin.register(Project)
class ProjectAppAdmin(admin.ModelAdmin):
    list_display = tuple(field.name for field in Project._meta.fields)
    list_editable = ('is_featured', 'priority')
    search_fields = ('title', 'description', 'technologies')
