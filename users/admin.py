from django.contrib import admin
from .models import CustomUser, Blog, Like, Comment


@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'username',
        'email',
        'role',
        'is_active',
        'is_staff',
        'is_superuser',
    )

    list_display_links = ('id', 'username')

    fields = (
        'username',
        'email',
        'role',
        'is_active',
        'is_staff',
        'is_superuser',
    )

    list_filter = ('role', 'is_active')
    search_fields = ('id', 'username', 'email')


@admin.register(Blog)
class BlogAdmin(admin.ModelAdmin):

    list_display = (
        'id', 'title', 'user', 'slug',
        'created_at', 'updated_at'
    )

    search_fields = ('title', 'description', 'slug')
    list_filter = ('created_at', 'updated_at')


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):

    list_display = ('id', 'user', 'blog', 'created_at')
    search_fields = ('user__username', 'blog__title')


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):

    list_display = (
        'id', 'user', 'blog', 'content',
        'created_at', 'updated_at'
    )

    search_fields = ('content', 'user__username', 'blog__title')