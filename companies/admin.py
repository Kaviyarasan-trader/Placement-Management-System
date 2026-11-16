from django.contrib import admin
from .models import Company, CompanyHR, CompanyDocument, CompanyVisit, CompanyFeedback


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'industry', 'company_type', 'city', 'is_active')
    search_fields = ('name', 'city')
    list_filter = ('industry', 'company_type', 'is_active')


@admin.register(CompanyHR)
class CompanyHRAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'phone', 'email', 'is_primary')
    list_filter = ('company',)


@admin.register(CompanyDocument)
class CompanyDocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'document_type', 'uploaded_at')


@admin.register(CompanyVisit)
class CompanyVisitAdmin(admin.ModelAdmin):
    list_display = ('company', 'visit_date', 'purpose', 'rating')
    list_filter = ('purpose',)


@admin.register(CompanyFeedback)
class CompanyFeedbackAdmin(admin.ModelAdmin):
    list_display = ('company_visit', 'student', 'feedback_type', 'rating')
