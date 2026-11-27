from django.contrib import admin
from conversation.models import Conversation


@admin.register(Conversation)
class ConversationAppAdmin(admin.ModelAdmin):
    list_display = tuple(field.name for field in Conversation._meta.fields)
