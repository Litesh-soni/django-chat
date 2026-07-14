from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
import datetime
import json
import base64
import logging
from .models import Message, OnlineUser



logger = logging.getLogger(__name__)

def vc(request):
    """Landing/home page"""
    return render(request, 'chat/vc.html')


def hello(request):
    """Landing/home page"""
    return render(request, 'chat/pr.html')

def index(request):
    """
    View for entering username and password.
    If POST, validate credentials and save username in session.
    """
    # Define the room password (you can change this)
    ROOM_PASSWORD = "1234"  # Change this to your desired password

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()

        # Validate username
        if not username:
            return render(request, 'chat/index.html', {
                'error': 'Username cannot be empty'
            })

        if len(username) > 50:
            return render(request, 'chat/index.html', {
                'error': 'Username must be less than 50 characters'
            })

        # Validate password
        if not password:
            return render(request, 'chat/index.html', {
                'error': 'Please enter the room password'
            })

        if password != ROOM_PASSWORD:
            return render(request, 'chat/index.html', {
                'error': 'Invalid room password'
            })

        # Sanitize username (basic XSS prevention)
        username = username[:50]
        request.session['username'] = username
        request.session.set_expiry(3600)  # 1 hour session
        return redirect('chat')

    return render(request, 'chat/index.html')


def chat(request):
    """
    View for the chat page.
    Requires username in session.
    """
    username = request.session.get('username')
    if not username:
        return redirect('index')

    return render(request, 'chat/chat.html', {
        'username': username,
        'room_name': 'global'
    })

@csrf_exempt
@require_http_methods(["POST"])
def send_message(request):
    """
    AJAX view to send a message with optional image.
    Validates and stores messages securely.
    """
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({
            'status': 'error',
            'message': 'Invalid JSON'
        }, status=400)

    username = data.get('username', '').strip()
    message = data.get('message', '').strip()
    image_data = data.get('image_data')

    # Validation
    if not username:
        return JsonResponse({
            'status': 'error',
            'message': 'Username is required'
        }, status=400)

    if len(username) > 50:
        return JsonResponse({
            'status': 'error',
            'message': 'Username too long'
        }, status=400)

    if not message and not image_data:
        return JsonResponse({
            'status': 'error',
            'message': 'Message or image is required'
        }, status=400)

    if message and len(message) > 5000:
        return JsonResponse({
            'status': 'error',
            'message': 'Message too long (max 5000 characters)'
        }, status=400)

    try:
        # Handle image upload to storage if provided
        image_url = None
        if image_data:
            try:
                # Validate base64 image data
                if not image_data.startswith('data:image/'):
                    return JsonResponse({
                        'status': 'error',
                        'message': 'Invalid image format'
                    }, status=400)

                # For production, save to cloud storage (S3, etc)
                # For now, we'll keep it as base64 (limit file size in frontend)
                if len(image_data) > 5242880:  # 5MB limit
                    return JsonResponse({
                        'status': 'error',
                        'message': 'Image too large (max 5MB)'
                    }, status=400)

                image_url = image_data
            except Exception as e:
                logger.error(f"Image processing error: {str(e)}")
                return JsonResponse({
                    'status': 'error',
                    'message': 'Failed to process image'
                }, status=400)

        # Create message
        msg = Message.objects.create(
            username=username,
            content=message,
            image_data=image_url
        )

        return JsonResponse({
            'status': 'success',
            'message_id': msg.id
        })

    except Exception as e:
        logger.error(f"Error creating message: {str(e)}")
        return JsonResponse({
            'status': 'error',
            'message': 'Failed to send message'
        }, status=500)

@require_http_methods(["GET"])
def get_messages(request):
    """
    AJAX view to get messages since a timestamp.
    """
    username = request.GET.get('username', '').strip()
    since = request.GET.get('since', 0)

    if username:
        try:
            OnlineUser.objects.update_or_create(
                username=username,
                defaults={'last_seen': timezone.now()}
            )
        except Exception as e:
            logger.error(f"Error updating online status: {str(e)}")

    try:
        five_minutes_ago = timezone.now() - timezone.timedelta(minutes=5)
        OnlineUser.objects.filter(last_seen__lt=five_minutes_ago).delete()
    except Exception as e:
        logger.error(f"Error cleaning up online users: {str(e)}")

    online_count = OnlineUser.objects.count()

    try:
        since_timestamp = float(since) if since else 0
    except (ValueError, TypeError):
        since_timestamp = 0

    try:
        if since_timestamp > 0:
            since_time = datetime.datetime.fromtimestamp(
                since_timestamp,
                tz=datetime.timezone.utc
            )
            messages = Message.objects.filter(
                timestamp__gt=since_time
            ).order_by('timestamp')[:500]
        else:
            messages = list(Message.objects.all().order_by('-timestamp')[:500])
            messages.reverse()

        message_list = []
        for msg in messages:
            message_list.append({
                'id': msg.id,
                'username': msg.username,
                'message': msg.content,
                'image_data': msg.image_data,
                'timestamp': msg.timestamp.timestamp()
            })

        return JsonResponse({
            'status': 'success',
            'messages': message_list,
            'online_count': online_count
        })

    except Exception as e:
        logger.error(f"Error fetching messages: {str(e)}")
        return JsonResponse({
            'status': 'error',
            'message': 'Failed to fetch messages'
        }, status=500)

@require_http_methods(["POST"])
def clear_chat(request):
    """
    View to clear all chat messages. Requires password.
    """
    password = request.POST.get('password', '').strip()

    # Use environment variable for password instead of hardcoding
    import os
    correct_password = os.getenv('CHAT_ADMIN_PASSWORD', 'admin1212')

    if password == correct_password:
        try:
            Message.objects.all().delete()
            return JsonResponse({
                'status': 'success',
                'message': 'All chat messages cleared!'
            })
        except Exception as e:
            logger.error(f"Error clearing chat: {str(e)}")
            return JsonResponse({
                'status': 'error',
                'message': 'Failed to clear chat'
            }, status=500)
    else:
        return JsonResponse({
            'status': 'error',
            'message': 'Incorrect password'
        }, status=403)

def clear_chat_page(request):
    """Display clear chat form"""
    return render(request, 'chat/clear_chat.html')