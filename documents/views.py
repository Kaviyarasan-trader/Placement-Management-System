import os
import secrets
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from accounts.decorators import role_required
from django.contrib import messages
from django.http import FileResponse, Http404
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone

from .models import Document, DocumentCategory, DocumentAccess
from .forms import (
    DocumentForm, DocumentCategoryForm,
    DocumentAccessForm, DocumentSearchForm
)


# ─────────────────────────────────────────────
# Document Views (User)
# ─────────────────────────────────────────────

@login_required
def document_list(request):
    documents = Document.objects.filter(is_deleted=False)
    search_form = DocumentSearchForm(request.GET)

    if search_form.is_valid():
        query = search_form.cleaned_data.get('query')
        category = search_form.cleaned_data.get('category')
        file_type = search_form.cleaned_data.get('file_type')

        if query:
            documents = documents.filter(
                Q(title__icontains=query) |
                Q(description__icontains=query) |
                Q(uploaded_by__first_name__icontains=query) |
                Q(uploaded_by__last_name__icontains=query)
            )
        if category:
            documents = documents.filter(category=category)
        if file_type:
            if file_type == 'Image':
                documents = documents.filter(
                    file_type__in=['JPEG Image', 'PNG Image', 'GIF Image']
                )
            elif file_type == 'Other':
                documents = documents.exclude(
                    file_type__in=[
                        'PDF', 'Word Document', 'Excel Spreadsheet',
                        'PowerPoint Presentation', 'JPEG Image',
                        'PNG Image', 'GIF Image'
                    ]
                )
            else:
                documents = documents.filter(file_type=file_type)

    accessible_docs = []
    for doc in documents.select_related('category', 'uploaded_by', 'department'):
        if doc.user_has_access(request.user):
            accessible_docs.append(doc)

    paginator = Paginator(accessible_docs, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = DocumentCategory.objects.filter(is_active=True)

    context = {
        'page_obj': page_obj,
        'search_form': search_form,
        'categories': categories,
        'total_count': len(accessible_docs),
    }
    return render(request, 'documents/document_list.html', context)


@login_required
def document_detail(request, pk):
    document = get_object_or_404(
        Document.objects.select_related(
            'category', 'uploaded_by', 'department'
        ),
        pk=pk,
        is_deleted=False
    )

    if not document.user_has_access(request.user):
        messages.error(request, 'You do not have access to this document.')
        return redirect('documents:document_list')

    access_entries = DocumentAccess.objects.filter(
        document=document
    ).select_related('user', 'granted_by')

    context = {
        'document': document,
        'access_entries': access_entries,
        'can_edit': (
            document.uploaded_by == request.user or
            request.user.is_staff or
            request.user.is_superuser or
            request.user.role in ('HOD', 'PLACEMENT_OFFICER')
        ),
        'can_download': (
            document.user_has_access(request.user)
        ),
    }
    return render(request, 'documents/document_detail.html', context)


@login_required
def document_download(request, pk):
    document = get_object_or_404(Document, pk=pk, is_deleted=False)

    if not document.user_has_access(request.user):
        messages.error(request, 'You do not have permission to download this document.')
        return redirect('documents:document_list')

    try:
        response = FileResponse(
            document.file.open('rb'),
            content_type='application/octet-stream'
        )
        response['Content-Disposition'] = (
            f'attachment; filename="{os.path.basename(document.file.name)}"'
        )
        return response
    except FileNotFoundError:
        raise Http404("File not found.")


@login_required
def document_upload(request):
    if request.method == 'POST':
        form = DocumentForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            document.uploaded_by = request.user
            document.save()
            messages.success(request, 'Document uploaded successfully.')
            return redirect('documents:document_detail', pk=document.pk)
    else:
        form = DocumentForm()

    categories = DocumentCategory.objects.filter(is_active=True)

    context = {
        'form': form,
        'categories': categories,
    }
    return render(request, 'documents/document_upload.html', context)


@login_required
def document_edit(request, pk):
    document = get_object_or_404(Document, pk=pk, is_deleted=False)

    if document.uploaded_by != request.user and not (request.user.is_staff or request.user.role in ('HOD', 'PLACEMENT_OFFICER')):
        messages.error(request, 'You do not have permission to edit this document.')
        return redirect('documents:document_list')

    if request.method == 'POST':
        form = DocumentForm(request.POST, request.FILES, instance=document)
        if form.is_valid():
            form.save()
            messages.success(request, 'Document updated successfully.')
            return redirect('documents:document_detail', pk=document.pk)
    else:
        form = DocumentForm(instance=document)

    context = {
        'form': form,
        'document': document,
    }
    return render(request, 'documents/document_edit.html', context)


@login_required
def document_delete(request, pk):
    document = get_object_or_404(Document, pk=pk, is_deleted=False)

    if document.uploaded_by != request.user and not (request.user.is_staff or request.user.role in ('HOD', 'PLACEMENT_OFFICER')):
        messages.error(request, 'You do not have permission to delete this document.')
        return redirect('documents:document_list')

    session_key = f"doc_delete_{pk}"
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('documents:document_delete', pk=pk)
        request.session.pop(session_key, None)
        document.soft_delete()
        messages.success(request, 'Document deleted successfully.')
        return redirect('documents:document_list')

    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    context = {
        'document': document,
        'confirm_code': code,
    }
    return render(request, 'documents/document_delete.html', context)


# ─────────────────────────────────────────────
# Document Access Control Views
# ─────────────────────────────────────────────

@login_required
def document_access_manage(request, pk):
    document = get_object_or_404(Document, pk=pk, is_deleted=False)

    if document.uploaded_by != request.user and not (request.user.is_staff or request.user.role in ('HOD', 'PLACEMENT_OFFICER')):
        messages.error(request, 'You do not have permission to manage access.')
        return redirect('documents:document_list')

    access_entries = DocumentAccess.objects.filter(
        document=document
    ).select_related('user', 'granted_by')

    if request.method == 'POST':
        form = DocumentAccessForm(request.POST)
        if form.is_valid():
            access = form.save(commit=False)
            access.document = document
            access.granted_by = request.user
            access.save()
            messages.success(
                request,
                f'Access granted to {access.user.email}.'
            )
            return redirect('documents:document_access_manage', pk=document.pk)
    else:
        form = DocumentAccessForm()

    context = {
        'document': document,
        'access_entries': access_entries,
        'form': form,
    }
    return render(request, 'documents/document_access_manage.html', context)


@login_required
def document_access_revoke(request, pk, access_pk):
    access = get_object_or_404(
        DocumentAccess, pk=access_pk, document_id=pk
    )
    document = access.document

    if document.uploaded_by != request.user and not (request.user.is_staff or request.user.role in ('HOD', 'PLACEMENT_OFFICER')):
        messages.error(request, 'You do not have permission to revoke access.')
        return redirect('documents:document_list')

    if request.method == 'POST':
        user_email = access.user.email
        access.delete()
        messages.success(request, f'Access revoked for {user_email}.')

    return redirect('documents:document_access_manage', pk=pk)


# ─────────────────────────────────────────────
# Category Views (Staff)
# ─────────────────────────────────────────────

@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER', 'HOD')
def category_list(request):
    categories = DocumentCategory.objects.all()

    paginator = Paginator(categories, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
    }
    return render(request, 'documents/category_list.html', context)


@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER', 'HOD')
def category_create(request):
    if request.method == 'POST':
        form = DocumentCategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category created successfully.')
            return redirect('documents:category_list')
    else:
        form = DocumentCategoryForm()

    context = {
        'form': form,
    }
    return render(request, 'documents/category_create.html', context)


@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER', 'HOD')
def category_edit(request, pk):
    category = get_object_or_404(DocumentCategory, pk=pk)

    if request.method == 'POST':
        form = DocumentCategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category updated successfully.')
            return redirect('documents:category_list')
    else:
        form = DocumentCategoryForm(instance=category)

    context = {
        'form': form,
        'category': category,
    }
    return render(request, 'documents/category_edit.html', context)


@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER', 'HOD')
def category_delete(request, pk):
    category = get_object_or_404(DocumentCategory, pk=pk)
    session_key = f"cat_delete_{pk}"

    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('documents:category_delete', pk=pk)
        request.session.pop(session_key, None)
        category.delete()
        messages.success(request, 'Category deleted successfully.')
        return redirect('documents:category_list')

    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    context = {
        'category': category,
        'confirm_code': code,
    }
    return render(request, 'documents/category_delete.html', context)
