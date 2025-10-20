from rest_framework.serializers import ModelSerializer
from .models import *
from rest_framework import serializers
from accounts.models import CustomUser


user = CustomUser
class HouseManagerSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)

    class Meta:
        model = HouseManager
        fields = ['id', 'first_name', 'last_name', 'location', 'image', 'availability']

class EmployerSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)

    class Meta:
        model = Employer
        fields = ['id', 'first_name', 'last_name', 'image', 'location']

class EmployerProfileSearchSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)
    class Meta:
        model = Employer
        fields = [
            'first_name',
            'last_name', 
            'bio', 
            'location', 
            'rating', 
            'image', 
            'hobbies', 
            'tribe', 
            'description', 
            'house_type', 
            'number_rooms', 
            'number_people', 
            'number_children', 
            'contract_duration',
            'user_id',
            'address',
            'city',
        ]

class HouseManagerProfileSearchSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    class Meta:
        model = HouseManager
        fields = [
            'first_name',
            'last_name', 
            'bio', 
            'location', 
            'rating', 
            'image', 
            'hobbies', 
            'tribe', 
            'description', 
            'availability',
            'gender',
            'education',
            'experience',
            'skills',
            'age',
            'certificate',
            'language',
            'salary',
            'marital_status',
            'albums',
            'user_id',
            'address',
            'city',
        ]


class ReviewSerializer(serializers.ModelSerializer):
    reviewer_username = serializers.CharField(source='reviewer.username', read_only=True)
    reviewer_id = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ['id', 'reviewer_username', 'rating', 'comment', 'created_at', 'reviewer_id']

    def get_reviewer_id(self, obj):
        try:
            return obj.reviewer.employer.id
        except Employer.DoesNotExist:
            return None


class SubmitReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ['reviewer', 'reviewed', 'rating', 'comment']
        read_only_fields = ['reviewer', 'reviewed']
    def validate(self, data):
        reviewer = self.context['request'].user
        reviewed_id = self.context.get('reviewed_id')
        user_type = self.context.get('user_type')
        
        if not reviewed_id or not user_type:
            raise serializers.ValidationError('Missing reviewed_id or user type in context')
        
        is_reviewer_employer = hasattr(reviewer, 'employer')
        is_reviewer_house_manager = hasattr(reviewer, 'housemanager')
        
        try:
            reviewed_user = (
                HouseManager.objects.get(id=reviewed_id)
                if user_type == 'house_manager'
                else Employer.objects.get(id=reviewed_id)
            )
        except (HouseManager.DoesNotExist, Employer.DoesNotExist):
            raise serializers.ValidationError('Reviewed user does not exist')
        
        if is_reviewer_employer:
            if not Contract.objects.filter(employer=reviewer.employer, house_manager=reviewed_user, status='Accepted').exists():
                raise serializers.ValidationError("You can only review a house manager you have employed under accepted contract")
        elif is_reviewer_house_manager:
            if not Contract.objects.filter(house_manager=reviewer.housemanager, employer=reviewed_user, status='Accepted').exists():
                raise serializers.ValidationError("You can only review an employer you have worked for under accepted contract")
        
        
        #print(f"Query: user_type={user_type}, reviewed_id={reviewed_id}, result={reviewed_user}")
        
        if is_reviewer_employer and user_type != 'house_manager':
            raise serializers.ValidationError("employer can only review house manager")
        
        if is_reviewer_house_manager and user_type != 'employer':
            raise serializers.ValidationError("house manager can only review employer")
        
        if reviewer.id == reviewed_user.user.id:
            raise serializers.ValidationError("cannot review yourself")
        
        #print(f"Reviewed: {reviewed_id}, Reviewer: {reviewer.id}")

        
        return data

    def create(self, validated_data):
        #print('validated_data:', validated_data)
        
        reviewer = self.context['request'].user
        reviewed_id = self.context.get('reviewed_id')
        user_type = self.context.get('user_type')
        
        try:
            reviewed_user = (
                HouseManager.objects.get(id=reviewed_id).user
                if user_type == 'house_manager'
                else Employer.objects.get(id=reviewed_id).user
            )
        except (HouseManager.DoesNotExist, Employer.DoesNotExist):
            raise serializers.ValidationError('Reviewed user does not exist')
        
        #print(f"Creating review: reviewer={reviewer.id}, reviewed={reviewed_user.id}")
        
        return Review.objects.create(
            reviewer=reviewer,
            reviewed=reviewed_user,
            **validated_data,
        )
    
        
class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = ['message', 'created_at']
        
class ContactEmployerMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = ['message', 'created_at']

class CreateContractSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = Contract
        fields = [
            'house_manager', 
            'employer', 
            'terms', 
            'start_date', 
            'end_date', 
            'status', 
            'payment_amount', 
            'payment_status', 
            'is_renewable', 
            'days_per_month', 
            'termination_date', 
            'termination_reason', 
            'contract_document'
        ]
        read_only_fields = ['contract_reference', 'created_at', 'last_updated', 'created_by', 'updated_by']

    def validate(self, data):
        house_manager = data.get('house_manager')
        employer = data.get('employer')
        
        if not HouseManager.objects.filter(id=house_manager.id).exists():
            raise serializers.ValidationError('House manager does not exist')
        
        if not Employer.objects.filter(id=employer.id).exists():
            raise serializers.ValidationError('Employer does not exist')
        
        
        if data.get('start_date') and data.get('end_date'):
            if data['end_date'] <= data['start_date']:
                raise serializers.ValidationError('End date should be after start date')
        return data
    
    def create(self, validated_data):
        contract =  Contract.objects.create(**validated_data)
        return contract
    
        
    

class fetchContractSerializer(serializers.ModelSerializer):
    employer_name = serializers.CharField(source='created_by.first_name', read_only=True)
    class Meta:

        model = Contract
        fields = '__all__'            


class NotificationSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.first_name', read_only=True)
    sender_id = serializers.SerializerMethodField()
    rendered_message = serializers.SerializerMethodField()
    sender_role = serializers.SerializerMethodField()
    class Meta:
        model = Notification
        fields = [
            'id',
            'sender_id',
            'sender_name',
            'sender_role',
            'recipient',
            'rendered_message', 
            'type',
            'priority',
            'contract', 
            'action', 
            'is_read', 
            'created_at',
            'is_deleted',
            'message_template',
            ]
        read_only_fields = ['id', 'created_at', 'recipient', 'created_at']
        
    def get_rendered_message(self, obj):
        return obj.render_message()
    
    def get_sender_role(self, obj):
        if hasattr(obj.sender, 'employer'):
            return 'employer'
        elif hasattr(obj.sender, 'housemanager'):
            return 'house_manager'
        return 'unknown'
    
    def get_sender_id(self, obj):
        if hasattr(obj.sender, 'employer'):
            return obj.sender.employer.id
        elif hasattr(obj.sender, 'housemanager'):
            return obj.sender.housemanager.id
        return None
    
        
    def update(self, instance, validated_data):
        instance.is_read = validated_data.get('is_read', instance.is_read)
        instance.is_deleted = validated_data.get('is_deleted', instance.is_deleted)
        instance.save()
        return instance
    




class HouseManagersAside(serializers.ModelSerializer):
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    class Meta:
        model = HouseManager
        fields = ['id', 'first_name', 'last_name', 'location', 'image', 'rating', 'availability', 'experience', 'user_id']

class HouseManagerFilter(serializers.ModelSerializer):
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)
    class Meta:
        model = HouseManager
        fields = ['id', 'rating', 'location', 'image', 'first_name', 'last_name', 'experience']


class ContactMaidMatch(serializers.ModelSerializer):
    
    class Meta:
        model = ContactMaidMatch
        fields = ['name', 'email', 'message']  
        read_only_fields = ['created_at']      

class MessageSerializer(serializers.ModelSerializer):
    sender_username = serializers.CharField(source='sender.username', read_only=True)
    recipient_username = serializers.CharField(source='recipient.username', read_only=True)
    
    class Meta:
        model = Message
        fields = ['id','sender','sender_username','recipient','recipient_username', 'content', 'created_at', 'is_read']
        read_only_fields = ['id', 'created_at', 'sender_username', 'sender']
        
    def create(self, validated_data):
        validated_data['sender'] = self.context['request'].user
        return super().create(validated_data)



