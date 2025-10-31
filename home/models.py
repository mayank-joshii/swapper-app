from django.db import models
from django.conf import settings
# Create your models here.

class Event(models.Model):
    class Status(models.TextChoices):
        BUSY = 'BUSY', 
        SWAPPABLE = 'SWAPPABLE', 
        PENDING = 'PENDING', 

    title = models.CharField(max_length=255)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.BUSY)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='events')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


    def __str__(self):
        return f"{self.title} ({self.owner_id})"

class SwapRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 
        ACCEPTED = 'ACCEPTED', 
        REJECTED = 'REJECTED', 
        CANCELLED = 'CANCELLED',
    
    my_slot = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='outgoing_swap_requests')
    their_slot = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='incoming_swap_requests')
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_swaps')
    responder = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='received_swaps')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"SwapRequest({self.id}) {self.requester_id} -> {self.responder_id} : {self.status}"

