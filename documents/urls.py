from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    # Document CRUD
    path(
        '',
        views.document_list,
        name='document_list'
    ),
    path(
        '<int:pk>/',
        views.document_detail,
        name='document_detail'
    ),
    path(
        'upload/',
        views.document_upload,
        name='document_upload'
    ),
    path(
        '<int:pk>/edit/',
        views.document_edit,
        name='document_edit'
    ),
    path(
        '<int:pk>/delete/',
        views.document_delete,
        name='document_delete'
    ),
    path(
        '<int:pk>/download/',
        views.document_download,
        name='document_download'
    ),

    # Access control
    path(
        '<int:pk>/access/',
        views.document_access_manage,
        name='document_access_manage'
    ),
    path(
        '<int:pk>/access/<int:access_pk>/revoke/',
        views.document_access_revoke,
        name='document_access_revoke'
    ),

    # Category views
    path(
        'categories/',
        views.category_list,
        name='category_list'
    ),
    path(
        'categories/create/',
        views.category_create,
        name='category_create'
    ),
    path(
        'categories/<int:pk>/edit/',
        views.category_edit,
        name='category_edit'
    ),
    path(
        'categories/<int:pk>/delete/',
        views.category_delete,
        name='category_delete'
    ),
]
