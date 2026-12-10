from django.contrib import admin
from experience.models import Experience


@admin.register(Experience)
class ExperienceAppAdmin(admin.ModelAdmin):
    list_display = tuple(field.name for field in Experience._meta.fields)
    list_editable = ('priority',)
    search_fields = ('profissional_exp',)
