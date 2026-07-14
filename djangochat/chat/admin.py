from django.contrib import admin
from .models import Message, OnlineUser

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('username', 'content', 'timestamp')
    list_filter = ('timestamp', 'username')
    search_fields = ('username', 'content')
    ordering = ('-timestamp',)

    actions = ['delete_selected']

    def delete_queryset(self, request, queryset):
        # Custom delete to handle bulk delete
        queryset.delete()

@admin.register(OnlineUser)
class OnlineUserAdmin(admin.ModelAdmin):
    list_display = ('username', 'last_seen')
    list_filter = ('last_seen',)
    ordering = ('-last_seen',)
