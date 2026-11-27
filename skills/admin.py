from django.contrib import admin
from skills.models import Skill


@admin.register(Skill)
class SkillAppAdmin(admin.ModelAdmin):
    list_display = tuple(field.name for field in Skill._meta.fields)
