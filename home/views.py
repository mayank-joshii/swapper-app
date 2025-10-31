from django.shortcuts import render
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.db.models import Q
from .models import Event, SwapRequest
from rest_framework import status as http_status
from rest_framework_simplejwt.tokens import RefreshToken
from .serializers import eventSerializer, createEventSerializer, swapRequestSerializer, SignupSerializer, user_serializer
# Create your views here.

class eventListCreateView(generics.ListCreateAPIView):
    """
    Lists events for the authenticated user (GET) and creates an event owned by the
    authenticated user (POST). This explicitly ensures owner is saved.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Event.objects.filter(owner=self.request.user).order_by('-start_time')

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return createEventSerializer
        return eventSerializer

    # EXPLICIT override to guarantee owner is attached
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Force save with owner set from request.user
        instance = serializer.save(owner=request.user)
        read_serializer = eventSerializer(instance, context={'request': request})
        headers = self.get_success_headers(read_serializer.data)
        return Response(read_serializer.data, status=status.HTTP_201_CREATED, headers=headers)

class eventRetriveUpdateDeleteView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = eventSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Event.objects.filter(owner=self.request.user)

# @api_view(['POST'])
# @permission_classes([permissions.AllowAny])
# def signup(request):
#     """Register a new user and return JWT tokens."""
#     serializer = RegisterSerializer(data=request.data)
#     serializer.is_valid(raise_exception=True)
#     user = serializer.save()
#     refresh = RefreshToken.for_user(user)
#     return Response({
#     'refresh': str(refresh),
#     'access': str(refresh.access_token),
#     'user': user_serializer(user).data
#     }, status=status.HTTP_201_CREATED)

@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def signup(request):
    """
    Public signup endpoint. Creates user and returns JWT tokens.
    """
    serializer = SignupSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    user = serializer.save()

    # create tokens (SimpleJWT)
    refresh = RefreshToken.for_user(user)
    access_token = str(refresh.access_token)
    refresh_token = str(refresh)

    user_data = user_serializer(user).data

    return Response({
        "refresh": refresh_token,
        "access": access_token,
        "user": user_data
    }, status=status.HTTP_201_CREATED)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def swappable_slots(request):
    """
    Return all events from OTHER users that are marked SWAPPABLE.
    """
    user = request.user
    # Option A: use the TextChoices enum defined on Event (recommended)
    try:
        swappable_value = Event.Status.SWAPPABLE
    except AttributeError:
        # Fallback if enum name differs or not defined: use literal
        swappable_value = 'SWAPPABLE'

    qs = Event.objects.filter(status=swappable_value).exclude(owner=user)
    serializer = eventSerializer(qs, many=True, context={'request': request})
    return Response(serializer.data, status=http_status.HTTP_200_OK)

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def create_swap_request(request):
    """
    Create a swap request: requester offers their own slot (mySlotId)
    in exchange for another user's slot (theirSlotId).

    Request JSON:
      { "mySlotId": 12, "theirSlotId": 34 }

    Responses:
      201 -> created (returns swap request id and basic info)
      400 -> invalid input or validation failure
      403 -> permissions (e.g., mySlot does not belong to requester)
      404 -> slot(s) not found
    """
    user = request.user
    data = request.data or {}

    # parse and validate ids
    try:
        my_slot_id = int(data.get('mySlotId'))
        their_slot_id = int(data.get('theirSlotId'))
    except (TypeError, ValueError):
        return Response({"detail": "mySlotId and theirSlotId must be integers."},
                        status=http_status.HTTP_400_BAD_REQUEST)

    if my_slot_id == their_slot_id:
        return Response({"detail": "mySlotId and theirSlotId cannot be the same."},
                        status=http_status.HTTP_400_BAD_REQUEST)

    # ensure deterministic ordering for locking but keep original mapping
    ids = [my_slot_id, their_slot_id]

    # determine what value marks an event as "pending for swap"
    try:
        pending_value = Event.Status.PENDING
    except Exception:
        pending_value = 'PENDING'

    try:
        with transaction.atomic():
            # lock the two events; select_for_update to avoid races
            events_qs = Event.objects.select_for_update().filter(id__in=ids)
            events = {e.id: e for e in events_qs}

            # ensure both exist
            if my_slot_id not in events or their_slot_id not in events:
                return Response({"detail": "One or both slots not found."},
                                status=http_status.HTTP_404_NOT_FOUND)

            my_slot = events[my_slot_id]
            their_slot = events[their_slot_id]

            # ownership checks
            if my_slot.owner_id != user.id:
                return Response({"detail": "You do not own the mySlotId provided."},
                                status=http_status.HTTP_403_FORBIDDEN)
            if their_slot.owner_id == user.id:
                return Response({"detail": "Cannot request a swap with your own slot."},
                                status=http_status.HTTP_400_BAD_REQUEST)

            # status checks — ensure both are currently swappable
            try:
                swappable_val = Event.Status.SWAPPABLE
            except Exception:
                swappable_val = 'SWAPPABLE'

            if my_slot.status != swappable_val or their_slot.status != swappable_val:
                return Response({"detail": "Both slots must be SWAPPABLE to create a swap request."},
                                status=http_status.HTTP_400_BAD_REQUEST)

            # create swapRequest and update event statuses
            sr = SwapRequest.objects.create(
                my_slot=my_slot,
                their_slot=their_slot,
                requester=user,
                responder=their_slot.owner,
                status=SwapRequest.Status.PENDING
            )

            my_slot.status = pending_value
            their_slot.status = pending_value
            my_slot.save(update_fields=['status'])
            their_slot.save(update_fields=['status'])

    except Exception as exc:
        # log exc server-side if you want (print or logger). Return a friendly error.
        return Response({"detail": "error"}, status=http_status.HTTP_500_INTERNAL_SERVER_ERROR)

    # return a simple representation
    return Response({
        "id": sr.id,
        "my_slot": sr.my_slot.id,
        "their_slot": sr.their_slot.id,
        "requester": sr.requester.id,
        "responder": sr.responder.id,
        "status": sr.status,
        "created_at": sr.created_at.isoformat()
    }, status=http_status.HTTP_201_CREATED)
    
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def swap_response(request, *args, **kwargs):
    """
    Robust handler for responding to swap requests.
    Accepts URL parameter named either `pk` or `request_id` (or others).
    Accepts POST body:
      - {"action": "accept"}  or {"action": "reject"}
      - OR {"accept": true} (boolean)  -> true => accept, false => reject
    """
    # get id from kwargs (accept pk, request_id, id, etc.)
    sid = kwargs.get('pk') or kwargs.get('request_id') or kwargs.get('id') or None
    if sid is None:
        return Response({"detail": "Missing request id in URL."}, status=http_status.HTTP_400_BAD_REQUEST)

    # parse action (support different client formats)
    data = request.data or {}
    action = None
    if 'action' in data and isinstance(data.get('action'), str):
        action = data.get('action').lower()
    elif 'accept' in data:
        # frontend may send { "accept": true }
        try:
            if bool(data.get('accept')):
                action = 'accept'
            else:
                action = 'reject'
        except Exception:
            action = None

    if action not in ('accept', 'reject'):
        return Response({"detail": "Invalid action. Use 'accept'/'reject' or send boolean 'accept'."},
                        status=http_status.HTTP_400_BAD_REQUEST)

    # fetch swap request
    try:
        sr = SwapRequest.objects.select_related('my_slot', 'their_slot').get(id=int(sid))
    except SwapRequest.DoesNotExist:
        return Response({"detail": "Swap request not found."}, status=http_status.HTTP_404_NOT_FOUND)

    # only responder may act
    user = request.user
    if sr.responder_id != user.id:
        return Response({"detail": "Not authorized to respond to this request."}, status=http_status.HTTP_403_FORBIDDEN)

    # status enums (fallbacks)
    try:
        pending_status = SwapRequest.Status.PENDING
        accepted_status = SwapRequest.Status.ACCEPTED
        rejected_status = SwapRequest.Status.REJECTED
    except Exception:
        pending_status = 'PENDING'
        accepted_status = 'ACCEPTED'
        rejected_status = 'REJECTED'

    if sr.status != pending_status:
        return Response({"detail": "This swap request is not pending."}, status=http_status.HTTP_400_BAD_REQUEST)

    try:
        with transaction.atomic():
            my_slot = sr.my_slot
            their_slot = sr.their_slot

            try:
                swappable_val = Event.Status.SWAPPABLE
                busy_val = Event.Status.BUSY
            except Exception:
                swappable_val = 'SWAPPABLE'
                busy_val = 'BUSY'

            if action == 'accept':
                # swap owners
                tmp_owner = my_slot.owner
                my_slot.owner = their_slot.owner
                their_slot.owner = tmp_owner

                # set both to BUSY
                my_slot.status = busy_val
                their_slot.status = busy_val

                sr.status = accepted_status

                my_slot.save(update_fields=['owner', 'status'])
                their_slot.save(update_fields=['owner', 'status'])
                sr.save(update_fields=['status'])

                return Response({"detail": "Swap accepted."}, status=http_status.HTTP_200_OK)

            else:  # reject
                my_slot.status = swappable_val
                their_slot.status = swappable_val

                sr.status = rejected_status

                my_slot.save(update_fields=['status'])
                their_slot.save(update_fields=['status'])
                sr.save(update_fields=['status'])

                return Response({"detail": "Swap rejected."}, status=http_status.HTTP_200_OK)

    except Exception as e:
        # you can log here (print or logger) for debugging:
        # print("swap_response error:", e)
        return Response({"detail": "error", "error": str(e)}, status=http_status.HTTP_500_INTERNAL_SERVER_ERROR)
    
@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def swap_requests_list(request):
    user = request.user
    incoming = SwapRequest.objects.filter(responder=user).order_by('-created_at')
    outgoing = SwapRequest.objects.filter(requester=user).order_by('-created_at')
    return Response({
    'incoming': swapRequestSerializer(incoming, many=True).data,
    'outgoing': swapRequestSerializer(outgoing, many=True).data,
    })



    
    
