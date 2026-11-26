from django.contrib import admin
from profile_cv.models import Profile


@admin.register(Profile)
class ProfileAppAdmin(admin.ModelAdmin):
    list_display = tuple(field.name for field in Profile._meta.fields)
