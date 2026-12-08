
from django.contrib import admin
from .models import category, product, rating, cart, cartItem, order, orderItem


# Category Admin
@admin.register(category)
class categoryadmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


# Rating Inline
class ratinginline(admin.TabularInline):
    model = rating
    extra = 0
    readonly_fields = ('user', 'product', 'rating', 'comment', 'created')


# Product Admin
@admin.register(product)
class productadmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'price', 'stock', 'available', 'created', 'updated')
    list_filter = ('category', 'available', 'created', 'updated')
    list_editable = ('price', 'stock', 'available')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'description')
    inlines = [ratinginline]


# Rating Admin
@admin.register(rating)
class ratingadmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rating', 'created')
    list_filter = ('rating', 'created')
    search_fields = ('product__name', 'user__username')


# Cart Item Inline
class cartiteminline(admin.TabularInline):
    model = cartItem
    extra = 0


# Cart Admin
@admin.register(cart)
class cartadmin(admin.ModelAdmin):
    list_display = ('user', 'created', 'updated')
    inlines = [cartiteminline]


# Order Item Inline
class orderiteminline(admin.TabularInline):
    model = orderItem
    extra = 0


# Order Admin
@admin.register(order)
class orderadmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'first_name', 'last_name', 'email', 'status', 'paid', 'created')
    list_filter = ('status', 'paid', 'created')
    search_fields = ('first_name', 'last_name', 'email')
    inlines = [orderiteminline]
