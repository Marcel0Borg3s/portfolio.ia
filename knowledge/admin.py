from django.contrib import admin

from knowledge.models import Chunk, IndexRun, KnowledgeSource


@admin.register(KnowledgeSource)
class KnowledgeSourceAppAdmin(admin.ModelAdmin):
    list_display = tuple(field.name for field in KnowledgeSource._meta.fields)
    list_filter = ('kind',)
    search_fields = ('title', 'ref')


@admin.register(Chunk)
class ChunkAppAdmin(admin.ModelAdmin):
    list_display = ('id', 'source', 'position', 'page')
    list_filter = ('source__kind',)
    search_fields = ('content',)


@admin.register(IndexRun)
class IndexRunAppAdmin(admin.ModelAdmin):
    list_display = tuple(field.name for field in IndexRun._meta.fields)
    list_filter = ('status',)
