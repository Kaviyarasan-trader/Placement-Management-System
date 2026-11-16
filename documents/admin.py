from django.contrib import admin
from .models import DocumentCategory, Document, DocumentAccess


@admin.register(DocumentCategory)
class DocumentCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name',)
    list_editable = ('is_active',)


class DocumentAccessInline(admin.TabularInline):
    model = DocumentAccess
    extra = 0


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'uploaded_by', 'is_public', 'is_deleted', 'created_at')
    list_filter = ('category', 'is_public', 'is_deleted')
    search_fields = ('title', 'description')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [DocumentAccessInline]

    actions = ['soft_delete_action', 'restore_action']

    @admin.action(description='Soft delete selected documents')
    def soft_delete_action(self, request, queryset):
        count = queryset.update(is_deleted=True)
        self.message_user(request, f'{count} documents soft deleted.')

    @admin.action(description='Restore selected documents')
    def restore_action(self, request, queryset):
        count = queryset.update(is_deleted=False)
        self.message_user(request, f'{count} documents restored.')


@admin.register(DocumentAccess)
class DocumentAccessAdmin(admin.ModelAdmin):
    list_display = ('document', 'user', 'access_level', 'granted_by', 'granted_at')
    list_filter = ('access_level',)
    raw_id_fields = ('document', 'user', 'granted_by')
