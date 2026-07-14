from django.urls import path
from . import views

urlpatterns = [

        

   path('vc', views.vc, name='vc'),
    path('hello', views.hello, name='hello'),
    path('', views.index, name='index'),
    path('chat/', views.chat, name='chat'),
    path('send_message/', views.send_message, name='send_message'),
    path('get_messages/', views.get_messages, name='get_messages'),
    path('clear_chat/', views.clear_chat_page, name='clear_chat_page'),
    path('clear_chat/delete/', views.clear_chat, name='clear_chat'),
]