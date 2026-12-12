from django.db import models
from django.contrib.auth.models import User

class UserInfo(models.Model):
    login = models.OneToOneField(User, on_delete=models.CASCADE)
    usertype = models.CharField(max_length=100)
    name = models.CharField(max_length=100)
    contactno = models.CharField(max_length=15)
    email = models.EmailField()
    picture = models.ImageField(upload_to='profiles/', blank=True, null=True)
    address = models.TextField()
    is_blocked = models.BooleanField(default=False)

    def __str__(self):
        return self.name
