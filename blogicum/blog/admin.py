from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Category, Location, Post


class BlogAppAdmin(admin.AdminSite):
    site_header = _('Администрирование Блога')
    site_title = _('Админ-панель Блога')
    index_title = _('Управление контентом')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('title', 'slug', 'is_published', 'created_at')
    list_filter = ('is_published',)
    search_fields = ('title', 'description')
    prepopulated_fields = {'slug': ('title',)}


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_published', 'created_at')
    list_filter = ('is_published',)
    search_fields = ('name',)


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'pub_date',
        'author',
        'category',
        'location',
        'is_published',
        'created_at'
    )
    list_filter = ('is_published', 'category', 'pub_date')
    search_fields = ('title', 'text')
    list_editable = ('is_published', 'category', 'location')
    date_hierarchy = 'pub_date'

    fieldsets = (
        (None, {
            'fields': ('title', 'text', 'author')
        }),
        ('Дополнительные параметры', {
            'fields': ('pub_date', 'category', 'location', 'is_published'),
            'classes': ('collapse',)
        }),
    )
