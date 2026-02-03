from django.urls import path
from django.views.generic import TemplateView
from . views import *

urlpatterns = [
    path('', TemplateView.as_view(template_name='index.html'), name='index'),
    path('sketch_view/', sketch_view, name='sketch_view'),
    path('user_registration/', user_registration, name='user_registration'),
    path('user_login/', user_login, name='user_login'),
    path('logout_user/', logout_user, name='logout_user'),
    path('dashboard/', dashboard, name='dashboard'),
    path('admin_login/', admin_login, name='admin_login'),
    path('recognize_face/', recognize_face, name='recognize_face'),
    path('add_criminal/', add_criminal, name='add_criminal'),
    path('view_criminals/', view_criminals, name='view_criminals'),
    path('delete_criminal/<int:id>/', delete_criminal, name='delete_criminal')
]