from django.shortcuts import render
from rest_framework.decorators import api_view
from .models import HouseManager, Employer, School, Review
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import permission_classes
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.db.models import Q
from .serializers import *
from rest_framework.response import Response
from rest_framework import status
from .signals import get_profile_instance
from django.core.mail import send_mail
from accounts.models import CustomUser

import os
from django.conf import settings
from django.http import JsonResponse


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profileView(request):
    user = request.user
    profile_data = {}
    reviews = Review.objects.filter(reviewed=user).values(
        'reviewer__username', 'rating', 'comment', 'created_at'
    )

    def build_profile_data(profile, user_type, extra_fields={}):
        base_fields = {
            'user_type': user_type,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'id': user.id,
            'bio': profile.bio,
            'tribe': profile.tribe,
            'location': profile.location,
            'rating': profile.rating,
            'image': profile.image.url if profile.image else None,
            'hobbies': profile.hobbies,
            'reviews': list(reviews),
        }
        return {**base_fields, **extra_fields}
    
    if hasattr(user, 'employer'):
        profile = get_object_or_404(Employer, user=user)
        profile_data = build_profile_data(
            profile, 'Employer',
            {
                'house_type': profile.house_type,
                'number_rooms': profile.number_rooms,
                'number_people': profile.number_people,
                'number_children': profile.number_children,
                'contract_duration': profile.contract_duration,
            }
        ) 
    elif hasattr(user, 'housemanager'):
        profile = get_object_or_404(HouseManager, user=user)
        profile_data = build_profile_data(
            profile, 'HouseManager',
            {
                'education': profile.education,
                'availability': profile.availability,
                'gender': profile.gender,
                'experience': profile.experience,
                'skills': profile.skills,
                'age': profile.age,
                'certificate': profile.certificate,
                'language': profile.language,
                'salary': profile.salary,
                'marital': profile.marital_status,
            }
        )
    elif hasattr(user, 'school'):
        profile = get_object_or_404(School, user=user)
        profile_data = build_profile_data(
            profile, 'School',
            {
                'courses': profile.courses,
                'email': profile.email,
                'phone': profile.phone_number,
                'founded': profile.founded_date,
            }
        )
    else:
        return JsonResponse({'error': 'User profile not found'}, status=404)
    return JsonResponse(profile_data)


@api_view(['GET'])
def get_albums(request, house_manager_id):
    try:
        house_manager = HouseManager.objects.get(id=house_manager_id)
        albums = house_manager.albums.all()
        
        album_list = [
            {
                'id': album.id,
                'title': album.title,
                'cover_image': album.cover_image.url if album.cover_image else None,
                'created_at': album.created_at
            }
            for album in albums
        ]
        
        return Response({'success': True, 'albums': album_list})
    except HouseManager.DoesNotExist:
        return JsonResponse({'error': 'House manager not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
def get_album_images(request, album_id):
    try:
        album = Album.objects.get(id=album_id)
        images = album.images.all()
        
        image_list = [
            {
                'id': image.id,
                'image_url': image.image.url,
                'uploaded_at': image.uploaded_at,
            }
            for image in images
        ]
        
        return Response({
            'success': True, 
            'album': {
                'id': album.id,
                'title': album.title,
                'cover_image': album.cover_image.url if album.cover_image else None,
                'created_at': album.created_at,
                },
            'images': image_list,
            }
        )
    except Album.DoesNotExist:
        return Response({'error': 'Album not found'}, status=status.HTTP_404_NOT_FOUND)



@api_view(['GET'])
def searchView(request):
    query = request.GET.get('query')
    if not query:
        return JsonResponse({'house_manager': [], 'employer': []})
    
    house_manager_results = HouseManager.objects.filter(
        Q(user__first_name__icontains=query) |
        Q(user__last_name__icontains=query) |
        Q(location__icontains=query) |
        Q(availability__icontains=query)
    )
    employer_results = Employer.objects.filter(
        Q(user__first_name__icontains=query) |
        Q(user__last_name__icontains=query) |
        Q(location__icontains=query)
    )
    results = {
        'house_manager': HouseManagerSerializer(house_manager_results, many=True).data,
        'employer': EmployerSerializer(employer_results, many=True).data,
    }

    return JsonResponse(results)

@api_view(['GET'])
def houseManagerProfileView(request, id=None):
    if id:
        try:
            house_manager = HouseManager.objects.filter(id=id).first()
            if not house_manager:
                house_manager = HouseManager.objects.filter(user__id=id).first()
            if not house_manager:
                return Response({'error': 'House manager not found'}, status=status.HTTP_404_NOT_FOUND)
            custom_user_id = house_manager.user.id
            print('CustomUser ID:', custom_user_id)
            print('House manager ID:', house_manager.id)
            
            serializer = HouseManagerProfileSearchSerializer(house_manager)
            
            return Response(serializer.data, status=status.HTTP_200_OK)
        except HouseManager.DoesNotExist:
            return Response({'error': 'House Manager not found'}, status=status.HTTP_404_NOT_FOUND)
    else:
        house_manager=HouseManager.objects.all()
        serializer = HouseManagerProfileSearchSerializer(house_manager, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

@api_view(['GET'])
def getCustomUserId(request, id):
    try:
        house_manager = HouseManager.objects.get(id=id)
        return Response({'custom_user_id': house_manager.user.id}, status=status.HTTP_200_OK)
    except HouseManager.DoesNotExist:
        return Response({'error': 'House Manager not found'}, status=status.HTTP_404_NOT_FOUND)

        
@api_view(['GET'])
def employerProfileView(request, id):
    if id:
        try:
            employer = Employer.objects.get(id=id)
            serializer = EmployerProfileSearchSerializer(employer)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Employer.DoesNotExist:
            return Response({'Error': 'Employer not found'}, status=status.HTTP_404_NOT_FOUND)
    else:
        employer = Employer.objects.all()
        serializer = EmployerProfileSearchSerializer(employer)
        return Response(serializer.data, status=status.HTTP_200_OK)

@api_view(['GET'])
def getReviewView(request, id):
    try:
        user = CustomUser.objects.get(id=id)
        if hasattr(user, 'housemanager'):
            print(f"Fetching reviews for user ID: {id}")
            reviews = Review.objects.filter(reviewed=user)
        elif hasattr(user, 'employer'):
            print(f"Fetching reviews for user ID: {id}")
            reviews = Review.objects.filter(reviewed=user)
        else:
            return JsonResponse({'error': 'User profile not found'}, status=404)
        
        
        serializer = ReviewSerializer(reviews, many=True)
        #print(f"Serialized data:", serializer.data)
        return JsonResponse(serializer.data, safe=False)
    except CustomUser.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reviewSubmitView(request, user_type, id):
    data=request.data 
    #print('received data:', data)
    
    serializer = SubmitReviewSerializer(
        data=request.data, 
        context={
            'request': request, 
            'user_type': user_type, 
            'reviewed_id': id
        }
    )
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    else:
        print('Serializer errors',serializer.errors)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST) 


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def contact_house_manager(request):
    try:
        print('Authenticated user:', request.user)
        print('Authorization header:', request.headers.get('Authorization'))
        
        house_manager = HouseManager.objects.get(id=request.data['houseManagerId'])
        serializer = ContactMessageSerializer(data=request.data)
        if serializer.is_valid():
            subject = f"New Message from {request.user.first_name}  {request.user.last_name}"
            message = serializer.validated_data['message']
            from_email = request.user.email
            recipient_list = [house_manager.user.email]
            
            print('Sender email:', from_email)
            print('Receiver email:', recipient_list)
            
            if not house_manager.user.email:
                return Response(
                    {'error': 'House manager does not have a valid email address'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            send_mail(subject, message, from_email, recipient_list)
            
            return Response({'message': 'Message sent successfullt'}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    except HouseManager.DoesNotExist:
        return Response({'error': 'House manager not found'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        print(e)
        return Response({'error': 'An error occurred while sending the message'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def contact_employer(request):
    try:
        print("Authenticated user:", request.user)
        print("Authorization header:", request.headers.get('Authorization'))
        
        employer = Employer.objects.get(id=request.data['employerId'])
        serializer = ContactEmployerMessageSerializer(data=request.data)
        if serializer.is_valid():
            subject = f"New Message from {request.user.first_name} {request.user.last_name}"
            message = serializer.validated_data['message']
            from_email = request.user.email
            recipient_list = [employer.user.email]
            
            print('Sender mail:', from_email)
            print('Receiver mail:', recipient_list)
            
            if not employer.user.email:
                return Response(
                    {'error': "Employer doesn't have a valid email"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            send_mail(subject, message, from_email, recipient_list)
            
            return Response({'message': 'Message has been sent successfully'}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
    except Employer.DoesNotExist:
        return Response({'Error': 'Employer not found'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        print(e)
        return Response({'error': 'An error occurred while sending the message'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



@api_view(['POST'])
@permission_classes([IsAuthenticated])
def createContractView(request):
    try:
        data = request.data
        print('Received Contract data:', data)
        
        house_manager_id = request.data.get('house_manager')
        employer_id = request.data.get('employer')
        print(f"House Manager Id: {house_manager_id} and Employer Id: {employer_id}")
        
        if not house_manager_id or not employer_id:
            return Response({'error': 'House manager and employer IDs are required'}, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = CreateContractSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(created_by=request.user)

            return Response(
                {
                'message': 'Contract has been created', 
                'contract': serializer.data
                }, 
                status=status.HTTP_201_CREATED
                )
        else:
            return Response({'error': 'Invalid input data', 'details': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    except Exception as e:
        print(f'Error creating contract: {str(e)}')
        return Response({'error': 'An error occurred while creating the contract'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
@api_view(['GET'])
def fetchContractView(request, house_manager_id):
    try:
        contract = Contract.objects.filter(house_manager__id=house_manager_id)
        serializer = fetchContractSerializer(contract, many=True)
        print(f'fetching contract for house manager with id:  {house_manager_id}')
        print(f'contract fetched: {contract}')
        return Response(serializer.data, status=status.HTTP_200_OK)
    except Contract.DoesNotExist:
        return Response({'error': 'Contract not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['GET'])
def fetchSingleContractView(request, contract_id):
    try:
        contract = Contract.objects.get(id=contract_id)
        serializer = fetchContractSerializer(contract)
        print(f'fetching contract with id:  {contract_id}')
        print(f'contract fetched: {contract}')
        return Response(serializer.data, status=status.HTTP_200_OK)
    except Contract.DoesNotExist:
        return Response({'error': 'Contract not found'}, status=status.HTTP_404_NOT_FOUND)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def handle_accept_view(request, contract_id):
    try:
        contract = get_object_or_404(Contract, id=contract_id)
        if contract.status == 'Accepted':
            return Response({'error': 'Contract is already accepted'}, status=status.HTTP_400_BAD_REQUEST)
        
        contract.status = 'Accepted'
        contract.save()
        
        Notification.objects.create(
            sender=contract.house_manager.user,
            recipient=contract.employer.user,
            message_template=f'{contract.house_manager.user.first_name} {contract.house_manager.user.last_name} has accepted your contract.',
            contract=contract,
            action='Contract Accepted',
            type='Contract',
            priority='High',
        )
        return Response({
            'message': 'Contract accepted successfully',
            'status': contract.status,
            }, status=status.HTTP_200_OK)
    except Contract.DoesNotExist:
        return Response({'error': 'Contract not found'}, status=status.HTTP_404_NOT_FOUND)
    

@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def handle_declined_view(request, contract_id):
    try:
        contract = get_object_or_404(Contract, id=contract_id)
        if contract.status == 'Declined':
            return Response({'error': 'Contract is already declined'}, status=status.HTTP_400_BAD_REQUEST)
        
        contract.status = 'Declined'
        contract.save()
        
        Notification.objects.create(
            sender=contract.house_manager.user,
            recipient=contract.employer.user,
            message_template=f'{contract.house_manager.user.first_name} {contract.house_manager.user.last_name} has declined your contract.',
            contract=contract,
            action='Contract Declined',
            type='Contract',
            priority='High',
        )
        return Response({
            'message': 'Contract declined successfully',
            'status': contract.status,
            }, status=status.HTTP_200_OK)
    except Contract.DoesNotExist:
        return Response({'error': 'Contract not found'}, status=status.HTTP_404_NOT_FOUND)



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def notification_list_view(request):
    user = request.user
    notifications = Notification.objects.filter(recipient=user, is_deleted=False).order_by('-created_at')
    serializer = NotificationSerializer(notifications, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)



@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def notification_mark_as_read_view(request, notification_id):
    print(f"Notification ID received: {notification_id}")
    try:
        notification = get_object_or_404(Notification, id=notification_id, recipient=request.user)
        
        if notification.is_read:
            return Response({'error': 'Notification is already marked as read.'}, status=status.HTTP_400_BAD_REQUEST)
        
        notification.is_read = True
        notification.save()
        return Response({
            'message': 'Notification marked as read successfully.',
            'notification_id': notification.id,
            'is_read': notification.is_read
            }, status=status.HTTP_200_OK)
    
    except Notification.DoesNotExist:
        return Response({'error': 'Notification not found.'}, status=status.HTTP_404_NOT_FOUND)
    


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def fetch_contract_from_notification(request, notification_id):
    try:
        notification = get_object_or_404(Notification, id=notification_id, recipient=request.user)
        
        if not notification.contract:
            return Response({'error': 'This notification is not linked to any contract.'}, status=status.HTTP_400_BAD_REQUEST)
        
        contract = Contract.objects.get(id=notification.contract.id)
        serializer = fetchContractSerializer(contract)
        
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    except Notification.DoesNotExist:
        return Response({'error': 'Notification not found.'}, status=status.HTTP_404_NOT_FOUND)
    
    except Exception as e:
        print(f'Error fetching contract details: {e}')
        return Response({'error': 'An error occurred while fetching the contract details.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def fetch_house_managers(request):
    house_managers = HouseManager.objects.all()
    serializer = HouseManagersAside(house_managers, many=True)
    return JsonResponse(serializer.data, safe=False, status=status.HTTP_200_OK)


@api_view(['GET'])
def houseManagerReviewsAside(request, house_manager_id):
    reviews = Review.objects.filter(reviewed__housemanager__id=house_manager_id)
    serializer = ReviewSerializer(reviews, many=True)
    return Response(serializer.data)
@api_view(['GET'])
def houseManagerFilter(request):
    location = request.query_params.get('location', '').strip()
    rating = request.query_params.get('rating', None)
    experience = request.query_params.get('experience', None)
    
    house_manager = HouseManager.objects.all()
    
    if location:
        house_manager = house_manager.filter(location__icontains=location)
    if rating:
        house_manager = house_manager.filter(rating__gte=float(rating))
    if experience:
        house_manager = house_manager.filter(experience__gte=int(experience))
    
    serializer = HouseManagerFilter(house_manager, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['POST'])
def contactMaidMatch(request):
    serializer = ContactMaidMatch(data=request.data)
    if serializer.is_valid():
        serializer.save()
        try: 
            send_mail(
                subject=f"New Message from {serializer.validated_data['name']}",
                message=serializer.validated_data['message'],
                from_email=serializer.validated_data['email'],
                recipient_list=['kogimurio@gmail.com'],
            )
            return Response({'success': 'Message sent successfully'}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': f"Failed to send email: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def inbox_view(request):
    message = Message.objects.filter(recipient=request.user).order_by('-created_at')
    serializer = MessageSerializer(message, many=True)
    print('view message data', serializer.data)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_message_view(request):
    serializer = MessageSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    print(serializer.errors)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def mark_message_as_read_view(request, message_id):
    try:
        message = get_object_or_404(Message, id=message_id, recipient=request.user)
        message.is_read = True
        message.save()
        return Response({'message': 'Message marked as read'}, status=status.HTTP_200_OK)
    except Message.DoesNotExist:
        return Response({'error': 'Message not found'}, status=status.HTTP_404_NOT_FOUND)


def list_profile_images(request):
    # Full path to media/profile_images
    profile_images_dir = os.path.join(settings.MEDIA_ROOT, 'profile_images')

    if not os.path.exists(profile_images_dir):
        return JsonResponse({'error': 'Directory not found'}, status=404)

    # List files
    files = os.listdir(profile_images_dir)
    return JsonResponse({'files': files})
