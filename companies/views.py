import secrets
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Company, CompanyHR, CompanyDocument, CompanyVisit
from .forms import CompanyForm, CompanyHRForm, CompanyDocumentForm, CompanyVisitForm
from accounts.decorators import role_required


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER', 'PRINCIPAL')
def company_list(request):
    companies = Company.objects.filter(is_deleted=False)
    query = request.GET.get('q', '')
    industry = request.GET.get('industry', '')
    if query:
        companies = companies.filter(Q(name__icontains=query) | Q(city__icontains=query))
    if industry:
        companies = companies.filter(industry=industry)
    paginator = Paginator(companies, 20)
    page = request.GET.get('page')
    companies = paginator.get_page(page)
    return render(request, 'companies/company_list.html', {
        'companies': companies, 'query': query, 'industry': industry,
        'industry_choices': Company.INDUSTRY_CHOICES,
    })


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def company_create(request):
    if request.method == 'POST':
        form = CompanyForm(request.POST, request.FILES)
        if form.is_valid():
            company = form.save()
            messages.success(request, f'Company "{company.name}" created.')
            return redirect('companies:company_detail', pk=company.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = CompanyForm()
    return render(request, 'companies/company_create.html', {'form': form})


@login_required
def company_detail(request, pk):
    company = get_object_or_404(Company, pk=pk, is_deleted=False)
    hrs = company.hrs.filter(is_active=True)
    documents = company.documents.all()
    visits = company.visits.all()[:10]
    return render(request, 'companies/company_detail.html', {
        'company': company, 'hrs': hrs, 'documents': documents, 'visits': visits,
    })


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def company_update(request, pk):
    company = get_object_or_404(Company, pk=pk)
    if request.method == 'POST':
        form = CompanyForm(request.POST, request.FILES, instance=company)
        if form.is_valid():
            form.save()
            messages.success(request, 'Company updated.')
            return redirect('companies:company_detail', pk=pk)
    else:
        form = CompanyForm(instance=company)
    return render(request, 'companies/company_create.html', {'form': form, 'company': company})


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def company_delete(request, pk):
    company = get_object_or_404(Company, pk=pk)
    session_key = f"company_delete_{pk}"
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('companies:company_delete', pk=pk)
        request.session.pop(session_key, None)
        company.is_deleted = True
        company.is_active = False
        company.save()
        messages.success(request, 'Company deleted.')
        return redirect('companies:company_list')
    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    return render(request, 'common/confirm_delete.html', {
        'object_name': company.name,
        'object_details': {'Name': company.name, 'Industry': company.industry or '-'},
        'confirm_code': code,
        'cancel_url': '/companies/',
    })


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def company_hr_list(request, company_pk):
    company = get_object_or_404(Company, pk=company_pk)
    hrs = company.hrs.all()
    return render(request, 'companies/company_hr_list.html', {'company': company, 'hrs': hrs})


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def company_hr_create(request, company_pk):
    company = get_object_or_404(Company, pk=company_pk)
    if request.method == 'POST':
        form = CompanyHRForm(request.POST)
        if form.is_valid():
            hr = form.save(commit=False)
            hr.company = company
            hr.save()
            messages.success(request, 'HR contact added.')
            return redirect('companies:company_hr_list', company_pk=company_pk)
    else:
        form = CompanyHRForm(initial={'company': company})
    return render(request, 'companies/company_hr_form.html', {'form': form, 'company': company})


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def company_hr_delete(request, company_pk, pk):
    hr = get_object_or_404(CompanyHR, pk=pk)
    company = get_object_or_404(Company, pk=company_pk)
    session_key = f"company_hr_delete_{pk}"
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('companies:company_hr_delete', company_pk=company_pk, pk=pk)
        request.session.pop(session_key, None)
        hr.delete()
        messages.success(request, 'HR contact deleted.')
        return redirect('companies:company_hr_list', company_pk=company_pk)
    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    return render(request, 'common/confirm_delete.html', {
        'object_name': f"HR Contact - {hr.name}",
        'object_details': {'Name': hr.name, 'Email': hr.email or '-', 'Phone': hr.phone or '-', 'Company': company.name},
        'confirm_code': code,
        'cancel_url': f'/companies/{company_pk}/hrs/',
    })


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def company_document_upload(request, company_pk):
    company = get_object_or_404(Company, pk=company_pk)
    if request.method == 'POST':
        form = CompanyDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.uploaded_by = request.user
            doc.save()
            messages.success(request, 'Document uploaded.')
            return redirect('companies:company_detail', pk=company_pk)
    else:
        form = CompanyDocumentForm(initial={'company': company})
    return render(request, 'documents/document_upload.html', {'form': form, 'company': company})


@login_required
def company_visit_list(request, company_pk):
    company = get_object_or_404(Company, pk=company_pk)
    visits = company.visits.all()
    return render(request, 'companies/company_visit_list.html', {'company': company, 'visits': visits})


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def company_visit_create(request, company_pk):
    company = get_object_or_404(Company, pk=company_pk)
    if request.method == 'POST':
        form = CompanyVisitForm(request.POST)
        if form.is_valid():
            visit = form.save(commit=False)
            visit.visited_by = request.user
            visit.save()
            messages.success(request, 'Visit logged.')
            return redirect('companies:company_visit_list', company_pk=company_pk)
    else:
        form = CompanyVisitForm()
    return render(request, 'companies/company_visit_form.html', {'form': form, 'company': company})
