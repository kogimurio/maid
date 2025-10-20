from django.shortcuts import render
from .serializers import *
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.settings import api_settings
from datetime import datetime, timedelta
import pytz
from pytz import timezone, UTC


@api_view(['POST'])
def registrationView(request):
    serializer = RegistrationSerializer(data=request.data)
    print("Requested data", request.data)
    if serializer.is_valid():
        serializer.save()
        return Response({'message': 'Registration successful, You are redirected to Login'}, status=status.HTTP_201_CREATED)
    else:
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def loginView(request):
    serializer = LoginSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)
        refresh['email'] = user.email

        access_token_exp = datetime.now(pytz.utc) + api_settings.ACCESS_TOKEN_LIFETIME
        refresh_token_exp = datetime.now(pytz.utc) + api_settings.REFRESH_TOKEN_LIFETIME

        print(f"Generated Access Token: {str(refresh.access_token)}")
        return Response({
            'success': True,
            'accessToken': str(refresh.access_token),
            'access_expiry': access_token_exp.isoformat(),
            'refresh': str(refresh),
            'refresh_expiry': refresh_token_exp.isoformat(),
            'username': user.username,
            'user_id': user.id,
        })

    return Response({
        'success': False,
        'errors': serializer.errors
    },status=status.HTTP_400_BAD_REQUEST)


