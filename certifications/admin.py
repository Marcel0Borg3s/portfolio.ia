from django.contrib import admin
from certifications.models import Certification


@admin.register(Certification)
class CertificationAppAdmin(admin.ModelAdmin):
    list_display = tuple(field.name for field in Certification._meta.fields)
    list_editable = ('priority',)
    search_fields = ('name', 'issuer', 'description')
