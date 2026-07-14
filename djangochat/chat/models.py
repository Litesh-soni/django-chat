from django.db import models
from django.utils import timezone

class Message(models.Model):
    username = models.CharField(max_length=50, db_index=True)
    content = models.TextField(max_length=5000, blank=True)
    image_data = models.TextField(blank=True, null=True)  # Base64 encoded image
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['-timestamp']),
            models.Index(fields=['username', '-timestamp']),
        ]

    def __str__(self):
        return f"{self.username}: {self.content[:50]}"

class OnlineUser(models.Model):
    username = models.CharField(max_length=50, unique=True, db_index=True)
    last_seen = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=['-last_seen']),
        ]

    def __str__(self):
        return f"{self.username} (online)"




class Story(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Comment(models.Model):
    story = models.ForeignKey(Story, on_delete=models.CASCADE, related_name='comments')
    name = models.CharField(max_length=100)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.name}"