from django.urls import path
from . import views
from django.views.generic import TemplateView

urlpatterns = [
    path('', TemplateView.as_view(template_name='slotswapper/dashboard.html')),
    path('login/', TemplateView.as_view(template_name='slotswapper/login.html')),
    path('signup/', TemplateView.as_view(template_name='slotswapper/signup.html')),
    path('marketplace/', TemplateView.as_view(template_name='slotswapper/marketplace.html')),
    path('requests/', TemplateView.as_view(template_name='slotswapper/requests.html')),

    path('sign-up/', views.signup, name='signup'),
    path('events/', views.eventListCreateView.as_view(), name='events_list_create'),
    path('events/<int:pk>/', views.eventRetriveUpdateDeleteView.as_view(), name='event_rud'),
    path('swappable-slots/', views.swappable_slots, name='swappable_slots'),
    path('swap-request/', views.create_swap_request, name='create_swap_request'),
    path('api/swap-response/<int:request_id>/', views.swap_response, name='swap_response'),
    path('swap-requests/', views.swap_requests_list, name='swap_requests_list'),
]