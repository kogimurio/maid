from django.db import models
from accounts.models import CustomUser
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid
from django.template import Template, Context
from django.utils import timezone


User = CustomUser

class Profile(models.Model):
    CONTRACT = (
        ('Days', 'Days'),
        ('Weeks', 'Weeks'),
        ('Months', 'Months')
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    bio = models.CharField(max_length=500, blank=True)
    location = models.CharField(max_length=100, blank=True)
    rating = models.FloatField(default=0)
    image = models.ImageField(upload_to='profile_images/', null=True, blank=True)
    hobbies = models.CharField(max_length=100, blank=True)
    tribe = models.CharField(max_length=20, blank=True)
    name = models.CharField(max_length=500, blank=True)
    description = models.CharField(max_length=200, blank=True)
    user_type = models.CharField(max_length=20, choices=[('Employer', 'Employer'), ('HouseManager', 'HouseManager'), ('School', 'School')])
    phone_number = models.IntegerField(null=True, default=0)
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)

    

    class Meta:
        abstract = True


    def calculate_rating(self):
        reviews = Review.objects.filter(reviewed=self.user)
        total_rating = sum(review.rating for review in reviews)
        self.rating = total_rating / reviews.count() if reviews.exists() else 0
        self.save()
    

class Review(models.Model):
    reviewer = models.ForeignKey(User, related_name='reviews_giver', on_delete=models.CASCADE)
    reviewed = models.ForeignKey(User, related_name='reviews_receiver', on_delete=models.CASCADE)
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('reviewer', 'reviewed')

    def __str__(self):
        return f'{self.reviewer.username} for {self.reviewed.username}'


class Employer(Profile):
    house_type = models.CharField(max_length=20, blank=True)
    number_rooms = models.IntegerField(null=True, default=0)
    number_people = models.IntegerField(null=True, default=0)
    contract_duration = models.CharField(max_length=10, choices=Profile.CONTRACT)
    number_children = models.IntegerField(null=True, default=0)

    def save(self, *args, **kwargs):
        self.user_type = 'Employer'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.user.username} (Employer)'


class HouseManager(Profile):
    AVAILABILITY = (
        ('Immediately', 'Immediately'),
        ('Next-Week', 'Next-Week'),
        ('Next-Month', 'Next-Month'),
    )
    GENDER = (
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    )
    availability = models.CharField(max_length=20, choices=AVAILABILITY, blank=True)
    is_available = models.BooleanField(default=False, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER, blank=True)
    education = models.CharField(max_length=100, blank=True)
    experience = models.IntegerField(null=True, default=0)
    skills = models.CharField(max_length=100, blank=True)
    age = models.IntegerField(null=True, default=0)
    certificate = models.CharField(max_length=100, blank=True)
    language = models.CharField(max_length=100, blank=True)
    salary = models.IntegerField(null=True, default=0)
    marital_status = models.CharField(max_length=100, blank=True)
   
    

    def save(self, *args, **kwargs):
        self.user_type = 'HouseManager'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.user.username} (House Manager)'

class Album(models.Model):
    title = models.CharField(max_length=100)
    cover_image = models.ImageField(upload_to='albums/covers/')
    house_manager = models.ForeignKey(HouseManager, on_delete=models.CASCADE, related_name='albums')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f'{self.title} - {self.house_manager}'

class AlbumImage(models.Model):
    album = models.ForeignKey(Album, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='albums/images/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f'{self.album.title} - {self.uploaded_at}'


class School(Profile):
    courses = models.CharField(max_length=50, blank=True)
    email = models.EmailField(max_length=50, null=True, blank=True)
    phone_number = models.CharField(max_length=20, blank=True)
    founded_date = models.DateField(null=True, blank=True)
    image = models.ImageField(upload_to='shcool_images/', null=True, blank=True)


    def save(self, *args, **kwargs):
        self.user_type = 'School'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.user.username} (School)'

class ContactMessage(models.Model):
    house_manager = models.ForeignKey(HouseManager, on_delete=models.CASCADE, related_name='message')
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

class Contract(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Accepted', 'Accepted'), 
        ('Declined', 'Declined'),
    ]
    house_manager = models.ForeignKey(HouseManager, related_name='contracts', on_delete=models.CASCADE)
    employer = models.ForeignKey(Employer, related_name='contracts', on_delete=models.CASCADE)
    terms = models.TextField(null=True)
    created_by = models.ForeignKey(CustomUser, null=True, blank=True, on_delete=models.SET_NULL, related_name='created_contract')
    updated_by = models.ForeignKey(CustomUser, null=True, blank=True, on_delete=models.SET_NULL, related_name='updated_contract')
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    payment_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank= True)
    payment_status = models.CharField(
        max_length=20,
        choices=[('Unpaid', 'Unpaid'), ('Paid', 'Paid'), ('Overdue', 'Overdue')],
        default='Unpaid',
        blank=True,
    )
    payment_method = models.CharField(max_length=50, choices=[('Mpesa', 'Mpesa'), ('Bank', 'Bank'), ('Paypal', 'Paypal')], default='Bank',  blank=True)
    payment_day = models.CharField(max_length=50, choices=[('Daily', 'Daily'), ('Monthly', 'Monthly'), ('Yearly', 'Yearly')], default='Monthly',  blank=True)
    is_renewable = models.BooleanField(default=False, blank=True)
    days_per_month = models.IntegerField(blank=True, default=30)
    termination_date = models.DateField(null=True, blank=True)
    termination_reason = models.TextField(null=True, blank=True)
    contract_reference = models.CharField(
        max_length=100, 
        unique=True,
        blank=True
        )
    contract_document = models.FileField(upload_to='contracts/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, blank=True)
    last_updated = models.DateTimeField(auto_now=True, blank=True)
    
    def save(self, *args, **kwargs):
        is_new = self._state.adding
        if not self.contract_reference:
            self.contract_reference = str(uuid.uuid4())
        super().save(*args, **kwargs)
    
        if is_new:
            Notification.objects.create(
                sender=self.created_by,
                recipient=self.house_manager.user,
                message_template=f"You have a new Contract with {self.employer.user.username}",
                contract=self,
                action='New Contract',
                type='Contract',
                priority='High',
            )
    
    def __str__(self):
        return f"Contract: {self.employer.user.username} & {self.house_manager.user.username}"

class Notification(models.Model):
    TYPE_CHOICES = [
        ('Contract', 'Contract'),
        ('Message', 'Message'),
        ('Reminder', 'Reminder'),
    ]
    PRIORITY_CHOICES = [
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
    ]
    sender = models.ForeignKey(CustomUser, related_name='sender', on_delete=models.CASCADE)
    recipient = models.ForeignKey(CustomUser, related_name='recipient', on_delete=models.CASCADE)
    message_template = models.CharField(max_length=255, blank=True, null=True)
    context_data = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, null=True, blank=True)
    action = models.CharField(max_length=255, null=True, blank=True)
    type = models.CharField(max_length=200, choices=TYPE_CHOICES, default='Contract')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, blank=True, default='Medium')
    is_deleted = models.BooleanField(default=False)
    expiery_dated = models.DateTimeField(null=True, blank=True)
    
    def render_message(self):
        if self.message_template and self.context_data:
            template = Template(self.message_template)
            context = Context(self.context_data)
            return template.render(context)
        return 'No message available'
    
    def __str__(self):
        return f"{self.sender.username} -> {self.recipient.username}: {self.message_template}"
  

class ContactMaidMatch(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Message from {self.name} <{self.email}>"

class Message(models.Model):
    sender = models.ForeignKey(
        CustomUser,
        related_name='sent_message',
        on_delete=models.CASCADE,
    )
    recipient = models.ForeignKey(
        CustomUser,
        related_name='received_message',
        on_delete=models.CASCADE,
    )
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    
    def __str__(self):
        return f"From{self.sender.username} to {self.recipient.username} at {self.created_at}"


