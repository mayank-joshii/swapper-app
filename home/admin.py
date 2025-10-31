from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Event, SwapRequest


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'owner', 'status', 'start_time', 'end_time')


@admin.register(SwapRequest)
class SwapRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'requester', 'responder', 'status', 'created_at')