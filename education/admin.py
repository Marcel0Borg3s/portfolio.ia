from django.contrib import admin
from education.models import Education


@admin.register(Education)
class EducationAppAdmin(admin.ModelAdmin):
    list_display = tuple(field.name for field in Education._meta.fields)
