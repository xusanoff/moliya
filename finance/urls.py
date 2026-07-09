from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),

    path('kirish/', auth_views.LoginView.as_view(template_name='finance/login.html'), name='login'),
    path('chiqish/', auth_views.LogoutView.as_view(), name='logout'),
    path('royxatdan-otish/', views.register, name='register'),

    path('kirimlar/', views.kirimlar, name='kirimlar'),
    path('chiqimlar/', views.chiqimlar, name='chiqimlar'),
    path('tranzaksiya/qoshish/<str:tx_type>/', views.transaction_add, name='transaction_add'),
    path('tranzaksiya/tahrirlash/<int:pk>/', views.transaction_edit, name='transaction_edit'),
    path('tranzaksiya/ochirish/<int:pk>/', views.transaction_delete, name='transaction_delete'),

    path('qarzlarim/', views.qarzlarim, name='qarzlarim'),
    path('mendan-qarzdorlar/', views.mendan_qarzdorlar, name='mendan_qarzdorlar'),
    path('qarz/qoshish/<str:direction>/', views.debt_add, name='debt_add'),
    path('qarz/tahrirlash/<int:pk>/', views.debt_edit, name='debt_edit'),
    path('qarz/holat/<int:pk>/', views.debt_toggle_paid, name='debt_toggle_paid'),
    path('qarz/ochirish/<int:pk>/', views.debt_delete, name='debt_delete'),

    path('ishxona/', views.ishxona, name='ishxona'),
    path('ishxona/yaratish/', views.workplace_add, name='ishxona_yaratish'),
    path('ishxona/<int:pk>/', views.ishxona_detail, name='ishxona_detail'),
    path('ishxona/<int:pk>/sozlamalar/', views.workplace_settings, name='ishxona_sozlamalar'),
    path('ishxona/<int:pk>/sozlamalar/nom/', views.workplace_rename, name='ishxona_nom'),
    path('ishxona/<int:pk>/sozlamalar/katak-qoshish/', views.field_add, name='katak_qoshish'),
    path('katak/<int:pk>/nomlash/', views.field_rename, name='katak_nomlash'),
    path('katak/<int:pk>/ochirish/', views.field_delete, name='katak_ochirish'),
    path('ishxona/<int:pk>/sozlamalar/formula-qoshish/', views.formula_add, name='formula_qoshish'),
    path('formula/<int:pk>/yangilash/', views.formula_update, name='formula_yangilash'),
    path('formula/<int:pk>/ochirish/', views.formula_delete, name='formula_ochirish'),
    path('ishxona/<int:pk>/ochirish/', views.workplace_delete, name='ishxona_ochirish'),
    path('ishxona/<int:wp_pk>/yozuv/qoshish/', views.work_add, name='work_add'),
    path('ishxona/yozuv/tahrirlash/<int:pk>/', views.work_edit, name='work_edit'),
    path('ishxona/yozuv/ochirish/<int:pk>/', views.work_delete, name='work_delete'),

    path('pdf/kirimlar/', views.pdf_kirimlar, name='pdf_kirimlar'),
    path('pdf/chiqimlar/', views.pdf_chiqimlar, name='pdf_chiqimlar'),
    path('pdf/qarzlarim/', views.pdf_qarzlarim, name='pdf_qarzlarim'),
    path('pdf/mendan-qarzdorlar/', views.pdf_mendan_qarzdorlar, name='pdf_mendan_qarzdorlar'),
    path('pdf/ishxona/<int:pk>/', views.pdf_ishxona, name='pdf_ishxona'),
]
