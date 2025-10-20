from django.db.models.signals import post_save, post_delete
from .models import Review, Employer, HouseManager, School
from django.dispatch import receiver
from accounts.models import CustomUser


User = CustomUser
def get_profile_instance(user):
    try:
        return HouseManager.objects.get(user=user)
    except HouseManager.DoesNotExist:
        try:
            return Employer.objects.get(user=user)
        except Employer.DoesNotExist:
            return None
        
@receiver(post_save, sender=Review)
def updated_profile_rating_on_save(sender, instance, **kwargs):
    reviewed_profile = get_profile_instance(instance.reviewed)
    if reviewed_profile:
        reviewed_profile.calculate_rating()
        reviewed_profile.save()

@receiver(post_delete, sender=Review)
def updated_profile_rating_on_delete(sender, instance, **kwargs):
    reviewed_profile = get_profile_instance(instance.reviewed)
    if reviewed_profile:
        reviewed_profile.calculate_rating()
        reviewed_profile.save()





