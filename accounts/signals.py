from .models import CustomUser
from django.db.models.signals import post_save
from profiles.models import Employer, HouseManager, School
from django.dispatch import receiver


@receiver(post_save, sender=CustomUser)
def create_profile(sender, instance, created, **kwargs):
    if created:
        if instance.user_type == 'employer':
            Employer.objects.create(user=instance, user_type='Employer')
        elif instance.user_type == 'house_manager':
            HouseManager.objects.create(user=instance, user_type='HouseManager')
        elif instance.user_type == 'school':
            School.objects.create(user=instance, user_type='School')
        else:
            print(f"Warning: User {instance.username} has an unsupported user_type.")


